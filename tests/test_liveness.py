"""Liveness of a model call: the status file, its audit events, the quiet stderr line and the status reader."""

from datetime import datetime, timedelta, timezone
import errno
import io
import json
import socket

import httpcore
from httpcore._backends.sync import SyncStream
import httpx
import pytest

from finassist import liveness, run_status
from finassist.cli import main
from finassist.config import Config
from finassist.errors import AssistantError
from finassist.security import canonical
from finassist.state_report import state_report


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class Terminal(io.StringIO):
    def isatty(self):
        return True


@pytest.fixture(autouse=True)
def loud():
    token = liveness.configure(quiet=False, command="review")
    yield
    liveness.restore(token)


def monitor(tmp_path, *, clock=None, stream=None, audit=None, line_seconds=30):
    return liveness.Monitor(tmp_path, provider="openai", model="synthetic-model", line_seconds=line_seconds,
                            audit=audit, stream=stream if stream is not None else io.StringIO(),
                            clock=clock or Clock())


def status(tmp_path):
    return json.loads((tmp_path / liveness.STATUS_FILE).read_text(encoding="utf-8"))


def test_phases_are_written_to_the_status_file_and_the_audit_trail(tmp_path):
    events, clock = [], Clock()
    watched = monitor(tmp_path, clock=clock, audit=events.append)
    watched.start()
    assert status(tmp_path)["phase"] == "preparing" and status(tmp_path)["state"] == "running"
    for phase in ("sending", "waiting"):
        clock.now += 5
        watched.phase(phase)
    watched.phase("waiting")  # the same phase again is not a new event
    clock.now += 100
    watched.phase("receiving")
    watched.received(512)
    watched.finish("completed", None)
    written = status(tmp_path)
    assert written["state"] == "completed" and written["bytes_received"] == 512
    assert written["elapsed_seconds"] == 110 and written["command"] == "review"
    assert [event["phase"] for event in events[:-1]] == ["sending", "waiting", "receiving"]
    assert events[-1] == {"event": "model_call_finished", "outcome": "completed", "elapsed_ms": 110_000,
                          "bytes_received": 512, "billing": "unknown"}
    run_status._checked(written)  # what the writer writes, the reader accepts


def test_status_writes_are_throttled_while_bytes_arrive(tmp_path, monkeypatch):
    writes, clock = [], Clock()
    original = liveness.write_private
    monkeypatch.setattr(liveness, "write_private", lambda *a, **k: (writes.append(1), original(*a, **k)))
    watched = monitor(tmp_path, clock=clock)
    watched.start()
    watched.phase("receiving")
    before = len(writes)
    for _ in range(1000):
        clock.now += 0.01  # ten seconds of small blocks
        watched.received(10)
    assert len(writes) - before <= 10 / liveness.defaults()["status_write_seconds"] + 1
    watched.finish("completed", None)
    assert status(tmp_path)["bytes_received"] == 10_000


def test_an_unwritable_state_folder_never_fails_the_call(tmp_path):
    blocker = tmp_path / "file"
    blocker.write_text("not a folder")
    watched = liveness.Monitor(blocker, provider="openai", model="m", line_seconds=30, stream=io.StringIO())
    watched.start()
    watched.phase("sending")
    watched.finish("completed", None)
    assert not watched.writable


@pytest.mark.parametrize("raised,state,code", [
    (KeyboardInterrupt(), "interrupted", "interrupted"),
    (AssistantError("provider_stalled"), "stalled", "provider_stalled"),
    (AssistantError("provider_timeout"), "failed", "provider_timeout"),
    (RuntimeError("synthetic"), "failed", "operation_failed"),
])
def test_every_outcome_is_recorded_with_billing_unknown(tmp_path, raised, state, code):
    events = []
    config = Config(provider="openai", model="synthetic-model")
    with pytest.raises(type(raised)):
        with liveness.watch(tmp_path, config, audit=events.append, stream=io.StringIO()) as watched:
            watched.phase("waiting")
            raise raised
    written = status(tmp_path)
    assert (written["state"], written["code"], written["billing"]) == (state, code, "unknown")
    assert events[-1]["outcome"] == state and events[-1]["code"] == code and events[-1]["billing"] == "unknown"


def test_a_progress_event_that_cannot_be_written_never_ends_the_call(tmp_path):
    calls = []

    def broken(event):
        calls.append(event)
        raise OSError("synthetic audit failure")

    watched = monitor(tmp_path, audit=broken)
    watched.phase("sending")
    watched.phase("waiting")
    watched.finish("completed", None)
    assert len(calls) == 1 and status(tmp_path)["state"] == "completed"  # one failure stops further attempts


def test_a_pipe_gets_a_sparse_line_and_a_quick_call_prints_nothing(tmp_path):
    clock, stream = Clock(), io.StringIO()
    watched = monitor(tmp_path, clock=clock, stream=stream)
    watched.phase("waiting")
    for _ in range(29):
        clock.now += 1
        watched._render()
    assert stream.getvalue() == ""
    for _ in range(61):
        clock.now += 1
        watched._render()
    lines = stream.getvalue().splitlines()
    assert len(lines) == 3 and lines[0].startswith("finassist: waiting for the model, 30s, 0 B received")
    watched.finish("completed", None)
    assert stream.getvalue().count("\n") == 3 and "\r" not in stream.getvalue()


def test_a_terminal_gets_one_line_rewritten_in_place_and_cleared(tmp_path):
    clock, stream = Clock(), Terminal()
    watched = monitor(tmp_path, clock=clock, stream=stream)
    watched._render()
    assert stream.getvalue() == ""  # nothing for the first moments
    for _ in range(5):
        clock.now += 1
        watched._render()
    assert "\n" not in stream.getvalue() and stream.getvalue().count("\r") == 4
    watched.finish("completed", None)
    assert stream.getvalue().endswith("\r")


def test_quiet_shows_nothing(tmp_path):
    liveness.configure(quiet=True, command="review")
    clock, stream = Clock(), Terminal()
    watched = monitor(tmp_path, clock=clock, stream=stream)
    clock.now += 100
    watched._render()
    watched.finish("completed", None)
    assert stream.getvalue() == ""


def test_keepalive_probes_cover_the_stall_window():
    options = dict(((level, name), value) for level, name, value in liveness.keepalive_options(120))
    assert options[(socket.SOL_SOCKET, socket.SO_KEEPALIVE)] == 1
    if hasattr(socket, "TCP_KEEPIDLE"):
        idle = options[(socket.IPPROTO_TCP, socket.TCP_KEEPIDLE)]
        interval, count = options[(socket.IPPROTO_TCP, socket.TCP_KEEPINTVL)], options[(socket.IPPROTO_TCP, socket.TCP_KEEPCNT)]
        assert (idle, interval, count) == (60, 15, 4) and idle + interval * count == 120
    assert liveness.keepalive_options(0) == []


class WindowsTimedOut(OSError):
    winerror = 10060  # WSAETIMEDOUT, as Windows reports it


def read_through_httpcore(failure: OSError) -> Exception:
    """The exception httpcore's own socket stream raises for a socket error: its mapping, not a hand-built one."""

    class Failing:
        def settimeout(self, _timeout):
            pass

        def recv(self, _size):
            raise failure

    try:
        SyncStream(Failing()).read(1)
    except (httpcore.ReadTimeout, httpcore.ReadError) as error:
        return error
    raise AssertionError("no error")


def test_only_a_connection_the_system_timed_out_counts_as_lost():
    timed_out = read_through_httpcore(OSError(errno.ETIMEDOUT, "Connection timed out"))
    assert isinstance(timed_out, httpcore.ReadTimeout)  # a TimeoutError since Python 3.10: not a ReadError
    assert liveness.lost_connection(timed_out)
    assert liveness.lost_connection(read_through_httpcore(WindowsTimedOut("synthetic")))
    assert not liveness.lost_connection(read_through_httpcore(socket.timeout("timed out")))
    assert not liveness.lost_connection(read_through_httpcore(ConnectionResetError(errno.ECONNRESET, "reset")))
    assert not liveness.lost_connection(httpx.ReadTimeout("synthetic"))


def test_an_unknown_phase_is_refused():
    with pytest.raises(AssistantError, match="liveness_phase_invalid"):
        liveness.SILENT.phase("thinking")


def _write_status(folder, **changes):
    watched = monitor(folder)
    watched.start()
    watched.status.update(changes)
    with watched.lock:
        watched._write(force=True)
    watched.stopped.set()
    watched.thread.join()
    return status(folder)


def test_the_reader_reports_none_running_and_a_process_that_stopped_reporting(tmp_path):
    assert run_status.read_status(tmp_path)["call"] is None
    written = _write_status(tmp_path)
    updated = datetime.fromisoformat(written["updated_at"])
    report = run_status.read_status(tmp_path, now=updated + timedelta(seconds=3))
    assert report["call"]["phase"] == "preparing" and report["responding"] is True
    report = run_status.read_status(tmp_path, now=updated + timedelta(minutes=10))
    assert report["responding"] is False and report["seconds_since_update"] == 600
    assert "the process ended without recording an outcome" in run_status.status_text(report)


@pytest.mark.parametrize("change", [{"state": "sleeping"}, {"model": "bad model\n"}, {"extra": 1}, {"bytes_received": -1}])
def test_the_reader_refuses_a_file_it_did_not_write(tmp_path, change):
    written = _write_status(tmp_path)
    (tmp_path / liveness.STATUS_FILE).write_text(json.dumps({**written, **change}), encoding="utf-8")
    with pytest.raises(AssistantError, match="run_status_invalid"):
        run_status.read_status(tmp_path)


@pytest.mark.parametrize("state", ["running", "completed"])
@pytest.mark.parametrize("field", ["bytes_received", "updated_at", "provider", "model", "started_at", "last_activity_at"])
def test_a_field_the_writer_always_writes_cannot_be_null(tmp_path, capsys, field, state):
    """A null there made the text view fail on arithmetic; it is a damaged file, in both formats."""
    written = _write_status(tmp_path, state=state)
    assert all(written[key] is not None for key in ("bytes_received", "updated_at", "provider", "model"))
    (tmp_path / liveness.STATUS_FILE).write_text(json.dumps({**written, field: None}), encoding="utf-8")
    with pytest.raises(AssistantError, match="run_status_invalid"):
        run_status.read_status(tmp_path)
    for style in ("text", "json"):
        assert main(["status", "--state-dir", str(tmp_path), "--format", style]) == 2
        captured = capsys.readouterr()
        assert json.loads(captured.err)["code"] == "run_status_invalid" and not captured.out


@pytest.mark.parametrize("field", ["command", "code", "run_id", "input_tokens", "output_tokens"])
def test_a_field_not_yet_known_may_be_null(tmp_path, field):
    written = _write_status(tmp_path)
    (tmp_path / liveness.STATUS_FILE).write_text(json.dumps({**written, field: None}), encoding="utf-8")
    report = run_status.read_status(tmp_path)
    assert report["call"][field] is None and run_status.status_text(report)


def test_status_command_prints_json_or_text_and_creates_nothing(tmp_path, capsys):
    folder = tmp_path / "state"
    assert main(["status", "--state-dir", str(folder)]) == 0
    assert json.loads(capsys.readouterr().out)["call"] is None and not folder.exists()
    folder.mkdir()
    _write_status(folder, state="interrupted", code="interrupted")
    assert main(["status", "--state-dir", str(folder)]) == 0
    captured = capsys.readouterr()
    assert json.loads(captured.out)["call"]["state"] == "interrupted" and captured.err == ""
    assert main(["status", "--state-dir", str(folder), "--format", "text"]) == 0
    text = capsys.readouterr().out
    assert text.startswith("Model call: interrupted (interrupted)") and "reconcile-budget" in text


def test_the_state_inventory_knows_the_status_file(tmp_path):
    _write_status(tmp_path)
    report = state_report(tmp_path, user_directories=False)
    assert [entry["kind"] for entry in report["stores"]] == ["file"] and report["unknown"] == []


def test_defaults_are_data_and_validated(monkeypatch):
    assert liveness.defaults()["keepalive_probes"] == 4
    liveness.defaults.cache_clear()
    monkeypatch.setattr(json, "loads", lambda _text: {"status_write_seconds": 0})
    with pytest.raises(AssistantError, match="liveness_defaults_invalid"):
        liveness.defaults()
    monkeypatch.undo()
    liveness.defaults.cache_clear()


def test_the_stall_and_line_settings_are_validated_and_keep_old_hashes():
    from finassist.config import config_hash

    assert config_hash(Config()) == config_hash(Config(stall_seconds=120, progress_interval_seconds=30))
    for change in ({"stall_seconds": -1}, {"progress_interval_seconds": 1}, {"stall_seconds": True}):
        with pytest.raises(AssistantError, match="invalid_limit"):
            Config(**change).validate()
    assert Config(stall_seconds=0).validate().stall_seconds == 0


def test_status_timestamps_are_utc():
    assert datetime.fromisoformat(liveness._now()).tzinfo == timezone.utc


def _rewrite(folder, **changes):
    """Set fields the monitor computes itself (elapsed, idle) directly in the written file."""
    written = {**status(folder), **changes}
    (folder / liveness.STATUS_FILE).write_bytes(canonical(written) + b"\n")
    return written


def test_a_finished_call_keeps_its_times_and_shows_billing_unknown_even_when_completed(tmp_path):
    _write_status(tmp_path)
    written = _rewrite(tmp_path, state="completed", elapsed_seconds=95, idle_seconds=2)
    later = datetime.fromisoformat(written["updated_at"]) + timedelta(hours=2)
    text = run_status.status_text(run_status.read_status(tmp_path, now=later))
    assert "1m35s elapsed" in text and "finished 2h00m ago" in text and "Billing unknown" in text


def test_a_running_call_that_stopped_reporting_never_shows_more_idle_than_elapsed(tmp_path):
    _write_status(tmp_path)
    written = _rewrite(tmp_path, elapsed_seconds=30, idle_seconds=29)
    report = run_status.read_status(tmp_path, now=datetime.fromisoformat(written["updated_at"]) + timedelta(seconds=600))
    elapsed, idle, _ = run_status.live_times(report)
    assert (elapsed, idle) == (630, 629)
    assert "10m30s elapsed" in run_status.status_text(report) and "last activity 10m29s ago" in run_status.status_text(report)


@pytest.mark.parametrize("model", ["synthetic-model", "vendor/model:1.5", "m" * 201, "model@2025", "model name"])
def test_the_reader_accepts_exactly_the_models_a_configuration_accepts(tmp_path, model):
    try:
        Config(model=model).validate()
        accepted = True
    except AssistantError as error:
        assert error.code == "invalid_model_identifier"
        accepted = False
    _write_status(tmp_path, model=model)
    if accepted:
        assert run_status.read_status(tmp_path)["call"]["model"] == model
    else:
        with pytest.raises(AssistantError, match="run_status_invalid"):
            run_status.read_status(tmp_path)


def test_a_command_leaves_the_display_context_as_it_found_it(tmp_path, capsys):
    before = liveness._CONTEXT.get()
    assert main(["--quiet", "--audit-dir", str(tmp_path), "status"]) == 0
    capsys.readouterr()
    assert liveness._CONTEXT.get() == before
