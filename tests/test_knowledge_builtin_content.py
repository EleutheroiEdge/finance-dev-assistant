"""The built-in knowledge packs: they validate, cite allowed sources, are current, and route by theme.

The reference date is a fixed fixture, never the run date, so the suite gives the same answer on
any day. When the packs are reviewed for a new year, move AS_OF and the expectations with them.
"""

import json
import re
from pathlib import Path
from urllib.parse import urlparse

import pytest

from finassist.knowledge_layers import load_knowledge
from finassist.knowledge_router import ChangedText, RouteContext, router_for
from finassist.knowledge_settings import knowledge_settings

AS_OF = "2026-12-12"
RESOURCES = Path(__file__).resolve().parent.parent / "src" / "finassist" / "resources"
PACKS = ("us-securities-regulation", "us-investment-advisers", "us-investment-companies", "us-sro-trading",
         "us-tax-investments", "us-estate-planning")


def _load(**settings):
    return load_knowledge(knowledge_settings({"as_of": AS_OF, **settings}))


@pytest.fixture(scope="module")
def base():
    return _load()


def _content_entries(base):
    return {key: entry for key, entry in base.entries.items() if entry.pack in PACKS}


def _select(base, path, text, **settings):
    knowledge = _load(**settings) if settings else base
    context = RouteContext(changes=(ChangedText(path, text),), paths=(path,), profile="general", request="")
    return [chosen.id for chosen in router_for(knowledge).select(context).entries]


def test_every_built_in_content_entry_validates(base):
    assert set(PACKS) <= {pack.id for pack in base.packs}
    assert [issue for issue in base.issues if issue.get("pack") in PACKS] == []
    assert len(_content_entries(base)) >= 55


def test_every_source_is_https_on_the_allow_list(base):
    domains = json.loads((RESOURCES / "knowledge-format.json").read_text(encoding="utf-8"))["official_domains"]
    for entry in _content_entries(base).values():
        assert entry.meta["sources"], entry.id
        for source in entry.meta["sources"]:
            url = urlparse(source["url"])
            assert url.scheme == "https", (entry.id, source["url"])
            assert any(url.hostname == d or url.hostname.endswith("." + d) for d in domains), (entry.id, url.hostname)
            assert source["retrieved"] <= AS_OF, entry.id


def test_no_entry_is_past_review_by_and_year_figures_expire(base):
    for entry in _content_entries(base).values():
        assert entry.meta["review_by"] >= AS_OF, entry.id
        until = (entry.meta.get("effective") or {}).get("until")
        year = re.search(r"\.(\d{4})$", entry.id)
        if year:
            # A figure for one year must stop applying when that year ends.
            assert until == f"{int(year.group(1)) + 1}-01-01", entry.id
        if until:
            assert entry.meta["review_by"] < until, entry.id


def test_verified_entries_say_what_they_were_checked_against(base):
    entries = _content_entries(base).values()
    for entry in entries:
        if entry.status == "verified":
            assert entry.meta["verified"]["against"] and entry.meta["verified"]["on"] <= AS_OF, entry.id
    assert [entry.id for entry in entries if entry.status != "verified"] == []


THEMES = [
    # tax
    ("src/tax/wash_sales.py", "def apply(lot, replacement_lot):\n    lot.disallowed_loss = wash_sale_adjustment(lot)\n",
     "us.irc.1091-wash-sales"),
    ("src/reporting/form_1099b.py", "row.covered_security = lot.acquired >= cutoff\nrow.gross_proceeds = q * p\n",
     "us.irc.6045-basis-reporting"),
    ("src/tax/terms.py", "def is_long_term(acquired_date, sold):\n    return holding_period(acquired_date, sold)\n",
     "us.irc.1222-holding-period"),
    ("src/retirement/rmd.py", "age = applicable_age(birth)\nrbd = required_beginning_date(age)\n",
     "us.irc.401a9-required-minimum-distributions"),
    ("src/estate/basis.py", "lot.basis = stepped_up_basis(lot, dod_value)\n", "us.irc.1014-basis-step-up"),
    ("src/estate/gifting.py", "limit = annual_exclusion(year) * per_donee\n", "us.irs.gift-estate-amounts.2026"),
    ("src/retirement/contributions.py", "cap = deferral_limit(year) + catch_up_limit(age)\n",
     "us.irs.retirement-contribution-limits.2026"),
    ("src/crypto/form_1099da.py", "row = form_1099da(sale)\nrow.covered_security = custodial and acquired >= cutoff\n",
     "us.irc.6045-basis-reporting"),
    # advisers
    ("src/advice/recommend.py", "if retail_customer:\n    check_reg_bi(best_interest(rec))\n", "us.reg-bi.15l-1"),
    ("src/filings/adv.py", "form_adv.annual_updating_amendment(fiscal_year_end)\n",
     "us.sec.advisers.form-adv-rule-204-1"),
    ("src/billing/fees.py", "if fee_deduction and qualified_custodian:\n    send(instruction)\n",
     "us.sec.advisers.custody-rule-206-4-2"),
    ("src/marketing/factsheet.py", "row = {'gross_return': g, 'net_return': n}\nif hypothetical_performance: tag()\n",
     "us.sec.advisers.marketing-rule-206-4-1"),
    ("src/compliance/personal_trading.py", "if access_person and not preclearance:\n    flag(holdings_report)\n",
     "us.sec.advisers.code-of-ethics-204a-1"),
    # funds
    ("src/funds/limits.py", "ok = is_diversified(fund) and issuer_weight(q) <= cap\n", "us.ica.diversification-5b1"),
    ("src/funds/liquidity.py", "bucket = liquidity_bucket(holding)\nif illiquid_pct > limit: report()\n",
     "us.sec.funds.liquidity-rule-22e-4"),
    # trading and SRO
    ("src/trading/router.py", "venue = max(venues, key=venue_score)\nroute_order(order, venue)\n",
     "us.finra.5310-best-execution"),
    ("src/accounts/options.py", "if options_level < 2 or not options_approval:\n    reject(order)\n",
     "us.finra.2360-options"),
    ("src/muni/pricing.py", "# fair dealing on municipal trades\nprice = muni_trade.prevailing + markup\n",
     "us.msrb.g-17-fair-dealing"),
    ("src/options/symbols.py", "# options clearing corporation and listed options\nseries = option_series(occ_symbol)\n",
     "us.regulator.options-exchanges-occ"),
]


@pytest.mark.parametrize("path,text,expected", THEMES, ids=[theme[2] for theme in THEMES])
def test_each_theme_selects_its_entry(base, path, text, expected):
    assert expected in _select(base, path, text)


YEAR_THEMES = [
    ("src/estate/gifting.py", "limit = annual_exclusion(year) * per_donee\n", "us.irs.gift-estate-amounts"),
    ("src/retirement/contributions.py", "cap = deferral_limit(year) + catch_up_limit(age)\n",
     "us.irs.retirement-contribution-limits"),
]


@pytest.mark.parametrize("path,text,stem", YEAR_THEMES, ids=[theme[2] for theme in YEAR_THEMES])
def test_year_figures_follow_the_as_of_date(base, path, text, stem):
    chosen = _select(base, path, text)
    assert f"{stem}.2026" in chosen and f"{stem}.2027" not in chosen
    later = load_knowledge(knowledge_settings({"as_of": "2027-03-01"}))
    context = RouteContext(changes=(ChangedText(path, text),), paths=(path,), profile="general", request="")
    ids = [chosen.id for chosen in router_for(later).select(context).entries]
    assert f"{stem}.2027" in ids and f"{stem}.2026" not in ids


UNRELATED = "def set_colour(button):\n    button.colour = 'blue'\n"


@pytest.mark.parametrize("path", [
    "src/ui/theme.py", "src/forms/layout.py",
    "src/payments/beneficiary.py",  # a payment beneficiary is not an inherited account
    "src/warmdata/loader.py", "tools/rmdir.py", "src/rmdata/store.py",  # "rmd" inside another word
    "src/bank/required_minimum_balance.py",  # a required minimum that is not a distribution
    "src/garage/carwash_sales.py", "src/ui/slot_selection.py", "src/flight/pilot_relief.py",
    "src/parser/syntax_lot.py", "src/parser/syntaxlot.py", "src/ids/a1099b.py", "src/family/disinherited_ira.py",
])
def test_an_unrelated_change_selects_no_content_entry(base, path):
    # A path glob weighs 3 on its own, so it must not match a word inside an unrelated name.
    chosen = _select(base, path, UNRELATED)
    assert [key for key in chosen if base.entries[key].pack in PACKS] == []


@pytest.mark.parametrize("path,expected", [
    ("src/tax/wash_sale_rules.py", "us.irc.1091-wash-sales"),
    ("src/tax/us-wash-sale.py", "us.irc.1091-wash-sales"),
    ("lib/washsale/core.py", "us.irc.1091-wash-sales"),
    ("src/lots/tax_lot.py", "us.treas-reg.1-1012-1-lot-identification"),
    ("src/lots/taxlot_picker.py", "us.treas-reg.1-1012-1-lot-identification"),
    ("src/trade/lot_selection.py", "us.treas-reg.1-1012-1-lot-identification"),
    ("src/trade/hifo_lot_relief.py", "us.treas-reg.1-1012-1-lot-identification"),
    ("src/retirement/rmd.py", "us.irc.401a9-required-minimum-distributions"),
    ("src/plan/client_rmd_rules.py", "us.irc.401a9-required-minimum-distributions"),
    ("src/rmd/schedule.py", "us.irc.401a9-required-minimum-distributions"),
    ("src/plan/required_minimum_distribution.py", "us.irc.401a9-required-minimum-distributions"),
    ("src/estate/inherited_ira.py", "us.irc.401a9-inherited-accounts-10-year-rule"),
    ("src/estate/inherited_retirement_account.py", "us.irc.401a9-inherited-accounts-10-year-rule"),
    ("src/reporting/form_1099b.py", "us.irc.6045-basis-reporting"),
    ("src/reporting/1099_b_export.py", "us.irc.6045-basis-reporting"),
    ("src/reporting/irs-1099-b.py", "us.irc.6045-basis-reporting"),
])
def test_a_path_glob_selects_its_entry_on_the_path_alone(base, path, expected):
    assert expected in _select(base, path, UNRELATED)


def test_every_path_glob_starts_its_word_at_a_name_boundary(base):
    # "*word*" matches inside any name. A word follows "/", a boundary class such as "[/_-]", or the start.
    loose = [(entry.id, glob) for entry in _content_entries(base).values()
             for glob in entry.meta["triggers"]["paths"] if re.search(r"\*[A-Za-z0-9]", glob)]
    assert loose == []


def test_the_form_name_without_a_hyphen_counts_as_a_keyword(base):
    # "1099da" is one word, so the keyword "1099-da" does not match it; with "gross proceeds" it reaches min_score.
    text = "# 1099da: report gross proceeds per sale\ntotal = add(rows)\n"
    assert "us.irc.6045-basis-reporting" in _select(base, "src/export/sheet.py", text)


def test_one_stray_keyword_in_a_comment_selects_nothing(base):
    text = "# unlike a wash sale, this only trims whitespace\ndef trim(value):\n    return value.strip()\n"
    chosen = _select(base, "src/util/strings.py", text)
    assert [key for key in chosen if base.entries[key].pack in PACKS] == []


def test_theme_selection_is_deterministic_and_within_budget(base):
    path, text, _ = THEMES[0]
    context = RouteContext(changes=(ChangedText(path, text),), paths=(path,), profile="general", request="")
    first = router_for(base).select(context)
    assert first.record() == router_for(base).select(context).record()
    assert first.total_chars <= first.budget_chars
