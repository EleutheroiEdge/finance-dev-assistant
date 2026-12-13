"""`finassist status`: the current or last model call, from the status file and the audit trail. Reads only."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import re

from .config import valid_model
from .errors import AssistantError
from .liveness import LABELS, PHASES, STATES, STATUS_FILE, STATUS_MAX_BYTES, STATUS_SCHEMA, defaults, duration, size_text
from .security import canonical, regular_path

REPORT_SCHEMA = "finassist.run-status-report/1"
RECENT_CALLS = 20
_TEXT = (("provider", 40), ("command", 40), ("code", 81))
_STAMPS = ("started_at", "updated_at", "last_activity_at")
_NUMBERS = ("elapsed_seconds", "idle_seconds", "status_write_seconds")
_COUNTS = ("bytes_received", "input_tokens", "output_tokens")
# What liveness.Monitor writes in every file. The other texts and counts are null until they are known.
_ALWAYS = frozenset({"provider", "model", "bytes_received"})
_KEYS = frozenset({"schema", "run_id", "state", "phase", "billing", "model", *(key for key, _ in _TEXT), *_STAMPS,
                   *_NUMBERS, *_COUNTS})


def _stamp(value) -> datetime:
    if not isinstance(value, str) or len(value) > 40:
        raise ValueError("timestamp")
    stamp = datetime.fromisoformat(value)
    if stamp.tzinfo is None:
        raise ValueError("timestamp")
    return stamp


def _checked(document) -> dict:
    """The status file as written by liveness.Monitor, or a refusal: nothing else in it is shown."""
    try:
        if not isinstance(document, dict) or set(document) != _KEYS or document["schema"] != STATUS_SCHEMA:
            raise ValueError("shape")
        if document["state"] not in STATES or document["phase"] not in PHASES:
            raise ValueError("state")
        if document["billing"] not in {"unknown", "settled"}:
            raise ValueError("billing")
        run = document["run_id"]
        if run is not None and (not isinstance(run, str) or not re.fullmatch(r"[0-9a-f]{32}", run)):
            raise ValueError("run")
        if any(document[key] is None for key in _ALWAYS):
            raise ValueError("missing")
        for key, limit in _TEXT:
            value = document[key]
            if value is not None and (not isinstance(value, str) or len(value) > limit
                                      or not re.fullmatch(r"[A-Za-z0-9._:/-]*", value)):
                raise ValueError(key)
        model = document["model"]
        if not isinstance(model, str) or (model and not valid_model(model)):
            raise ValueError("model")
        for key in _STAMPS:
            _stamp(document[key])
        for key in _NUMBERS:
            value = document[key]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value < 10**9:
                raise ValueError(key)
        for key in _COUNTS:
            value = document[key]
            if value is not None and (type(value) is not int or not 0 <= value < 10**12):
                raise ValueError(key)
    except (KeyError, TypeError, ValueError) as exc:
        raise AssistantError("run_status_invalid") from exc
    return document


def read_status(state_dir: Path, *, now: datetime | None = None) -> dict:
    """The last model call recorded in this state folder, and whether its process still reports.

    A running call rewrites the file every few seconds while it waits. When a running call has not done so for
    several of those intervals, its process ended without recording an outcome (killed, or the machine slept):
    `responding` is false. That is a statement about the reporting process, never about the provider.
    """
    now = now or datetime.now(timezone.utc)
    path = regular_path(Path(state_dir) / STATUS_FILE)
    if not path.is_file():
        return {"schema": REPORT_SCHEMA, "call": None, "responding": None, "seconds_since_update": None}
    if path.stat().st_size > STATUS_MAX_BYTES:
        raise AssistantError("run_status_invalid")
    try:
        document = json.loads(path.read_bytes().decode("utf-8"))
    except (UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise AssistantError("run_status_invalid") from exc
    call = _checked(document)
    since = max(0.0, (now - _stamp(call["updated_at"])).total_seconds())
    responding = None
    if call["state"] == "running":
        allowed = call["status_write_seconds"] * defaults()["missed_writes_before_silent"]
        responding = since <= allowed + 1
    return {"schema": REPORT_SCHEMA, "call": call, "responding": responding, "seconds_since_update": round(since, 1)}


def recent_calls(ledger_path: Path, limit: int = RECENT_CALLS) -> list[dict]:
    """The latest finished model calls from the verified audit trail, newest first. Metadata only.

    Each row carries what its review_requested event recorded about the request (profile, and the knowledge the
    packet carried, when it carried any), matched by the call's spend reservation.
    """
    from .ledger import Ledger

    if not Path(ledger_path).is_file():
        return []
    rows, waiting = [], {}
    with Ledger(ledger_path, read_only=True) as ledger, ledger.transaction():
        ledger.verify()
        query = ("SELECT payload FROM events WHERE payload LIKE '%\"model_call_finished\"%' "
                 "OR payload LIKE '%\"review_requested\"%' ORDER BY seq DESC")
        for (raw,) in ledger.db.execute(query):
            event = json.loads(raw)
            kind, reservation = event.get("event"), event.get("reservation")
            if kind == "model_call_finished" and len(rows) < limit:
                row = {key: event.get(key) for key in (
                    "run_id", "outcome", "code", "elapsed_ms", "bytes_received", "billing", "recorded_at")}
                row.update(profile=None, knowledge=None)
                rows.append(row)
                if isinstance(reservation, str):
                    waiting[reservation] = row
            elif kind == "review_requested" and isinstance(reservation, str) and reservation in waiting:
                row = waiting.pop(reservation)
                row.update(profile=event.get("profile"), knowledge=event.get("knowledge"))
            if len(rows) >= limit and not waiting:
                break
    return rows


def live_times(report: dict) -> tuple[float, float, float]:
    """Elapsed, idle and seconds since the last write. A running call has gone on since the file was written, so
    both elapsed and idle grow by that time; a finished call's are final. Idle never exceeds elapsed."""
    call, since = report["call"], report.get("seconds_since_update") or 0
    grow = since if call["state"] == "running" else 0
    return call["elapsed_seconds"] + grow, call["idle_seconds"] + grow, since


def status_text(report: dict) -> str:
    """The human view of a status report: two or three short lines."""
    call = report.get("call")
    if not call:
        return "No model call recorded in this state folder yet.\n"
    state = call["state"]
    elapsed, idle, since = live_times(report)
    heading = "Model call: " + state
    if state == "running":
        heading += " (" + LABELS[call["phase"]] + ")"
    elif call["code"]:
        heading += " (" + call["code"] + ")"
    lines = [heading,
             "  " + ", ".join([duration(elapsed) + " elapsed", size_text(call["bytes_received"]) + " received",
                                "last activity " + duration(idle) + " ago" if state == "running"
                                else "finished " + duration(since) + " ago"]),
             "  " + ", ".join(part for part in (
                 call["provider"] and "provider " + call["provider"], call["model"] and "model " + call["model"],
                 call["command"] and "command " + call["command"],
                 call["run_id"] and "run " + call["run_id"][:8]) if part)]
    if call["input_tokens"] is not None or call["output_tokens"] is not None:
        lines.append(f"  tokens: {call['input_tokens']} in, {call['output_tokens']} out")
    if state != "running" and call["billing"] == "unknown":
        lines.append("  Billing unknown: the provider may have charged. Record the actual charge with "
                     "finassist reconcile-budget before retrying.")
    if report.get("responding") is False:
        lines.append(f"  No update for {duration(report['seconds_since_update'])}: the process ended without "
                     "recording an outcome. Reconcile before retrying.")
    return "\n".join(lines) + "\n"


def run_status(args) -> int:
    """Print the status report as JSON (the default) or text. Creates nothing."""
    from .state_location import state_location

    folder, origin = state_location(args, refuse=False)
    report = read_status(folder)
    report["state_dir_source"] = origin
    if getattr(args, "format", "json") == "text":
        print(status_text(report), end="")
    else:
        print(canonical(report).decode())
    return 0
