"""Knowledge-core follow-ups: the configuration folder survives a copy, issues name their layer, and the
packet room is counted in encoded bytes while the budget counts characters."""

from dataclasses import asdict, replace
import json

from finassist.config import config_hash, load_config
from finassist.knowledge_cli import configured_knowledge, stale_reasons
from finassist.knowledge_router import ChangedText, RouteContext, router_for
from finassist.security import canonical

from knowledge_cases import load, meta, write_pack


def test_a_copied_configuration_still_reads_its_packs_from_the_configuration_folder(tmp_path, monkeypatch):
    write_pack(tmp_path / "config/packs", "house", [meta("acme.rule.one")])
    (tmp_path / "config/finassist.json").write_text(json.dumps({"knowledge": {"paths": ["packs/house"]}}))
    config = load_config(tmp_path / "config/finassist.json")
    copied = replace(config, profile="general")
    monkeypatch.chdir(tmp_path)
    assert "acme.rule.one" in configured_knowledge(copied).entries
    # The folder is not part of the configuration's identity or its serialized form.
    assert config_hash(config) == config_hash(replace(config, knowledge=dict(config.knowledge)))
    assert asdict(config)["knowledge"] == {"paths": ["packs/house"]}
    assert b"config" not in canonical(asdict(config)["knowledge"])


def test_an_issue_of_a_built_in_entry_is_not_charged_to_the_organisation_entry_that_replaces_it(tmp_path):
    unsourced = meta("acme.shared", sources=[{"title": "Blog", "url": "https://blog.example/rule"}])
    base = load(tmp_path, built_in={"shared": [unsourced]}, organisation={"shared": [meta("acme.shared")]})
    assert base.issues == [{"code": "entry_official_source_missing", "pack": "shared", "entry": "acme.shared",
                            "field": "sources", "layer": "built-in"}]
    built_in = next(pack for pack in base.packs if pack.layer == "built-in").entries[0]
    assert base.entries["acme.shared"].layer == "organisation"
    assert "official_source_missing" not in stale_reasons(base.entries["acme.shared"], base)
    assert "official_source_missing" in stale_reasons(built_in, base)


def _two_entries(tmp_path):
    trigger = {"keywords": [], "paths": ["src/*"], "identifiers": []}
    return load(tmp_path, built_in={"core": [
        (meta("acme.a.accented", triggers=trigger), "## In short\n" + "é" * 600 + "\n"),
        (meta("acme.b.plain", triggers=trigger, authority_rank=3, kind="sro_rule"), "## In short\n" + "x" * 600 + "\n"),
    ]})


def _context():
    return RouteContext((ChangedText("src/a.py", "a = 1"),), ("src/a.py",), "general")


def test_the_packet_room_counts_encoded_bytes_and_the_budget_counts_characters(tmp_path):
    base = _two_entries(tmp_path)
    wide = router_for(base).select(_context())
    assert [item.id for item in wide.entries] == ["acme.a.accented", "acme.b.plain"]
    accented = wide.rendered["acme.a.accented"]
    # 600 accented characters fit the 8,000-character budget, but take 3,600 bytes in the packet.
    assert len(accented) < 1000 and len(canonical(accented)) > 3600
    tight = router_for(base, room_bytes=2000).select(_context())
    assert [item.id for item in tight.entries] == ["acme.b.plain"]
    assert tight.skipped == ({"id": "acme.a.accented", "reason": "over packet room"},)
    assert tight.budget_chars == base.settings.budget_chars
    trace = tight.record()
    assert trace["skipped"] == [{"id": "acme.a.accented", "reason": "over packet room"}]
    assert trace["budget_chars"] == base.settings.budget_chars and trace["total_chars"] <= trace["budget_chars"]


def test_the_chosen_text_never_takes_more_packet_bytes_than_the_room(tmp_path):
    base = _two_entries(tmp_path)
    for room in (0, 500, 1000, 2000, 4000, 5000, 9000):
        selection = router_for(base, room_bytes=room).select(_context())
        texts = [selection.rendered[item.id] for item in selection.entries]
        assert len(canonical("\n\n".join(texts))) - 2 <= room


def test_entries_after_a_prefix_broken_by_bytes_carry_the_same_reason(tmp_path):
    trigger = {"keywords": [], "paths": ["src/*"], "identifiers": []}
    base = load(tmp_path, built_in={"core": [
        (meta("acme.a.accented"), "## In short\n" + "é" * 600 + "\n"),
        (meta("acme.b.plain", triggers=trigger), "## In short\nshort\n"),
    ]}, settings={"always": ["acme.a.accented"]})
    selection = router_for(base, room_bytes=2000).select(_context())
    assert selection.entries == ()
    assert list(selection.skipped) == [{"id": "acme.a.accented", "reason": "over packet room"},
                                       {"id": "acme.b.plain", "reason": "over packet room"}]
