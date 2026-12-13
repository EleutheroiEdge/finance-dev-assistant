"""The seeded random router: a same-size control for measuring what routed knowledge adds."""

from dataclasses import replace
import json

import pytest

from finassist.config import Config
from finassist.errors import AssistantError
from finassist.knowledge_router import router_for
from finassist.knowledge_settings import MAX_RANDOM_SEED, check_repository_settings, knowledge_settings
from finassist.scope import build_packet, verify_packet

from knowledge_cases import load, meta, write_pack
from test_knowledge_review import no_shipped_packs  # noqa: F401 - fixture registration
from test_knowledge_router import THEMES, change, chosen, trig

WASH_SALE = change("src/tax/lots.py", "def wash_sale_window(lot):\n    # a wash sale disallows the loss\n")
# Twelve more entries of the same size as the themes, none of which the change triggers.
OTHERS = [meta(f"us.other.{number:02d}") for number in range(12)]


def random_router(tmp_path, seed, entries=None, **settings):
    base = load(tmp_path / f"seed-{seed}", built_in={"core": THEMES + OTHERS if entries is None else entries},
                settings={"router": "random", "random_seed": seed, **settings})
    return router_for(base)


@pytest.mark.parametrize("section", [
    {"router": "random"},  # a draw nobody could repeat
    {"random_seed": 7},  # a seed that would do nothing
    {"router": "keywords", "random_seed": 7},
    {"router": "random", "random_seed": -1},
    {"router": "random", "random_seed": MAX_RANDOM_SEED + 1},
    {"router": "random", "random_seed": True},
    {"router": "random", "random_seed": "7"},
    {"router": "random", "random_seed": 7.0},
])
def test_the_seed_and_the_random_router_come_together(section):
    with pytest.raises(AssistantError) as caught:
        knowledge_settings(section)
    assert caught.value.code == "invalid_knowledge_settings"
    assert caught.value.public_details["option"] == "knowledge.random_seed"


def test_the_random_router_is_accepted_with_a_seed_and_off_by_default():
    assert knowledge_settings({}).router == "keywords" and knowledge_settings({}).random_seed is None
    assert knowledge_settings({"random_seed": None}).random_seed is None
    settings = knowledge_settings({"router": "random", "random_seed": MAX_RANDOM_SEED})
    assert (settings.router, settings.random_seed) == ("random", MAX_RANDOM_SEED)
    replace(Config(), knowledge={"router": "random", "random_seed": 0}).validate()


@pytest.mark.parametrize("section", [{"router": "random", "random_seed": 7}, {"random_seed": 7}])
def test_a_repository_configuration_cannot_choose_the_random_router(section):
    with pytest.raises(AssistantError, match="knowledge_option_not_allowed_in_repository"):
        check_repository_settings(section)


def test_the_same_seed_and_change_give_the_same_draw_and_others_give_other_draws(tmp_path):
    first = random_router(tmp_path / "a", 7).select(WASH_SALE)
    assert first.record() == random_router(tmp_path / "b", 7).select(WASH_SALE).record()
    assert first.router == "random" and len(first.entries) == 1
    by_seed = {tuple(chosen(random_router(tmp_path / "c", seed).select(WASH_SALE))) for seed in range(8)}
    assert len(by_seed) > 1
    router = random_router(tmp_path / "d", 7)
    by_change = {tuple(chosen(router.select(change("src/tax/lots.py", f"wash_sale_window  # wash sale, lot {lot}\n"))))
                 for lot in range(8)}
    assert len(by_change) > 1


def test_the_draw_is_within_half_an_entry_of_the_keyword_selection_and_shares_none_of_it(tmp_path):
    both = change("src/tax/lots.py", "wash_sale_window route_order best execution wash sale")
    routed = router_for(load(tmp_path / "keywords", built_in={"core": THEMES + OTHERS})).select(both)
    assert chosen(routed) == ["us.irc.1091", "us.finra.5310"]
    for seed in range(6):
        drawn = random_router(tmp_path, seed).select(both)
        longest = max(len(text) for text in drawn.rendered.values())
        assert drawn.entries and abs(drawn.total_chars - routed.total_chars) <= longest / 2
        assert drawn.budget_chars == routed.budget_chars and not drawn.skipped
        assert len(set(chosen(drawn))) == len(drawn.entries)
        assert not set(chosen(drawn)) & {"us.irc.1091", "us.finra.5310"}  # no entry of the keyword selection


def test_a_change_that_triggers_nothing_draws_nothing(tmp_path):
    selection = random_router(tmp_path, 7).select(change("docs/readme.md", "nothing here"))
    assert selection.entries == () and selection.skipped == ()


def test_the_trace_names_the_router_the_seed_and_the_place_in_the_draw(tmp_path):
    selection = random_router(tmp_path, 41).select(WASH_SALE)
    item = selection.entries[0]
    total = len(THEMES) + len(OTHERS) - 1  # every eligible entry but the one the change triggers
    assert selection.record()["router"] == "random" and item.score == 0 and not item.always
    assert len(item.reasons) == 1
    assert item.reasons[0].startswith("random draw ")
    size = router_for(load(tmp_path / "keywords", built_in={"core": THEMES + OTHERS})).select(WASH_SALE).total_chars
    assert item.reasons[0].endswith(f" of {total} untriggered, seed 41, to fill {size} characters")
    assert item.id != "us.irc.1091"


def test_always_on_entries_stay_and_are_never_drawn_again(tmp_path):
    entries = THEMES + OTHERS + [meta("acme.first")]
    for seed in range(6):
        selection = random_router(tmp_path, seed, entries, always=["acme.first"]).select(WASH_SALE)
        assert chosen(selection)[0] == "acme.first" and selection.entries[0].always
        assert chosen(selection).count("acme.first") == 1 and len(selection.entries) == 2
        assert selection.entries[0].reasons == ("always on: knowledge.always",)


def test_only_eligible_entries_are_drawn(tmp_path):
    entries = [
        meta("a.draft", status="draft", verified=None),
        meta("b.old", status="superseded"),
        meta("c.expired", effective={"from": "2000-01-01", "until": "2026-01-01"}),
        meta("d.disabled"),
        meta("e.current", triggers=trig([], ["src/*"])),
        meta("f.current"),
    ]
    seen = set()
    for seed in range(12):
        seen.update(chosen(random_router(tmp_path, seed, entries, disabled=["d.disabled"]).select(change("src/a.py"))))
    assert seen == {"f.current"}  # e.current is what the change triggers


def test_a_packet_planned_with_the_random_router_passes_every_packet_check(repository, tmp_path):
    repo, base, head = repository
    triggers = {"keywords": ["deposits"], "paths": ["src/cash.py"], "identifiers": ["balance"]}
    folder = write_pack(tmp_path / "packs", "house", [meta("acme.cash.deposits", triggers=triggers),
                                                      *(meta(f"acme.other.{number}") for number in range(6))])
    config = replace(Config(), knowledge={"paths": [str(folder)], "router": "random", "random_seed": 3})
    packet = build_packet(repo, base, head, config)
    block = packet["knowledge"]
    assert block["router"] == "random" and len(block["entries"]) == 1
    assert block["entries"][0]["id"].startswith("acme.other.")
    assert "seed 3" in block["entries"][0]["reasons"][0]
    verify_packet(packet, config)
    from finassist.knowledge_review import knowledge_drift

    assert knowledge_drift(packet, config, repo) == {"compared": 1, "changed": [], "unavailable": []}


def test_the_model_cannot_tell_the_random_router_from_the_keyword_one(repository, tmp_path):
    """The request carries the text of the block and the same instructions; the trace stays in the packet."""
    from finassist.knowledge_review import knowledge_instructions, model_packet

    repo, base, head = repository
    triggers = {"keywords": ["deposits"], "paths": ["src/cash.py"], "identifiers": ["balance"]}
    folder = write_pack(tmp_path / "packs", "house", [meta("acme.cash.deposits", triggers=triggers),
                                                      *(meta(f"acme.other.{number}") for number in range(6))])
    seen = {}
    for router, settings in (("keywords", {}), ("random", {"router": "random", "random_seed": 3})):
        config = replace(Config(), knowledge={"paths": [str(folder)], **settings})
        packet = build_packet(repo, base, head, config)
        assert packet["knowledge"]["router"] == router
        view = model_packet(packet)
        assert set(view["knowledge"]) == {"boundary", "notice", "text"}
        body = json.dumps(view)
        for word in ("router", "reasons", "random", "seed", "skipped", "score", "keywords"):
            assert word not in body
        seen[router] = (view, knowledge_instructions(config.instructions(), packet))
    (routed, routed_system), (drawn, drawn_system) = seen["keywords"], seen["random"]
    assert routed_system == drawn_system and routed["knowledge"]["notice"] == drawn["knowledge"]["notice"]
    assert set(routed) == set(drawn)
    differing = {key for key in routed if routed[key] != drawn[key]}
    assert differing == {"knowledge", "packet_hash"}
    assert "acme.cash.deposits" in routed["knowledge"]["text"] and "acme.other." in drawn["knowledge"]["text"]


def test_a_draw_at_the_budget_takes_only_what_fits_and_leaves_nothing_skipped(tmp_path):
    """The keyword selection fills the budget, so an entry that goes over the size cannot fit: the draw
    passes it over for one that fits, and the packing afterwards leaves nothing out."""
    both = change("src/tax/lots.py", "wash_sale_window route_order best execution wash sale")
    longer = [(meta(f"us.long.{number:02d}"), "## In short\nA synthetic summary, with one more sentence in it.\n")
              for number in range(12)]
    entries = THEMES + OTHERS[:3] + longer
    base = load(tmp_path / "sizes", built_in={"core": entries})
    plain = router_for(base).select(both)
    assert chosen(plain) == ["us.irc.1091", "us.finra.5310"]
    budget = plain.total_chars  # exactly what the two routed entries take
    lengths = {entry.id: len(text) for entry, text in ((entry, router_for(base).rendered[entry.id])
                                                       for entry in base.active())}
    assert min(lengths[item[0]["id"]] for item in longer) > max(lengths[item.id] for item in plain.entries)
    routed = router_for(load(tmp_path / "keywords", built_in={"core": entries}, settings={"budget_chars": budget}))
    assert routed.select(both).total_chars == budget
    sizes = set()
    for seed in range(24):
        drawn = random_router(tmp_path / "budget", seed, entries, budget_chars=budget).select(both)
        assert drawn.skipped == () and 0 < drawn.total_chars <= budget
        assert budget - drawn.total_chars < min(lengths.values())  # as near as the budget allows: no room for one more
        sizes.add(len(drawn.entries))
    assert sizes == {1, 2}  # a long entry alone, or two short ones with a long one passed over between them


def test_the_draw_ends_at_the_first_entry_that_would_not_land_nearer(tmp_path):
    """An entry more than twice what is left ends the draw: going on to shorter ones would favour them."""
    longer = [(meta(f"us.long.{number:02d}"), "## In short\n" + "A synthetic sentence. " * 40 + "\n")
              for number in range(30)]
    entries = THEMES + OTHERS[:1] + longer
    size = router_for(load(tmp_path / "keywords", built_in={"core": entries})).select(WASH_SALE).total_chars
    empty = 0
    for seed in range(12):
        router = random_router(tmp_path / "ends", seed, entries)
        assert min(len(router.rendered[f"us.long.{number:02d}"]) for number in range(30)) >= 2 * size
        drawn = router.select(WASH_SALE)
        assert drawn.skipped == () and len(drawn.entries) <= 1
        assert not any(item.id.startswith("us.long.") for item in drawn.entries)
        empty += not drawn.entries
    assert empty  # a long entry first in the draw ends it; the draw does not go on to find a short one


def test_a_configured_random_router_is_warned_about_wherever_settings_are_checked(tmp_path, capsys):
    from finassist.cli import main
    from finassist.config import save_config
    from finassist.health import config_warnings

    assert not config_warnings(Config())
    assert not config_warnings(replace(Config(), knowledge={"router": "keywords", "budget_chars": 4000}))
    control = replace(Config(), knowledge={"router": "random", "random_seed": 7})
    (warning,) = config_warnings(control)
    assert warning["code"] == "knowledge_router_random" and "knowledge.random_seed" in warning["hint"]
    path = tmp_path / "finassist.json"
    save_config(path, control)
    assert main(["--config", str(path), "doctor"]) == 0
    assert [row["code"] for row in json.loads(capsys.readouterr().out)["config_warnings"]] == ["knowledge_router_random"]
