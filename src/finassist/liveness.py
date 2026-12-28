"""Liveness of a model call: its phase, bytes and last activity, in a status file and one quiet line on stderr.

Nothing here stops a call for being slow. Every request shape this package sends is non-streaming, so no provider
returns a byte before its whole answer, and a model that thinks for minutes is silent for minutes. Silence alone
cannot tell that from a lost connection, so there is no idle timer here. A lost connection is found below the
application instead: TCP keep-alive probes, which a live server answers while its model thinks, and which go
unanswered only when the peer or the path is gone (`keepalive_options`, `lost_connection`).

The status file and the line only report. Writing them never changes the outcome of a call: a status file that
cannot be written is left alone, and the line goes to stderr only, so standard output stays one JSON document.
"""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
import errno
from functools import cache
from importlib.resources import files
import json
from pathlib import Path
import shutil
import socket
import sys
import threading
import time

from .errors import AssistantError
from .ledger import CURRENT_RUN
from .security import canonical, write_private

STATUS_FILE = "run-status.json"
STATUS_SCHEMA = "finassist.run-status/1"
STATUS_MAX_BYTES = 16_384
PHASES = ("preparing", "sending", "waiting", "receiving", "validating")
LABELS = {"preparing": "preparing the request", "sending": "sending the request", "waiting": "waiting for the model",
          "receiving": "receiving the reply", "validating": "checking the reply"}
STATES = ("running", "completed", "failed", "stalled", "interrupted")
# Windows reports a timed-out connection as WSAETIMEDOUT.
_TIMED_OUT = frozenset({errno.ETIMEDOUT, 10060})

# Set once per command by the CLI: whether the line may be shown, and the command's name for the status file.
_CONTEXT: ContextVar[tuple[bool, str | None]] = ContextVar("finassist_liveness", default=(False, None))


@cache
def defaults() -> dict:
    """Display and file-write intervals: data, documented in the provider guide, not constants in code."""
    data = json.loads(files("finassist").joinpath("resources/liveness.json").read_text(encoding="utf-8"))
    for name in ("status_write_seconds", "terminal_refresh_seconds", "terminal_delay_seconds"):
        if not isinstance(data.get(name), (int, float)) or isinstance(data[name], bool) or not 0 < data[name] <= 60:
            raise AssistantError("liveness_defaults_invalid")
    for name in ("keepalive_probes", "missed_writes_before_silent"):
        if type(data.get(name)) is not int or not 1 <= data[name] <= 16:
            raise AssistantError("liveness_defaults_invalid")
    return data


def configure(*, quiet: bool, command: str | None):
    """Set the display context for one command; returns the token that `restore` takes back."""
    return _CONTEXT.set((bool(quiet), command))


def restore(token) -> None:
    _CONTEXT.reset(token)


def keepalive_options(stall_seconds: int) -> list[tuple[int, int, int]]:
    """Socket options that make the operating system probe an idle connection.

    The first probe goes after half the window without traffic, then `keepalive_probes` probes share the other
    half, so a connection whose peer has gone fails about `stall_seconds` after its last traffic. A server that is
    still working answers the probes in its kernel, so a model that thinks longer than the window is not affected.
    Zero turns probing off. Options this platform does not name are left out (macOS calls the idle time
    TCP_KEEPALIVE); the system defaults then apply to them.
    """
    if stall_seconds <= 0:
        return []
    probes = defaults()["keepalive_probes"]
    idle = max(1, stall_seconds // 2)
    interval = max(1, (stall_seconds - idle) // probes)
    options = [(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)]
    idle_name = "TCP_KEEPIDLE" if hasattr(socket, "TCP_KEEPIDLE") else "TCP_KEEPALIVE"
    for name, value in ((idle_name, idle), ("TCP_KEEPINTVL", interval), ("TCP_KEEPCNT", probes)):
        if hasattr(socket, name):
            options.append((socket.IPPROTO_TCP, getattr(socket, name), value))
    return options


def lost_connection(exc: BaseException) -> bool:
    """Whether a read or write failed because the system timed the connection out (keep-alive went unanswered).

    httpcore and httpx keep the socket error as the cause of their own. The socket's error carries ETIMEDOUT (on
    Windows WSAETIMEDOUT); a timeout of httpx itself (no data within `timeout_seconds`) carries no errno and is
    not matched.
    """
    seen, current = set(), exc
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        if isinstance(current, OSError) and (current.errno in _TIMED_OUT
                                             or getattr(current, "winerror", None) in _TIMED_OUT):
            return True
        current = current.__cause__ or current.__context__
    return False


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def duration(seconds: float) -> str:
    """A short human duration: 45s, 2m05s, 1h03m."""
    seconds = int(seconds)
    if seconds < 60:
        return f"{seconds}s"
    minutes, seconds = divmod(seconds, 60)
    return f"{minutes}m{seconds:02d}s" if minutes < 60 else f"{minutes // 60}h{minutes % 60:02d}m"


def size_text(count: int) -> str:
    """A short human byte count: 512 B, 1.5 KB."""
    if count < 1024:
        return f"{count} B"
    return f"{count / 1024:.1f} KB" if count < 1024 * 1024 else f"{count / (1024 * 1024):.1f} MB"


class Monitor:
    """What one model call is doing. The main thread reports phases and bytes; a daemon thread refreshes the status
    file and the line while the main thread waits. Every update takes the lock, so the two never interleave."""

    def __init__(self, state_dir: Path | None, *, provider: str, model: str, line_seconds: int,
                 audit=None, reservation: str | None = None, stream=None, clock=time.monotonic):
        settings = defaults()
        quiet, command = _CONTEXT.get()
        self.path = None if state_dir is None else Path(state_dir) / STATUS_FILE
        self.audit, self.clock = audit, clock
        # Ties this call's audit events to its review_requested event and its spend reservation.
        self.reservation = reservation
        self.stream = sys.stderr if stream is None else stream
        self.quiet = quiet
        self.tty = bool(getattr(self.stream, "isatty", lambda: False)())
        # A rewritten line must fit, or the terminal wraps it and each rewrite leaves a line behind.
        self.width = shutil.get_terminal_size((80, 24)).columns
        self.write_every = settings["status_write_seconds"]
        self.refresh = settings["terminal_refresh_seconds"]
        self.delay = settings["terminal_delay_seconds"]
        self.line_seconds = line_seconds
        self.lock = threading.Lock()
        self.stopped = threading.Event()
        self.thread: threading.Thread | None = None
        self.started = self.last = clock()
        self.written: float | None = None
        self.next_line = self.started + line_seconds
        self.shown = 0
        self.writable = self.path is not None
        self.auditable = True
        self.billing = "unknown"
        self.status = {
            "schema": STATUS_SCHEMA, "run_id": CURRENT_RUN.get(), "command": command,
            "provider": provider, "model": model, "state": "running", "phase": "preparing", "code": None,
            "billing": "unknown", "started_at": _now(), "updated_at": None, "last_activity_at": _now(),
            "elapsed_seconds": 0, "idle_seconds": 0, "bytes_received": 0, "input_tokens": None,
            "output_tokens": None, "status_write_seconds": self.write_every,
        }

    # Reports from the call.
    def phase(self, name: str) -> None:
        if name not in PHASES:
            raise AssistantError("liveness_phase_invalid")
        with self.lock:
            if self.status["phase"] == name:
                return
            self.status["phase"] = name
            self._touch()
            self._audit({"event": "model_call_progress", "phase": name,
                         "elapsed_ms": self._elapsed_ms(), "bytes_received": self.status["bytes_received"]})
            self._write(force=True)

    def received(self, count: int) -> None:
        with self.lock:
            self.status["bytes_received"] += count
            self._touch()
            self._write(force=False)

    def activity(self) -> None:
        """Socket progress that is not a phase of its own, such as a finished connection or TLS handshake."""
        with self.lock:
            self._touch()

    def usage(self, input_tokens: int | None, output_tokens: int | None) -> None:
        with self.lock:
            self.status.update(input_tokens=input_tokens, output_tokens=output_tokens)

    # Lifecycle.
    def start(self) -> Monitor:
        with self.lock:
            self._write(force=True)
        self.thread = threading.Thread(target=self._tick, name="finassist-liveness", daemon=True)
        self.thread.start()
        return self

    def finish(self, state: str, code: str | None, details: dict | None = None) -> None:
        self.stopped.set()
        if self.thread is not None and self.thread is not threading.current_thread():
            self.thread.join()
        with self.lock:
            self.status.update(state=state, code=code, billing=self.billing)
            self._write(force=True)
            self._clear()
            event = {"event": "model_call_finished", "outcome": state, "elapsed_ms": self._elapsed_ms(),
                     "bytes_received": self.status["bytes_received"], "billing": self.billing}
            if code is not None:
                event["code"] = code
            if details:
                for field in ("http_status", "provider_status"):
                    if field in details:
                        event[field] = details[field]
            self._audit(event)

    # Internals; the caller holds the lock.
    def _touch(self) -> None:
        self.last = self.clock()
        self.status["last_activity_at"] = _now()

    def _elapsed_ms(self) -> int:
        return int((self.clock() - self.started) * 1000)

    def _audit(self, event: dict) -> None:
        """Record a progress event. These describe the call; the spend records (review_requested, model_usage,
        settled) remain the authority on it, so a progress event that cannot be written never ends a call that
        may already have been paid for, and never replaces a failed call's own error."""
        if self.audit is None or not self.auditable:
            return
        if self.reservation is not None:
            event["reservation"] = self.reservation
        try:
            self.audit(event)
        except Exception:
            self.auditable = False

    def _write(self, *, force: bool) -> None:
        now = self.clock()
        if not self.writable or (not force and self.written is not None and now - self.written < self.write_every):
            return
        self.status.update(updated_at=_now(), elapsed_seconds=round(now - self.started, 1),
                           idle_seconds=round(now - self.last, 1))
        try:
            write_private(self.path, canonical(self.status) + b"\n", replace=True)
            self.written = now
        except (OSError, AssistantError):
            self.writable = False  # Advisory only: a state folder that cannot take it does not fail the call.

    def _line(self) -> str:
        now = self.clock()
        parts = [LABELS[self.status["phase"]], duration(now - self.started),
                 size_text(self.status["bytes_received"]) + " received"]
        if now - self.last >= 1:
            parts.append("last activity " + duration(now - self.last) + " ago")
        line = "finassist: " + ", ".join(parts)
        return line[: self.width - 1] if self.tty else line

    def _render(self) -> None:
        now = self.clock()
        if self.quiet or now - self.started < self.delay:
            return
        try:
            if self.tty:
                line = self._line()
                self.stream.write("\r" + line.ljust(self.shown))
                self.shown = len(line)
            elif now >= self.next_line:
                self.stream.write(self._line() + "\n")
                self.next_line = now + self.line_seconds
            else:
                return
            self.stream.flush()
        except (OSError, ValueError):
            self.quiet = True  # A closed stderr ends the display, never the call.

    def _clear(self) -> None:
        if self.tty and self.shown and not self.quiet:
            try:
                self.stream.write("\r" + " " * self.shown + "\r")
                self.stream.flush()
            except (OSError, ValueError):
                pass
        self.shown = 0

    def _tick(self) -> None:
        while not self.stopped.wait(self.refresh):
            with self.lock:
                self._write(force=False)
                self._render()


@contextmanager
def watch(state_dir: Path | None, config, *, audit=None, reservation: str | None = None, stream=None,
          clock=time.monotonic):
    """Report one model call from its first step to its outcome. Ctrl-C is recorded as interrupted, with billing
    unknown: the request may have reached the provider, and its reservation stays open for reconciliation."""
    monitor = Monitor(state_dir, provider=config.provider, model=config.model,
                      line_seconds=config.progress_interval_seconds, audit=audit, reservation=reservation,
                      stream=stream, clock=clock)
    monitor.start()
    try:
        yield monitor
    except KeyboardInterrupt:
        monitor.finish("interrupted", "interrupted")
        raise
    except AssistantError as exc:
        if reservation is not None:
            exc.public_details["reservation"] = reservation
        monitor.finish("stalled" if exc.code == "provider_stalled" else "failed", exc.code, exc.public_details)
        raise
    except BaseException:
        monitor.finish("failed", "operation_failed")
        raise
    monitor.finish("completed", None)


class _Silent:
    """The monitor of a call made without one: tests and library callers that pass no monitor."""

    def phase(self, name: str) -> None:
        if name not in PHASES:
            raise AssistantError("liveness_phase_invalid")

    def received(self, count: int) -> None:
        pass

    def activity(self) -> None:
        pass

    def usage(self, input_tokens, output_tokens) -> None:
        pass


SILENT = _Silent()


def trace(monitor):
    """An httpcore trace callback: the request body is sent, so the call now waits for the model."""

    def observe(name: str, _info) -> None:
        if name.endswith("send_request_body.complete"):
            monitor.phase("waiting")
        elif name.endswith(".complete"):
            monitor.activity()

    return observe
