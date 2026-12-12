"""`finassist knowledge` commands: one JSON object each, documented exit codes and error codes."""

import json

import pytest

from finassist.cli import main
from finassist.guides import guide_text
from finassist.knowledge import DirectoryReader
from finassist.ledger import Ledger

from knowledge_cases import meta, write_pack


@pytest.fixture
def setup(tmp_path, monkeypatch):
    """A configuration whose organisation pack sits beside it, and no shipped packs."""
    empty = tmp_path / "no-built-in"
    empty.mkdir()
    monkeypatch.setattr("finassist.knowledge_layers.ResourceReader", lambda: DirectoryReader(empty))
    monkeypatch.chdir(tmp_path)
    write_pack(tmp_path / "config/packs", "house", [
        meta("us.irc.1091", "statute", triggers={"keywords": ["wash sale"], "paths": ["src/tax/*"],
                                                  "identifiers": ["wash_sale_window"]}, topics=["tax"]),
        meta("acme.rule.stale", review_by="2026-01-31", topics=["ops"]),
        meta("acme.rule.draft", status="draft", verified=None, topics=["ops"]),
    ])
    config = tmp_path / "config/finassist.json"
    config.write_text(json.dumps({"knowledge": {"paths": ["packs/house"], "as_of": "2026-12-10"}}))
    return tmp_path, ["--config", str(config), "--audit-dir", str(tmp_path / "state")]


def run(capsys, *argv):
    code = main(list(argv))
    out, err = capsys.readouterr()
    return code, (json.loads(out) if out.strip() else None), (json.loads(err) if err.strip() else None)


def test_list_show_and_search(setup, capsys):
    _root, options = setup
    code, listing, _ = run(capsys, *options, "knowledge", "list")
    assert code == 0 and listing["entries"] == 3
    assert listing["packs"][0]["by_status"] == {"draft": 1, "verified": 2, "superseded": 0}
    code, entry, _ = run(capsys, *options, "knowledge", "show", "us.irc.1091")
    assert code == 0 and entry["meta"]["citation"] == "17 CFR 000.0" and entry["body"].startswith("## In short")
    assert entry["ineligible"] is None and entry["sha256"]
    code, found, _ = run(capsys, *options, "knowledge", "search", "--topic", "ops", "--status", "draft")
    assert [row["id"] for row in found["entries"]] == ["acme.rule.draft"]
    code, found, _ = run(capsys, *options, "knowledge", "search", "wash sale")
    assert [row["id"] for row in found["entries"]] == ["us.irc.1091"]
    code, found, _ = run(capsys, *options, "knowledge", "search", "--authority", "1")
    assert [row["id"] for row in found["entries"]] == ["us.irc.1091"]
    code, _out, error = run(capsys, *options, "knowledge", "show", "acme.missing")
    assert code == 2 and error["code"] == "knowledge_entry_unknown" and error["hint"]


def test_check_lists_what_needs_updating(setup, capsys):
    _root, options = setup
    code, report, _ = run(capsys, *options, "knowledge", "check")
    assert code == 0
    assert {row["id"]: row["reasons"] for row in report["items"]} == {
        "acme.rule.stale": ["review_by_passed"], "acme.rule.draft": ["draft"]}
    code, _report, _ = run(capsys, *options, "knowledge", "check", "--strict")
    assert code == 1
    code, report, _ = run(capsys, *options, "knowledge", "check", "--as-of", "2025-12-01")
    assert [row["id"] for row in report["items"]] == ["acme.rule.draft"]


def test_validate_exits_one_on_issues(setup, capsys):
    root, options = setup
    code, report, _ = run(capsys, *options, "knowledge", "validate")
    assert code == 0 and report["valid"] is True
    bad = write_pack(root / "bad", "bad", [meta("acme.rule.bad", authority_rank=1)])
    code, report, _ = run(capsys, *options, "knowledge", "validate", str(bad))
    assert code == 1 and report["valid"] is False
    assert report["issues"] == [{"code": "entry_rank_mismatch", "pack": "bad", "entry": "acme.rule.bad",
                                 "field": "authority_rank", "layer": "organisation"}]


def test_route_explains_its_choice_without_a_model(setup, capsys):
    root, options = setup
    diff = root / "change.diff"
    diff.write_text("--- a/src/tax/lots.py\n+++ b/src/tax/lots.py\n@@ -1 +1 @@\n-x = 1\n+x = wash_sale_window()\n")
    code, selection, _ = run(capsys, *options, "knowledge", "route", "--diff", str(diff))
    assert code == 0 and selection["model_called"] is False
    assert selection["entries"][0]["id"] == "us.irc.1091" and selection["entries"][0]["score"] == 6
    assert selection["as_of"] == "2026-12-10"
    code, selection, _ = run(capsys, *options, "knowledge", "route", "--text", "a wash sale")
    assert selection["entries"] == []  # one keyword is below the minimum score
    code, selection, _ = run(capsys, *options, "knowledge", "route", "--paths", "src/other.py",
                             "--include-drafts")
    assert selection["entries"] == [] and selection["include_drafts"] is True
    code, _selection, error = run(capsys, *options, "knowledge", "route")
    assert code == 2 and error["code"] == "knowledge_route_input_required"
    code, _selection, error = run(capsys, *options, "knowledge", "route", "--text", "x", "--repo", str(root))
    assert code == 2 and error["code"] == "knowledge_repository_revision_required"


def test_propose_writes_a_proposal_and_audits_it_but_edits_no_pack(setup, capsys):
    root, options = setup
    pack = root / "config/packs/house"
    before = {path: path.read_bytes() for path in pack.rglob("*") if path.is_file()}
    output = root / "proposal.json"
    code, summary, _ = run(capsys, *options, "knowledge", "propose", "--output", str(output))
    assert code == 0 and summary["items"] == 2
    proposal = json.loads(output.read_text())
    assert proposal["experimental"] is True
    stale = next(item for item in proposal["items"] if item["id"] == "acme.rule.stale")
    assert stale["sources"][0]["url"].startswith("https://") and stale["suggested_checks"]
    assert {path: path.read_bytes() for path in pack.rglob("*") if path.is_file()} == before
    with Ledger(root / "state/audit.sqlite") as ledger:
        events = [row["payload"] for row in ledger.events()]
    written = next(event for event in events if event["event"] == "knowledge_proposal_written")
    assert written["items"] == 2 and written["proposal_sha256"] == summary["proposal_sha256"]
    code, _summary, error = run(capsys, *options, "knowledge", "propose", "--output", str(output))
    assert code == 2 and error["code"] == "output_exists"


def test_bad_command_line_dates_and_settings_are_refused(setup, capsys):
    root, options = setup
    code, _out, error = run(capsys, *options, "knowledge", "list", "--as-of", "2026-02-30")
    assert code == 2 and error["code"] == "invalid_knowledge_settings"
    config = root / "config/finassist.json"
    config.write_text(json.dumps({"knowledge": {"budget_chars": 0}}))
    code, _out, error = run(capsys, *options, "knowledge", "list")
    assert code == 2 and error["code"] == "invalid_limit" and error["option"] == "knowledge.budget_chars"


def test_the_guide_is_registered():
    text = guide_text("knowledge")
    assert text.startswith("# Knowledge packs") and "<<<REFERENCE-DATA" in text


def test_a_path_on_the_command_line_starts_at_the_current_folder(setup, capsys, tmp_path, monkeypatch):
    root, options = setup
    work = root / "work"
    write_pack(work, "local", [meta("acme.local.rule")])
    monkeypatch.chdir(work)
    code, report, _ = run(capsys, *options, "knowledge", "validate", "local")
    assert code == 0 and report["valid"] is True and report["entries"] == 1
    # The configuration's folder holds a pack of the same name that is not the one meant.
    write_pack(root / "config", "local", [meta("acme.config.rule", authority_rank=1)])
    code, report, _ = run(capsys, *options, "knowledge", "validate", "local")
    assert code == 0 and report["valid"] is True


def test_a_missing_source_is_reported_for_its_own_pack_only(setup, capsys):
    from finassist.knowledge_cli import stale_reasons
    from finassist.knowledge_layers import load_knowledge
    from finassist.knowledge_settings import knowledge_settings

    root, _options = setup
    unsourced = meta("acme.shared", sources=[{"title": "Blog", "url": "https://blog.example/rule"}])
    first = write_pack(root / "a", "first", [unsourced])
    second = write_pack(root / "b", "second", [meta("acme.shared")])
    base = load_knowledge(knowledge_settings({"paths": [str(first), str(second)], "as_of": "2026-12-10"}))
    by_pack = {pack.id: pack.entries[0] for pack in base.packs}
    assert "official_source_missing" in stale_reasons(by_pack["first"], base)
    assert "official_source_missing" not in stale_reasons(by_pack["second"], base)
