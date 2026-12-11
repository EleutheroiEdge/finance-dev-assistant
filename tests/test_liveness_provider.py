"""Liveness of a real call path: a slow reply is never stopped, a dead connection is, and every outcome is recorded."""

from dataclasses import replace
import errno
import json

import httpx
import pytest

from finassist import liveness, providers
from finassist.cli import main
from finassist.config import save_config
from finassist.errors import AssistantError
from finassist.ledger import Ledger
from finassist.review import review_packet
from finassist.scope import build_packet
from test_providers_review import envelope, model_config, response


class Slow(httpx.SyncByteStream):
    """A reply that arrives in pieces, minutes apart on a fake clock."""

    def __init__(self, body: bytes, clock: list, gap: float, pieces: int = 4):
        self.body, self.clock, self.gap, self.pieces = body, clock, gap, pieces

    def __iter__(self):
        size = -(-len(self.body) // self.pieces)
        for start in range(0, len(self.body), size):
            self.clock[0] += self.gap
            yield self.body[start:start + size]


class Interrupting(httpx.BaseTransport):
    def handle_request(self, request):
        request.extensions["trace"]("http11.send_request_body.complete", {})
        raise KeyboardInterrupt


def lost(_request):
    try:
        raise TimeoutError(errno.ETIMEDOUT, "synthetic: keep-alive probes unanswered")
    except OSError as cause:
        raise httpx.ReadError("synthetic") from cause


def events(path):
    with Ledger(path) as ledger:
        return [row["payload"] for row in ledger.events()]


@pytest.fixture
def packet(repository, monkeypatch):
    repo, base, head = repository
    monkeypatch.setenv("OPENAI_API_KEY", "fictional")
    from finassist.config import Config
    return build_packet(repo, base, head, Config())


def review(packet, path, transport, **config):
    return review_packet(packet, replace(model_config(), **config), path, network_approved=True,
                         approved_packet_hash=packet["packet_hash"], transport=transport)


def test_a_slow_reply_is_never_stopped_however_long_its_silences(packet, tmp_path, monkeypatch):
    clock = [0.0]
    monkeypatch.setattr(providers.time, "monotonic", lambda: clock[0])
    body = json.dumps(envelope(json.dumps(response(packet)))).encode()
    # Five-minute silences, longer than the stall window, inside a generous total limit.
    transport = httpx.MockTransport(lambda _: httpx.Response(200, stream=Slow(body, clock, gap=300)))
    report = review(packet, tmp_path / "audit.sqlite", transport, stall_seconds=120, timeout_seconds=3600)
    assert report["status"] == "findings" and clock[0] == 1200
    written = json.loads((tmp_path / liveness.STATUS_FILE).read_text(encoding="utf-8"))
    assert written["state"] == "completed" and written["billing"] == "settled"
    assert written["bytes_received"] == len(body) and written["output_tokens"] == 100
    recorded = events(tmp_path / "audit.sqlite")
    phases = [event["phase"] for event in recorded if event["event"] == "model_call_progress"]
    assert phases == ["sending", "receiving", "validating"]
    finished = [event for event in recorded if event["event"] == "model_call_finished"]
    assert len(finished) == 1 and finished[0]["outcome"] == "completed"
    assert finished[0]["reservation"] == report["reservation"]


def test_the_total_limit_still_applies_and_keeps_its_own_code(packet, tmp_path, monkeypatch):
    clock = [0.0]
    monkeypatch.setattr(providers.time, "monotonic", lambda: clock[0])
    body = json.dumps(envelope(json.dumps(response(packet)))).encode()
    transport = httpx.MockTransport(lambda _: httpx.Response(200, stream=Slow(body, clock, gap=300)))
    with pytest.raises(AssistantError, match="provider_deadline_exceeded"):
        review(packet, tmp_path / "audit.sqlite", transport, timeout_seconds=600)


def test_a_dead_connection_is_reported_as_stalled_with_billing_unknown(packet, tmp_path):
    with pytest.raises(AssistantError) as raised:
        review(packet, tmp_path / "audit.sqlite", httpx.MockTransport(lost))
    assert raised.value.code == "provider_stalled" and raised.value.public_details == {"stall_seconds": 120}
    written = json.loads((tmp_path / liveness.STATUS_FILE).read_text(encoding="utf-8"))
    assert (written["state"], written["code"], written["billing"]) == ("stalled", "provider_stalled", "unknown")
    with Ledger(tmp_path / "audit.sqlite") as ledger:
        assert len(ledger.open_reservations()) == 1


def test_with_probes_off_a_timed_out_connection_is_an_ordinary_connection_failure(packet, tmp_path):
    with pytest.raises(AssistantError, match="provider_connection_failed"):
        review(packet, tmp_path / "audit.sqlite", httpx.MockTransport(lost), stall_seconds=0)


@pytest.mark.parametrize("failure,code", [
    (httpx.ReadTimeout("synthetic"), "provider_timeout"),
    (httpx.ReadError("synthetic"), "provider_connection_failed"),
    (httpx.ConnectError("synthetic"), "provider_connection_failed"),
])
def test_other_failures_keep_their_codes(packet, tmp_path, failure, code):
    def fail(_request):
        raise failure

    with pytest.raises(AssistantError, match=code):
        review(packet, tmp_path / "audit.sqlite", httpx.MockTransport(fail))
    assert json.loads((tmp_path / liveness.STATUS_FILE).read_text(encoding="utf-8"))["state"] == "failed"


def test_the_default_transport_probes_idle_connections(packet, tmp_path, monkeypatch):
    built, given = [], []
    reply = envelope(json.dumps(response(packet)))
    real_client = httpx.Client

    def transport(**options):
        built.append(options)
        return httpx.MockTransport(lambda _: httpx.Response(200, json=reply))

    def client(**options):
        given.append(options["transport"])
        if options["transport"] is None:  # probes off: the client would build its own; answer without a network
            options["transport"] = httpx.MockTransport(lambda _: httpx.Response(200, json=reply))
        return real_client(**options)

    monkeypatch.setattr(httpx, "HTTPTransport", transport)
    monkeypatch.setattr(httpx, "Client", client)
    review(packet, tmp_path / "first.sqlite", None)
    assert built == [{"trust_env": False, "socket_options": liveness.keepalive_options(120)}]
    review(packet, tmp_path / "second.sqlite", None, stall_seconds=45)
    assert built[-1]["socket_options"] == liveness.keepalive_options(45)
    review(packet, tmp_path / "third.sqlite", None, stall_seconds=0)
    assert len(built) == 2 and given[-1] is None


def test_the_send_finishing_moves_the_call_to_waiting_for_the_model(packet, tmp_path, monkeypatch):
    seen = []
    original = liveness.Monitor.phase

    def record(self, name):
        seen.append(name)
        original(self, name)

    class Traced(httpx.BaseTransport):
        def handle_request(self, request):
            request.extensions["trace"]("http11.send_request_headers.complete", {})
            request.extensions["trace"]("http11.send_request_body.complete", {})
            return httpx.Response(200, json=envelope(json.dumps(response(packet))))

    monkeypatch.setattr(liveness.Monitor, "phase", record)
    review(packet, tmp_path / "audit.sqlite", Traced())
    assert seen == ["sending", "waiting", "receiving", "validating"]


def _cli_review(packet, tmp_path, capsys):
    config_path, packet_path = tmp_path / "finassist.json", tmp_path / "packet.json"
    save_config(config_path, model_config())
    packet_path.write_text(json.dumps(packet), encoding="utf-8")
    capsys.readouterr()
    return ["--config", str(config_path), "--audit-dir", str(tmp_path / "state"), "review", "--packet",
            str(packet_path), "--approve-packet", packet["packet_hash"], "--allow-network",
            "--output", str(tmp_path / "report.json")]


def test_stdout_stays_json_and_a_quick_call_prints_nothing_on_stderr(packet, tmp_path, capsys, monkeypatch):
    reply = envelope(json.dumps(response(packet)))
    monkeypatch.setattr(httpx, "HTTPTransport", lambda **_: httpx.MockTransport(lambda _: httpx.Response(200, json=reply)))
    arguments = _cli_review(packet, tmp_path, capsys)
    assert main(arguments) == 0
    captured = capsys.readouterr()
    assert [json.loads(line)["status"] for line in captured.out.splitlines()] == ["findings"]
    assert captured.err == ""
    assert main(["--audit-dir", str(tmp_path / "state"), "status"]) == 0
    call = json.loads(capsys.readouterr().out)["call"]
    assert (call["state"], call["command"], call["billing"]) == ("completed", "review", "settled")


def test_ctrl_c_is_recorded_as_interrupted_with_billing_unknown(packet, tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(httpx, "HTTPTransport", lambda **_: Interrupting())
    arguments = _cli_review(packet, tmp_path, capsys)
    with pytest.raises(KeyboardInterrupt):
        main(arguments)
    assert capsys.readouterr().out == ""
    recorded = events(tmp_path / "state" / "audit.sqlite")
    finished = [event for event in recorded if event["event"] == "model_call_finished"]
    assert finished[0]["outcome"] == "interrupted" and finished[0]["billing"] == "unknown"
    # The command's own record is the audit chain's, unchanged: a failure whose outcome a person reconciles.
    assert recorded[-1]["event"] == "command_failed" and recorded[-1]["code"] == "operation_failed"
    with Ledger(tmp_path / "state" / "audit.sqlite") as ledger:
        assert len(ledger.open_reservations()) == 1
    assert main(["--audit-dir", str(tmp_path / "state"), "status", "--format", "text"]) == 0
    text = capsys.readouterr().out
    assert text.startswith("Model call: interrupted") and "Billing unknown" in text
