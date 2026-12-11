"""The dashboard's Run activity API: read-only, token-bound, metadata only."""

import http.client
import io
import json
import threading

import pytest

from finassist import liveness
from finassist.config import Config, save_config
from finassist.dashboard import DashboardServer, DashboardState
from finassist.ledger import Ledger


@pytest.fixture
def served(tmp_path):
    path = tmp_path.resolve() / "configuration.json"
    save_config(path, Config())
    state = DashboardState(path, tmp_path.resolve() / "state")
    with DashboardServer(state) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        def get(target, *, token=True):
            headers = {"X-Finassist-Token": state.token} if token else {}
            connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=20)
            try:
                connection.request("GET", target, headers=headers)
                response = connection.getresponse()
                return response.status, json.loads(response.read())
            finally:
                connection.close()

        yield state, get
        server.shutdown()
        thread.join(timeout=5)


def test_activity_needs_the_session_token_and_creates_nothing(served):
    state, get = served
    assert get("/api/activity", token=False)[0] == 403
    status, body = get("/api/activity")
    assert status == 200 and body == {"status": {"schema": "finassist.run-status-report/1", "call": None,
                                                 "responding": None, "seconds_since_update": None}, "recent": []}
    assert not state.ledger_path.parent.exists()


def test_activity_shows_the_last_call_and_the_knowledge_each_finished_call_used(served):
    state, get = served
    folder = state.ledger_path.parent
    trace = {"rule_version": 1, "entries": [{"id": "synthetic.entry", "score": 3, "reasons": ["keyword 'wash sale'"]}]}
    with Ledger(state.ledger_path) as ledger:
        ledger.append({"event": "review_requested", "reservation": "a" * 32, "profile": "general", "knowledge": trace})
        ledger.append({"event": "review_requested", "reservation": "b" * 32, "profile": "general"})
        for reservation, outcome in (("a" * 32, "completed"), ("b" * 32, "interrupted")):
            watched = liveness.Monitor(folder, provider="openai", model="synthetic-model", line_seconds=30,
                                       audit=ledger.append, reservation=reservation, stream=io.StringIO())
            watched.start()
            watched.phase("waiting")
            watched.finish(outcome, None if outcome == "completed" else "interrupted")
    status, body = get("/api/activity")
    assert status == 200
    assert body["status"]["call"]["state"] == "interrupted" and body["status"]["call"]["billing"] == "unknown"
    newest, older = body["recent"]
    assert (newest["outcome"], newest["knowledge"]) == ("interrupted", None)
    assert (older["outcome"], older["profile"], older["knowledge"]) == ("completed", "general", trace)


def test_a_damaged_status_file_is_a_typed_error(served):
    state, get = served
    state.ledger_path.parent.mkdir()
    (state.ledger_path.parent / liveness.STATUS_FILE).write_text("{not json", encoding="utf-8")
    assert get("/api/activity") == (409, {"code": "run_status_invalid"})
