---
{
 "id": "us.sec.funds.liquidity-rule-22e-4",
 "title": "Liquidity risk management programs (Rule 22e-4)",
 "kind": "regulation",
 "authority_rank": 2,
 "authority": "SEC",
 "citation": "17 CFR 270.22e-4",
 "sources": [
  {
   "title": "eCFR 17 CFR 270.22e-4",
   "url": "https://www.ecfr.gov/current/title-17/section-270.22e-4",
   "retrieved": "2026-12-11"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "funds",
  "liquidity"
 ],
 "triggers": {
  "keywords": [
   "liquidity rule",
   "illiquid investment",
   "highly liquid",
   "liquidity bucket",
   "highly liquid investment minimum",
   "15% illiquid"
  ],
  "paths": [],
  "identifiers": [
   "liquidity_bucket",
   "liquidity_classification",
   "illiquid_pct",
   "hlim",
   "days_to_liquidate"
  ]
 },
 "effective": {
  "from": "2016-11-18",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "eCFR as of 2026-12-11 (not an official legal edition)",
  "on": "2026-12-11"
 },
 "related": [
  "us.case.funds.illiquid-limit",
  "us.statute.investment-company-act-1940"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
Registered open-end funds (other than money market funds) and in-kind ETFs must run a written liquidity risk
management program approved by the board, assessing and reviewing liquidity risk at least annually. The rule's
definition of "fund" excludes in-kind ETFs (ETFs that meet redemptions in kind, apart from a de minimis amount of
cash, and publish holdings daily), so the classification and minimum duties below apply to funds only, not to
in-kind ETFs. Each fund classifies each investment, at least monthly and more often when conditions change, by
how long it is reasonably expected to take to turn it into cash (or sell it) without significantly changing its
market value:
- highly liquid: cash, or convertible to cash in current conditions in 3 business days or less;
- moderately liquid: convertible in more than 3 calendar days but within 7 calendar days;
- less liquid: can be sold within 7 calendar days but settlement is expected to take longer;
- illiquid: cannot be sold within 7 calendar days.
An investment that falls into either of the first two categories only because of the day-count convention is
classified highly liquid. Funds that are not primarily highly liquid set a highly liquid investment minimum and
procedures for shortfalls. The 15% limit applies to funds and in-kind ETFs alike: neither may acquire an illiquid
investment if more than 15% of its net assets would then be illiquid; if illiquid assets exceed 15% anyway, the
program administrator reports to the board within one business day with a plan, and the board reassesses every
30 days while the excess lasts.

## What a reviewer checks
- Bucket thresholds mix business days (3) and calendar days (7); the code must use the right calendar for each.
- The 15% limit is on net assets and is a pre-acquisition check on illiquid investments; breaches from market
  moves trigger reporting rather than a forced sale.
- Classifications need an as-of date and must be refreshed at least monthly.
- An in-kind ETF still needs the program and the 15% check, but code should not require bucket classifications
  or a highly liquid investment minimum for it; a fund-type flag must distinguish in-kind ETFs from other funds.
- The administrator may not be solely the portfolio managers; approval workflows should reflect that.

## Cases
- See the worked case on the 15% illiquid limit.
