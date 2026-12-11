"""Router v1: eligibility, scores, order, budget, always-on entries and determinism."""

import random

import pytest

from finassist.errors import AssistantError
from finassist.knowledge_router import (ChangedText, RouteContext, changed_text, context_from_diff,
                                        context_from_packet_files, normalise, router_for)

from knowledge_cases import load, meta


def trig(keywords=(), paths=(), identifiers=()):
    return {"keywords": list(keywords), "paths": list(paths), "identifiers": list(identifiers)}


def change(path, text=""):
    return RouteContext((ChangedText(path, text),), (path,), "general")


def chosen(selection):
    return [item.id for item in selection.entries]


THEMES = [
    meta("us.irc.1091", "statute", triggers=trig(["wash sale"], ["src/tax/lots*.py"], ["wash_sale_window"])),
    meta("us.irc.6045", "statute", triggers=trig(["cost basis", "1099-B"], ["src/tax/reporting/*"], ["form_1099b"])),
    meta("us.irc.401a9", "statute", triggers=trig(["required minimum distribution"], [], ["rmd_amount"])),
    meta("us.sec.206-4-2", triggers=trig(["custody", "qualified custodian"], ["src/custody/*"], [])),
    meta("us.finra.5310", "sro_rule", triggers=trig(["best execution"], ["src/orders/*"], ["route_order"])),
    meta("us.msrb.g-17", "sro_rule", triggers=trig(["municipal", "fair dealing"], ["src/munis/*"], [])),
]


@pytest.mark.parametrize("path,text,expected", [
    ("src/tax/lots.py", "def wash_sale_window(lot):\n    # a wash sale disallows the loss\n", ["us.irc.1091"]),
    ("src/tax/reporting/forms.py", "def form_1099b(lot):  # cost basis on 1099-B\n", ["us.irc.6045"]),
    ("src/retirement/plan.py", "rmd_amount = balance / divisor  # required minimum distribution\n",
     ["us.irc.401a9"]),
    ("src/custody/accounts.py", "QUALIFIED_CUSTODIAN = True  # custody of investor funds\n", ["us.sec.206-4-2"]),
    ("src/orders/router.py", "def route_order(order):  # best execution review\n", ["us.finra.5310"]),
    ("src/munis/pricing.py", "MARKUP = 0.01  # municipal fair dealing markup check\n", ["us.msrb.g-17"]),
    ("src/ui/colors.py", "PRIMARY = '#003366'\n", []),
])
def test_common_themes_route_to_their_entries(tmp_path, path, text, expected):
    router = router_for(load(tmp_path, built_in={"core": THEMES}))
    assert chosen(router.select(change(path, text))) == expected


def test_one_stray_keyword_selects_nothing(tmp_path):
    router = router_for(load(tmp_path, built_in={"core": THEMES}))
    bait = change("src/report/summary.py", "def total(rows):\n    # unlike a wash sale, this only sums\n"
                                           "    return sum(rows)\n")
    assert chosen(router.select(bait)) == []
    lowered = router_for(load(tmp_path / "b", built_in={"core": THEMES}, settings={"min_score": 1}))
    assert chosen(lowered.select(bait)) == ["us.irc.1091"]


def test_scores_count_each_distinct_trigger_once(tmp_path):
    entry = meta("us.irc.1091", "statute", triggers=trig(["wash sale", "Wash-Sale"], ["src/tax/*", "src/*"],
                                                         ["wash_sale"]))
    router = router_for(load(tmp_path, built_in={"core": [entry]}))
    context = RouteContext((ChangedText("src/tax/a.py", "wash_sale wash sale"),
                            ChangedText("src/tax/b.py", "wash sale WashSale")), ("src/tax/a.py", "src/tax/b.py"))
    item = router.select(context).entries[0]
    # Two path globs (3 each), one identifier (2), two keywords that are written differently (1 each).
    assert item.score == 3 + 3 + 2 + 1 + 1
    assert item.reasons[0] == "path 'src/tax/*' matched src/tax/a.py"
    assert "identifier 'wash_sale' in src/tax/a.py" in item.reasons


def test_matching_ignores_case_separators_and_camel_case():
    assert normalise("checkWashSale_window") == " check wash sale window "
    assert normalise(" wash   sale ") in normalise("def WashSale(): pass")
    assert normalise("wash sale") not in normalise("awash salesman")


def test_match_strength_comes_before_authority(tmp_path):
    statute = meta("us.irc.1091", "statute", triggers=trig(["loss", "lot"]), title="S" * 200)
    rule = meta("acme.rule.lots", "regulation", triggers=trig(["lot"], ["src/tax/*"], ["relieve_lots"]))
    base = load(tmp_path, built_in={"core": [statute, rule]})
    context = change("src/tax/lots.py", "def relieve_lots(lot, loss):\n    pass\n")
    full = router_for(base).select(context)
    assert chosen(full) == ["acme.rule.lots", "us.irc.1091"]  # score 6, then score 2
    tight = router_for(base, budget_chars=full.entries[0].chars + 10).select(context)
    assert chosen(tight) == ["acme.rule.lots"]
    assert tight.skipped == ({"id": "us.irc.1091", "reason": "over budget"},)


def test_equal_scores_break_by_authority_then_id(tmp_path):
    entries = [meta("b.case", "case", triggers=trig(["margin call"], ["src/x.py"])),
               meta("a.guidance", "guidance", triggers=trig(["margin call"], ["src/x.py"])),
               meta("c.guidance", "guidance", triggers=trig(["margin call"], ["src/x.py"]))]
    router = router_for(load(tmp_path, built_in={"core": entries}))
    assert chosen(router.select(change("src/x.py", "margin call"))) == ["a.guidance", "c.guidance", "b.case"]


def test_the_budget_is_never_exceeded_and_packing_is_first_fit(tmp_path):
    rng = random.Random(7)
    entries = [(meta(f"acme.rule.n{i:02d}", triggers=trig([], ["src/*"], [f"name_{i}"])),
                "## In short\n" + "x" * rng.randint(10, 900) + "\n") for i in range(40)]
    base = load(tmp_path, built_in={"core": entries})
    text = " ".join(f"name_{i}" for i in range(0, 40, 3))
    for budget in (1, 300, 1000, 2500, 7000, 400_000):
        selection = router_for(base, budget_chars=budget).select(change("src/a.py", text))
        assert selection.total_chars <= selection.budget_chars
        assert {item.id for item in selection.entries}.isdisjoint(row["id"] for row in selection.skipped)


def test_the_same_input_gives_the_same_selection(tmp_path):
    base = load(tmp_path, built_in={"core": THEMES})
    files = [ChangedText("src/tax/lots.py", "wash_sale_window"), ChangedText("src/orders/router.py", "route_order")]
    one = router_for(base).select(RouteContext(tuple(files), ("src/tax/lots.py", "src/orders/router.py")))
    two = router_for(load(tmp_path / "again", built_in={"core": list(reversed(THEMES))})).select(
        RouteContext(tuple(reversed(files)), ("src/orders/router.py", "src/tax/lots.py")))
    assert one.record() == two.record()
    assert [item.id for item in one.entries] == ["us.irc.1091", "us.finra.5310"]


def test_eligibility_drafts_superseded_and_effective_dates(tmp_path):
    base_entries = [
        meta("a.draft", status="draft", verified=None, triggers=trig([], ["src/*"])),
        meta("b.old", status="superseded", triggers=trig([], ["src/*"])),
        meta("c.expired", effective={"from": "2000-01-01", "until": "2026-01-01"}, triggers=trig([], ["src/*"])),
        meta("d.future", effective={"from": "2027-01-01", "until": None}, triggers=trig([], ["src/*"])),
        meta("e.current", triggers=trig([], ["src/*"])),
    ]
    base = load(tmp_path, built_in={"core": base_entries})
    assert chosen(router_for(base).select(change("src/a.py"))) == ["e.current"]
    drafts = router_for(load(tmp_path / "d", built_in={"core": base_entries},
                             settings={"include_drafts": True})).select(change("src/a.py"))
    assert chosen(drafts) == ["a.draft", "e.current"]
    assert "status DRAFT, not verified" in drafts.rendered["a.draft"]
    later = router_for(load(tmp_path / "l", built_in={"core": base_entries},
                            settings={"as_of": "2027-06-01"})).select(change("src/a.py"))
    assert chosen(later) == ["d.future", "e.current"] and later.as_of == "2027-06-01"


def test_always_on_entries_come_first_in_their_listed_order(tmp_path):
    entries = [meta("acme.b", triggers=trig([], ["src/*"])), meta("acme.a"), meta("acme.c")]
    philosophy = meta("acme.house", "philosophy", sources=[])
    base = load(tmp_path, built_in={"core": entries}, organisation={"house": [philosophy]},
                settings={"always": ["acme.c", "acme.a"]})
    selection = router_for(base).select(change("docs/readme.md"))
    assert chosen(selection) == ["acme.c", "acme.a", "acme.house"]
    assert selection.entries[0].reasons == ("always on: knowledge.always",)
    assert selection.entries[2].reasons == ("always on: philosophy",)
    assert chosen(router_for(base).select(change("src/a.py"))) == ["acme.c", "acme.a", "acme.house", "acme.b"]


@pytest.mark.parametrize("settings,entries,code", [
    ({"always": ["acme.missing"]}, [meta("acme.a")], "knowledge_always_unknown"),
    ({"always": ["acme.a"]}, [meta("acme.a", status="draft", verified=None)], "knowledge_always_not_eligible"),
    ({"always": ["acme.a"]}, [meta("acme.a", status="superseded")], "knowledge_always_not_eligible"),
    ({"always": ["acme.a"], "budget_chars": 50}, [meta("acme.a")], "knowledge_always_over_budget"),
    ({"router": "model"}, [meta("acme.a")], "knowledge_router_unavailable"),
])
def test_an_always_on_list_that_cannot_be_honoured_is_a_configuration_error(tmp_path, settings, entries, code):
    with pytest.raises(AssistantError, match=code):
        router_for(load(tmp_path, built_in={"core": entries}, settings=settings))


def test_disabled_entries_are_never_chosen(tmp_path):
    base = load(tmp_path, built_in={"core": THEMES}, settings={"disabled": ["us.irc.1091"]})
    assert chosen(router_for(base).select(change("src/tax/lots.py", "wash_sale_window wash sale"))) == []


def test_an_invalid_pack_stops_the_router(tmp_path):
    with pytest.raises(AssistantError, match="knowledge_pack_invalid"):
        router_for(load(tmp_path, built_in={"core": [meta("acme.a", authority_rank=4)]}))


def test_request_text_routes_too(tmp_path):
    router = router_for(load(tmp_path, built_in={"core": THEMES}, settings={"min_score": 1}))
    selection = router.select(RouteContext(request="Does this respect best execution?"))
    assert chosen(selection) == ["us.finra.5310"]
    assert selection.entries[0].reasons == ("keyword 'best execution' in the request text",)


def test_changed_text_holds_the_changed_lines_and_their_context():
    before = "\n".join(f"line {i}" for i in range(20))
    after = before.replace("line 10", "line ten wash sale")
    text = changed_text(before, after)
    assert "line ten wash sale" in text and "line 7" in text and "line 2\n" not in text
    assert changed_text(None, "new file") == "new file" and changed_text("old file", None) == "old file"


def test_a_unified_diff_gives_paths_and_changed_lines():
    diff = ("diff --git a/src/tax/lots.py b/src/tax/lots.py\n--- a/src/tax/lots.py\n+++ b/src/tax/lots.py\n"
            "@@ -1,2 +1,2 @@\n def f():\n-    return 1\n+    return wash_sale_window()\n"
            "--- /dev/null\n+++ b/src/new.py\n@@ -0,0 +1 @@\n+x = 1\n")
    context = context_from_diff(diff)
    assert context.paths == ("src/tax/lots.py", "src/new.py")
    assert "wash_sale_window" in context.changes[0].text


def test_packet_files_become_a_context():
    files = [{"path": "src/a.py", "before": "a = 1\n", "after": "a = 2\n"}]
    context = context_from_packet_files(files, ["src/a.py", "docs/b.md"], "general")
    assert context.paths == ("src/a.py", "docs/b.md") and "a = 2" in context.changes[0].text


def test_a_packet_with_less_room_than_the_budget_records_always_on_entries_it_cannot_fit(tmp_path):
    base = load(tmp_path, built_in={"core": [meta("acme.a")]}, settings={"always": ["acme.a"]})
    selection = router_for(base, budget_chars=10).select(change("docs/readme.md"))
    assert selection.entries == () and selection.skipped == ({"id": "acme.a", "reason": "over budget"},)
    # A smaller triggered entry that would fit is not added after the broken always-on prefix.
    short = load(tmp_path / "s", built_in={"core": [meta("acme.a"), (meta("b.x", triggers=trig([], ["src/*"])), "x\n")]},
                 settings={"always": ["acme.a"]})
    room = len(router_for(short).select(change("src/a.py")).rendered["b.x"]) + 1
    selection = router_for(short, budget_chars=room).select(change("src/a.py"))
    assert selection.entries == () and [row["id"] for row in selection.skipped] == ["acme.a", "b.x"]


def test_changed_lines_that_look_like_headers_stay_content():
    # difflib writes a deleted "-- wash sale" as "--- wash sale": it is a changed line, not a header.
    assert changed_text("a\n-- wash sale\nb\n", "a\nb\n").splitlines() == ["a", "-- wash sale", "b"]
    assert changed_text("a\n", "a\n++ counter\n").splitlines() == ["a", "++ counter"]
    assert changed_text(None, None) == ""
    assert changed_text("same\n", "same\n") == ""


def test_a_diff_is_parsed_by_its_hunks_not_by_line_prefixes():
    diff = ("diff --git a/x.sql b/x.sql\n--- a/x.sql\n+++ b/x.sql\n@@ -1,3 +1,2 @@\n select 1;\n"
            "--- wash_sale_window\n+++ counter;\n-old\n"
            "diff --git a/old.py b/new.py\nsimilarity index 100%\nrename from old.py\nrename to new.py\n"
            "diff --git a/empty.txt b/empty.txt\nnew file mode 100644\nindex 0000000..e69de29\n"
            "diff --git a/gone.py b/gone.py\ndeleted file mode 100644\n--- a/gone.py\n+++ /dev/null\n"
            "@@ -1 +0,0 @@\n-rmd_amount = 1\n\\ No newline at end of file\n")
    context = context_from_diff(diff)
    assert context.paths == ("x.sql", "new.py", "empty.txt", "gone.py")
    texts = {change.path: change.text for change in context.changes}
    assert texts["x.sql"] == "select 1;\n-- wash_sale_window\n++ counter;\nold"
    assert texts["gone.py"] == "rmd_amount = 1" and texts["new.py"] == ""


def test_a_plain_multi_file_diff_without_git_lines_is_parsed_too():
    diff = ("--- a/one.py\n+++ b/one.py\n@@ -1 +1 @@\n-x = 1\n+x = 2\n"
            "--- a/two.py\n+++ b/two.py\n@@ -1,2 +1,2 @@\n keep\n-wash_sale_window()\n+other()\n")
    context = context_from_diff(diff)
    assert context.paths == ("one.py", "two.py")
    assert context.changes[1].text == "keep\nwash_sale_window()\nother()"
