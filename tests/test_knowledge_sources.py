"""Knowledge in a packet is checked against the packs: strictly before it is sent, as information after."""

from dataclasses import replace
import json

import httpx
import pytest

from finassist.config import Config
from finassist.errors import AssistantError
from finassist.knowledge_review import boundaries
from finassist.readiness import verify_gate
from finassist.review import review_packet
from finassist.scope import build_packet
from finassist.security import digest

from conftest import command
from knowledge_cases import write_pack
from test_knowledge_review import cash_rule, configured, envelope, finding, model_config, no_shipped_packs, rehash  # noqa: F401
from test_readiness import make_gate_bundle


def _send(packet, config, tmp_path, monkeypatch, **kwargs):
    """A model review of `packet`; returns what reached the provider and the report."""
    monkeypatch.setenv("OPENAI_API_KEY", "fictional")
    sent = []

    def handler(request):
        sent.append(json.loads(request.content))
        return httpx.Response(200, json=envelope(json.dumps(finding(packet))))

    report = review_packet(packet, config, tmp_path / "audit.db", network_approved=True,
                           approved_packet_hash=packet["packet_hash"], transport=httpx.MockTransport(handler),
                           **kwargs)
    return sent, report


def _edit(packet, old, new):
    """The packet with entry text changed in place, its recorded entry hashes kept, and every outer hash
    redone, as a hand-made packet would be."""
    assert len(old) == len(new)
    block = dict(packet["knowledge"])
    assert old in block["text"]
    block["text"] = block["text"].replace(old, new)
    block["text_sha256"] = digest(block["text"].encode())
    return rehash({**packet, "knowledge": block})


def test_entry_text_edited_inside_the_packet_is_refused_before_anything_is_sent(repository, tmp_path, monkeypatch):
    repo, base, head = repository
    config = model_config(configured(tmp_path, [cash_rule()]))
    packet = build_packet(repo, base, head, config)
    sent, _report = _send(packet, config, tmp_path / "honest", monkeypatch)
    assert len(sent) == 1  # the packet as planned is sent
    forged = _edit(packet, "Deposits increase", "Deposits decrease")
    with pytest.raises(AssistantError) as caught:
        _send(forged, config, tmp_path / "forged", monkeypatch)
    assert caught.value.code == "packet_knowledge_changed"
    assert caught.value.public_details == {"count": 1}
    assert caught.value.local_details == {"entries": ["acme.cash.deposits"]}


def test_a_pack_changed_after_planning_refuses_the_send(repository, tmp_path, monkeypatch):
    repo, base, head = repository
    config = model_config(configured(tmp_path, [cash_rule()]))
    packet = build_packet(repo, base, head, config)
    configured(tmp_path, [cash_rule("## In short\nDeposits raise the cash balance.\n")])  # the same pack, edited
    with pytest.raises(AssistantError) as caught:
        _send(packet, config, tmp_path, monkeypatch)
    assert caught.value.code == "packet_knowledge_changed"


def test_an_entry_disabled_after_planning_refuses_the_send(repository, tmp_path, monkeypatch):
    repo, base, head = repository
    config = model_config(configured(tmp_path, [cash_rule()]))
    packet = build_packet(repo, base, head, config)
    disabled = model_config(configured(tmp_path, [cash_rule()], disabled=["acme.cash.deposits"]))
    with pytest.raises(AssistantError) as caught:
        _send(packet, disabled, tmp_path, monkeypatch)
    assert caught.value.code == "packet_knowledge_changed"
    assert caught.value.local_details == {"entries": ["acme.cash.deposits"]}


def test_an_entry_replaced_by_another_layer_after_planning_refuses_the_send(repository, tmp_path, monkeypatch):
    from finassist.knowledge import DirectoryReader
    from finassist.knowledge_review import knowledge_drift

    repo, base, head = repository
    built = tmp_path / "built-in"
    write_pack(built, "core", [cash_rule()])
    monkeypatch.setattr("finassist.knowledge_layers.ResourceReader", lambda: DirectoryReader(built))
    config = model_config(Config())
    packet = build_packet(repo, base, head, config)
    assert packet["knowledge"]["entries"][0]["layer"] == "built-in"
    # The organisation now replaces the entry, with the very same text: the packet's copy is no longer the
    # one this configuration uses.
    replaced = model_config(configured(tmp_path, [cash_rule()]))
    with pytest.raises(AssistantError) as caught:
        _send(packet, replaced, tmp_path, monkeypatch)
    assert caught.value.code == "packet_knowledge_changed"
    assert knowledge_drift(packet, replaced, repo)["changed"] == ["acme.cash.deposits"]
    assert knowledge_drift(packet, config, repo)["changed"] == []


def _repository_packet(repository):
    repo, base, _head = repository
    rule, body = cash_rule()
    write_pack(repo / "knowledge", "repo-pack", [(rule, body)])
    command(repo, "add", "knowledge")
    command(repo, "commit", "-m", "Synthetic pack")
    later = command(repo, "rev-parse", "HEAD")
    (repo / "src/cash.py").write_text("def balance(opening, deposits):\n    return opening + deposits\n",
                                      encoding="utf-8", newline="\n")
    command(repo, "add", "src/cash.py")
    command(repo, "commit", "-m", "Synthetic fix")
    newest = command(repo, "rev-parse", "HEAD")
    config = model_config(replace(Config(), knowledge={"repository_path": "knowledge"}))
    packet = build_packet(repo, later, newest, config)
    assert packet["knowledge"]["entries"][0]["layer"] == "repository"
    return repo, config, packet


def test_a_repository_entry_without_a_repository_is_refused_before_anything_is_sent(repository, tmp_path,
                                                                                     monkeypatch):
    repo, config, packet = _repository_packet(repository)
    with pytest.raises(AssistantError) as caught:
        _send(packet, config, tmp_path / "none", monkeypatch)
    assert caught.value.code == "packet_knowledge_source_unavailable"
    assert caught.value.public_details == {"layers": ["repository"]}
    sent, _report = _send(packet, config, tmp_path / "with", monkeypatch, repo=repo)
    assert len(sent) == 1


def test_verify_gate_still_passes_after_a_pack_change_and_reports_the_drift(repository, tmp_path, monkeypatch):
    repo = repository[0]
    folder = write_pack(tmp_path / "packs", "house", [cash_rule()])
    bundle = make_gate_bundle(repository, tmp_path, monkeypatch, knowledge={"paths": [str(folder)]})
    assert "knowledge" in bundle[0]
    report = verify_gate(*bundle, repo=repo)
    assert report["status"] == "eligible-for-human-review"
    assert report["knowledge_sources"] == {"compared": 1, "changed": [], "unavailable": []}
    write_pack(tmp_path / "packs", "house", [cash_rule("## In short\nDeposits raise the cash balance.\n")])
    report = verify_gate(*bundle, repo=repo)
    assert report["status"] == "eligible-for-human-review" and not report["blocking_reasons"]
    assert report["knowledge_sources"] == {"compared": 1, "changed": ["acme.cash.deposits"], "unavailable": []}


def test_drift_is_information_even_when_a_source_cannot_be_read(repository, tmp_path):
    from finassist.knowledge_review import knowledge_drift

    repo, config, packet = _repository_packet(repository)
    assert knowledge_drift(packet, config, None) == {"compared": 0, "changed": [], "unavailable": ["repository"]}
    assert knowledge_drift(packet, config, repo) == {"compared": 1, "changed": [], "unavailable": []}
    gone = replace(config, knowledge={"paths": [str(tmp_path / "missing")], "repository_path": "knowledge"})
    assert knowledge_drift(packet, gone, repo)["error"] == "knowledge_pack_unavailable"
    assert knowledge_drift({key: value for key, value in packet.items() if key != "knowledge"}, config, repo) is None


def test_the_boundaries_cut_each_entry_at_its_recorded_length(repository, tmp_path):
    from finassist.knowledge_review import _entry_texts

    repo, base, head = repository
    config = configured(tmp_path, [cash_rule(), cash_rule("## In short\nA second rule.\n", id="acme.cash.second")])
    block = build_packet(repo, base, head, config)["knowledge"]
    texts = _entry_texts(block)
    begin, end = boundaries(block["boundary"])
    assert block["text"] == begin + "\n" + "\n\n".join(texts) + "\n" + end
    assert [len(text) for text in texts] == [item["chars"] for item in block["entries"]]


def test_packet_knowledge_fits_the_packet_room_end_to_end(repository, tmp_path):
    from finassist.knowledge_review import packet_knowledge
    from finassist.security import canonical

    repo, base, head = repository
    accented = cash_rule("## In short\n" + "é" * 600 + "\n")
    config = configured(tmp_path, [accented])
    packet = build_packet(repo, base, head, config)
    block = packet["knowledge"]
    needed = len(canonical(block["text"]))
    assert block["total_chars"] < needed / 3  # the entry fits the character budget at a fraction of its bytes
    args = (repo, base, packet["files"], packet["changed_paths"], config)
    assert packet_knowledge(*args, needed)["entries"] == block["entries"]
    assert packet_knowledge(*args, 2000) is None  # fits the budget, not the room: nothing is chosen
    assert packet_knowledge(*args, 0) is None and packet_knowledge(*args, -5) is None
