"""The knowledge boundary token: one selection gives one token, so a packet built twice is the same request."""

from types import SimpleNamespace

import pytest

from finassist.errors import AssistantError
from finassist import knowledge_review
from finassist.knowledge_review import knowledge_instructions
from finassist.providers import request_identity, request_shape
from finassist.review import review_schema
from finassist.scope import build_packet, verify_packet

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


def selection(*pairs):
    return SimpleNamespace(entries=tuple(SimpleNamespace(id=entry_id) for entry_id, _text in pairs),
                           rendered=dict(pairs))


def test_the_token_binds_each_entry_id_and_the_order():
    token = knowledge_review.boundary_token(selection(("acme.a", "first"), ("acme.b", "second")))
    assert len(token) == 32 and token == token.lower() and int(token, 16) >= 0
    assert knowledge_review.boundary_token(selection(("acme.a", "first"), ("acme.b", "second"))) == token
    for changed in (selection(("acme.b", "second"), ("acme.a", "first")),  # the same entries in another order
                    selection(("acme.x", "first"), ("acme.b", "second")),  # the same texts under other ids
                    selection(("acme.a", "firs"), ("acme.b", "tsecond")),  # the same characters split elsewhere
                    selection(("acme.a", "first\0acme.b"), ("", "second"))):
        assert knowledge_review.boundary_token(changed) != token


def test_a_token_found_in_the_entry_text_refuses_the_build(repository, tmp_path, monkeypatch):
    """Not reachable with a digest of the entries, but if the token ever occurred in them nothing is built."""
    repo, base, head = repository
    monkeypatch.setattr("finassist.knowledge_review.boundary_token", lambda selection: "0" * 32)
    config = configured(tmp_path, [cash_rule("## In short\nDeposits increase the cash balance. " + "0" * 32 + "\n")])
    with pytest.raises(AssistantError) as caught:
        build_packet(repo, base, head, config)
    assert caught.value.code == "packet_knowledge_invalid"


def test_a_hand_made_block_whose_text_holds_its_token_is_refused(repository, tmp_path):
    from test_knowledge_review import _forge

    repo, base, head = repository
    config = configured(tmp_path, [cash_rule()])
    packet = build_packet(repo, base, head, config)
    entry, token = packet["knowledge"]["entries"][0], packet["knowledge"]["boundary"]
    text = "Deposits " + token
    forged = _forge(packet, text, [{**entry, "chars": len(text)}])
    with pytest.raises(AssistantError) as caught:
        verify_packet(forged, config)
    assert caught.value.code == "packet_knowledge_invalid"
