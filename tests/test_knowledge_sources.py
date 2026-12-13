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
    assert caught.value.public_details == {"count": 1} and not caught.value.local_details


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


@pytest.mark.parametrize("entry,planned,sending", [
    (dict(status="draft", verified=None), {"include_drafts": True}, {}),
    (dict(effective={"from": "2000-01-01", "until": "2999-01-01"}), {}, {"as_of": "2999-06-01"}),
])
def test_an_entry_no_longer_eligible_refuses_the_send(repository, tmp_path, monkeypatch, entry, planned, sending):
    """A draft once drafts are off, and an entry that went out of effect between planning and sending."""
    from finassist.knowledge_review import knowledge_drift

    repo, base, head = repository
    config = model_config(configured(tmp_path, [cash_rule(**entry)], **planned))
    packet = build_packet(repo, base, head, config)
    assert knowledge_drift(packet, config, repo)["changed"] == []
    later = model_config(configured(tmp_path, [cash_rule(**entry)], **sending))
    with pytest.raises(AssistantError) as caught:
        _send(packet, later, tmp_path, monkeypatch)
    assert caught.value.code == "packet_knowledge_changed"
    assert knowledge_drift(packet, later, repo)["changed"] == ["acme.cash.deposits"]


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


def test_the_command_line_review_and_propose_read_repository_packs_from_their_repository(
        repository, tmp_path, monkeypatch, capsys):
    from finassist.cli import main
    from finassist.config import save_config
    from finassist.proposal import propose

    repo, config, packet = _repository_packet(repository)
    monkeypatch.setenv("OPENAI_API_KEY", "fictional")
    reply = envelope(json.dumps(finding(packet)))
    monkeypatch.setattr(httpx, "HTTPTransport",
                        lambda **_: httpx.MockTransport(lambda _: httpx.Response(200, json=reply)))
    config_path, packet_path = tmp_path / "finassist.json", tmp_path / "packet.json"
    save_config(config_path, config)
    packet_path.write_text(json.dumps(packet), encoding="utf-8")
    arguments = ["--config", str(config_path), "--audit-dir", str(tmp_path / "state"), "review", "--repo", str(repo),
                 "--packet", str(packet_path), "--approve-packet", packet["packet_hash"], "--allow-network",
                 "--output", str(tmp_path / "report.json")]
    assert main(arguments) == 0
    assert json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))["knowledge"]["entries"][0]["layer"] == \
        "repository"
    capsys.readouterr()
    # propose hands its repository on too: without one the same packet is refused, with one the call is made.
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json=envelope("{}"))

    def proposal(**kwargs):
        return propose(packet, config, tmp_path / "audit.db", network_approved=True,
                       approved_packet_hash=packet["packet_hash"], transport=httpx.MockTransport(handler), **kwargs)

    with pytest.raises(AssistantError, match="packet_knowledge_source_unavailable"):
        proposal()
    assert not calls
    with pytest.raises(AssistantError) as caught:
        proposal(repo=repo)  # the empty reply is refused as a proposal, after the call
    assert len(calls) == 1 and caught.value.code != "packet_knowledge_source_unavailable"
    # A proposal request, like a review request, carries the knowledge text and nothing of how it was chosen.
    sent = json.loads(json.loads(calls[0].content)["input"])
    assert set(sent["knowledge"]) == {"boundary", "notice", "text"}
    assert sent["knowledge"]["text"] == packet["knowledge"]["text"] and packet["knowledge"]["entries"][0]["reasons"]
    assert not {"router", "reasons", "skipped", "min_score"} & set(json.dumps(sent["knowledge"]).replace('"', " ").split())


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
