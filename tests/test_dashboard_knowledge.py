"""The dashboard's Knowledge API: read-only, token-bound, and exactly what `finassist knowledge` reports."""

import http.client
import json
import threading
from urllib.parse import quote

import pytest

from finassist.cli import main
from finassist.dashboard import DashboardServer, DashboardState
from finassist.knowledge import DirectoryReader

from knowledge_cases import meta, write_pack


@pytest.fixture
def served(tmp_path, monkeypatch):
    """A configuration with one organisation pack beside it and no shipped packs, served on loopback."""
    empty = tmp_path / "no-built-in"
    empty.mkdir()
    monkeypatch.setattr("finassist.knowledge_layers.ResourceReader", lambda: DirectoryReader(empty))
    write_pack(tmp_path / "config/packs", "house", [
        meta("us.irc.1091", "statute", topics=["tax"],
             triggers={"keywords": ["wash sale"], "paths": ["src/tax/*"], "identifiers": ["wash_sale_window"]}),
        meta("acme.rule.stale", review_by="2026-01-31", topics=["ops"]),
        meta("acme.rule.draft", status="draft", verified=None, topics=["ops"]),
    ])
    config = tmp_path / "config/finassist.json"
    config.write_text(json.dumps({"knowledge": {"paths": ["packs/house"], "as_of": "2026-12-10"}}), encoding="utf-8")
    state = DashboardState(config, tmp_path / "state")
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

        yield tmp_path, config, state, get
        server.shutdown()
        thread.join(timeout=5)


def cli(capsys, config, *argv):
    assert main(["--config", str(config), *argv]) == 0
    return json.loads(capsys.readouterr().out)


def test_every_knowledge_route_needs_the_session_token(served):
    *_, get = served
    for target in ("/api/knowledge", "/api/knowledge/search/wash", "/api/knowledge/entries/us.irc.1091"):
        assert get(target, token=False) == (403, {"code": "session_token_required"})


def test_the_overview_is_what_list_and_search_report_with_no_entry_text(served, capsys):
    root, config, state, get = served
    status, overview = get("/api/knowledge")
    assert status == 200
    assert overview["listing"] == cli(capsys, config, "knowledge", "list")
    assert overview["entries"] == cli(capsys, config, "knowledge", "search")["entries"]
    assert all("body" not in entry and "meta" not in entry for entry in overview["entries"])
    assert "In short" not in json.dumps(overview)  # the entries' text stays behind `show`
    assert overview["format"]["statuses"] == ["draft", "verified", "superseded"]
    assert "statute" in overview["format"]["kinds"]
    settings = overview["settings"]
    assert settings["paths"] == {"value": ["packs/house"], "source": "configuration"}
    assert settings["as_of"] == {"value": "2026-12-10", "source": "configuration"}
    assert settings["enabled"] == {"value": True, "source": "default"}
    assert not state.ledger_path.parent.exists()  # reading knowledge writes nothing


def test_search_matches_entry_text_but_returns_only_summaries(served, capsys):
    _, config, _, get = served
    status, found = get("/api/knowledge/search/" + quote("wash sale", safe=""))
    assert status == 200 and found == cli(capsys, config, "knowledge", "search", "wash sale")
    assert [entry["id"] for entry in found["entries"]] == ["us.irc.1091"]
    assert all("body" not in entry for entry in found["entries"])
    assert get("/api/knowledge/search/" + quote("a/b?c#d", safe=""))[0] == 200  # any text, kept in the path
    assert get("/api/knowledge/search/" + "x" * 201) == (409, {"code": "request_target_invalid"})


def test_one_entry_is_exactly_what_show_prints(served, capsys):
    _, config, _, get = served
    status, entry = get("/api/knowledge/entries/us.irc.1091")
    assert status == 200 and entry == cli(capsys, config, "knowledge", "show", "us.irc.1091")
    assert entry["body"].startswith("## In short") and entry["meta"]["sources"]
    assert get("/api/knowledge/entries/acme.rule.unknown") == (409, {"code": "knowledge_entry_unknown"})
    assert get("/api/knowledge/other")[0] == 404
    assert get("/api/knowledge?text=wash") == (409, {"code": "request_target_invalid"})


def test_only_the_three_documented_targets_are_routes(served):
    *_, get = served
    for target in ("/api/knowledge/", "/api/knowledge//", "/api/knowledge/search", "/api/knowledge/entries",
                   "/api/knowledge/packs/house", "/api/knowledgex"):
        assert get(target) == (404, {"code": "not_found"}), target
    status, found = get("/api/knowledge/search/")  # no text: every entry, as `knowledge search` without text
    assert status == 200 and found["count"] == 3
    assert get("/api/knowledge/entries/") == (409, {"code": "knowledge_entry_unknown"})


@pytest.mark.parametrize("identifier", ["us.irc.1091%2Fx", "us.irc.1091/", "..%2F..%2Ffinassist.json", "%2Fetc%2Fpasswd"])
def test_an_entry_id_with_a_slash_names_no_entry_and_no_file(served, identifier):
    *_, get = served
    assert get("/api/knowledge/entries/" + identifier) == (409, {"code": "knowledge_entry_unknown"})


ROUTES = ("/api/knowledge", "/api/knowledge/search/wash", "/api/knowledge/entries/us.irc.1091")


def test_a_pack_folder_that_is_missing_is_a_code_on_every_route(served):
    _, config, _, get = served
    config.write_text(json.dumps({"knowledge": {"paths": ["packs/absent"]}}), encoding="utf-8")
    for target in ROUTES:
        assert get(target) == (409, {"code": "knowledge_pack_unavailable"}), target


def test_a_damaged_pack_is_counted_as_an_issue_and_the_page_still_loads(served, capsys):
    root, config, _, get = served
    (root / "config/packs/house/pack.json").write_text("{not json", encoding="utf-8")
    status, overview = get("/api/knowledge")
    assert status == 200 and overview["listing"] == cli(capsys, config, "knowledge", "list")
    assert overview["listing"]["issues"] == 1 and overview["listing"]["packs"] == [] and overview["entries"] == []
    assert get(ROUTES[1]) == (200, {"as_of": "2026-12-10", "count": 0, "entries": []})
    assert get(ROUTES[2]) == (409, {"code": "knowledge_entry_unknown"})
