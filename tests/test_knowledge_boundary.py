"""The knowledge boundary token: one selection gives one token, so a packet built twice is the same request."""

import re

import pytest

from finassist.errors import AssistantError
from finassist import knowledge_review
from finassist.knowledge_review import knowledge_instructions
from finassist.providers import request_identity, request_shape
from finassist.review import review_schema
from finassist.scope import build_packet, verify_packet
from finassist.security import canonical

from knowledge_cases import meta
from test_knowledge_review import cash_rule, configured, model_config, no_shipped_packs  # noqa: F401


def request_digest(config, packet):
    system = knowledge_instructions(config.instructions(), packet)
    return request_identity(*request_shape(config, system, packet, review_schema()))[0]


@pytest.mark.parametrize("router", [{}, {"router": "random", "random_seed": 7}], ids=["keywords", "random"])
def test_two_builds_of_one_change_are_the_same_request(repository, tmp_path, monkeypatch, router):
    repo, base, head = repository
    config = model_config(configured(tmp_path, [cash_rule(), meta("acme.other.rule")], **router))
    monkeypatch.setenv(config.key_name, "fictional-provider-value")
    first, second = build_packet(repo, base, head, config), build_packet(repo, base, head, config)
    assert first["knowledge"]["entries"] and first["knowledge"]["router"] == (router.get("router") or "keywords")
    assert first["knowledge"]["boundary"] == second["knowledge"]["boundary"]
    assert first["packet_hash"] == second["packet_hash"]
    assert request_digest(config, first) == request_digest(config, second)


def test_another_selection_gives_another_token(repository, tmp_path):
    repo, base, head = repository
    one = build_packet(repo, base, head, configured(tmp_path / "one", [cash_rule()]))
    other = build_packet(repo, base, head, configured(tmp_path / "other", [cash_rule("## In short\nOther text.\n")]))
    assert one["knowledge"]["boundary"] != other["knowledge"]["boundary"]


def test_the_token_binds_each_entry_id_the_order_and_the_packet():
    rest = {"files": [{"path": "src/cash.py"}]}
    token = knowledge_review.boundary_token([("acme.a", "first"), ("acme.b", "second")], rest)
    assert re.fullmatch("[0-9a-f]{32}", token)
    assert knowledge_review.boundary_token([("acme.a", "first"), ("acme.b", "second")], dict(rest)) == token
    for pairs, other in (([("acme.b", "second"), ("acme.a", "first")], rest),  # the same entries in another order
                         ([("acme.x", "first"), ("acme.b", "second")], rest),  # the same texts under other ids
                         ([("acme.a", "firs"), ("acme.b", "tsecond")], rest),  # the same characters split elsewhere
                         ([("acme.a", "first\0acme.b"), ("", "second")], rest),
                         ([("acme.a", "first"), ("acme.b", "second")], {"files": [{"path": "src/other.py"}]})):
        assert knowledge_review.boundary_token(pairs, other) != token


def test_sealing_keeps_the_size_the_packet_was_counted_at(repository, tmp_path):
    """Room for related context is counted before the token exists; the token has its stand-in's length."""
    repo, base, head = repository
    config = configured(tmp_path, [cash_rule()])
    block = knowledge_review.packet_knowledge(repo, base, build_packet(repo, base, head, config)["files"],
                                              ["src/cash.py"], config, 100_000)
    sealed = build_packet(repo, base, head, config)["knowledge"]
    assert block["boundary"] == "0" * 32 != sealed["boundary"]
    assert len(block["text"]) == len(sealed["text"]) and len(canonical(block)) == len(canonical(sealed))


def test_a_token_found_in_the_entry_text_refuses_the_build(repository, tmp_path, monkeypatch):
    """Not reachable with a digest of the packet, but if the token ever occurred in an entry nothing is built."""
    repo, base, head = repository
    monkeypatch.setattr("finassist.knowledge_review.boundary_token", lambda *_args: "0" * 32)
    config = configured(tmp_path, [cash_rule("## In short\nDeposits increase the cash balance. " + "0" * 32 + "\n")])
    with pytest.raises(AssistantError) as caught:
        build_packet(repo, base, head, config)
    assert caught.value.code == "packet_knowledge_invalid"


def test_a_hand_made_block_whose_text_holds_its_token_is_refused(repository, tmp_path, monkeypatch):
    from test_knowledge_review import _forge

    repo, base, head = repository
    monkeypatch.setattr("finassist.knowledge_review.boundary_token", lambda *_args: "1" * 32)
    config = configured(tmp_path, [cash_rule()])
    packet = build_packet(repo, base, head, config)
    entry, token = packet["knowledge"]["entries"][0], packet["knowledge"]["boundary"]
    text = "Deposits " + token
    forged = _forge(packet, text, [{**entry, "chars": len(text)}], seal=False)
    with pytest.raises(AssistantError) as caught:
        verify_packet(forged, config)
    assert caught.value.code == "packet_knowledge_invalid"
