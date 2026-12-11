---
{
 "id": "us.sec.funds.names-rule-35d-1",
 "title": "Investment company names rule (Rule 35d-1)",
 "kind": "regulation",
 "authority_rank": 2,
 "authority": "SEC",
 "citation": "17 CFR 270.35d-1",
 "sources": [
  {
   "title": "eCFR 17 CFR 270.35d-1",
   "url": "https://www.ecfr.gov/current/title-17/section-270.35d-1",
   "retrieved": "2026-12-10"
  },
  {
   "title": "Investment Company Names; Extension of Compliance Date, Release IC-35500, 90 FR 13076 (Mar. 20, 2025)",
   "url": "https://www.govinfo.gov/content/pkg/FR-2025-03-20/html/2025-04705.htm",
   "retrieved": "2026-12-10"
  },
  {
   "title": "SEC final rule S7-16-22 (Feb. 2026): Form N-PORT compliance dates for the names-rule amendments",
   "url": "https://www.sec.gov/rules-regulations/2026/02/s7-16-22",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "funds",
  "fund-names",
  "investment-policy"
 ],
 "triggers": {
  "keywords": [
   "names rule",
   "80% policy",
   "80 percent",
   "fund name",
   "investment policy",
   "35d-1"
  ],
  "paths": [],
  "identifiers": [
   "names_rule",
   "eighty_percent_basket",
   "name_policy",
   "policy_basket_pct"
  ]
 },
 "effective": {
  "from": "2023-12-11",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "eCFR as of 2026-12-10 (not an official legal edition); Federal Register for compliance dates",
  "on": "2026-12-10"
 },
 "related": [
  "us.statute.investment-company-act-1940"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
A fund whose name suggests a focus on a type of investment, an industry, a country or region, or investments with
particular characteristics (for example growth, value or ESG terms) must adopt a policy to invest, under normal
circumstances, at least 80% of its assets (net assets plus borrowings for investment purposes) consistently with
the name. The policy must be fundamental or changeable only on at least 60 days' notice to shareholders. Names
implying tax-exempt distributions need a fundamental 80% policy; names implying a US government guarantee are
deceptive. Compliance is tested when the fund invests; the fund reviews the 80% basket at least quarterly and,
when it finds a departure, returns to compliance within 90 consecutive days (temporary departures are allowed for
fund launch, reorganizations and policy-change transitions). Derivatives count at notional value (options
delta-adjusted) where they give exposure to the name's focus. Records are kept six years.

These are the 2023 amendments. The SEC extended their compliance dates in March 2025: to June 11, 2026 for fund
groups with net assets of $1 billion or more, and December 11, 2026 for smaller groups, with compliance tied to
each fund's first annual prospectus update (or equivalent filing) on or after those dates. The related Form
N-PORT reporting dates were extended again in February 2026 (November 17, 2027 and May 18, 2028).

## What a reviewer checks
- The 80% test uses net assets plus investment borrowings, and derivatives at notional (delta-adjusted for
  options), not market value.
- The check runs at the time of each investment, and a quarterly review job must record departures and the
  90-day clock.
- Which holdings count toward the basket should be data (a mapping from holdings to the name's focus), versioned
  with the fund's policy.

## Cases
- A "Technology" fund's compliance job counts only stocks and ignores an index future that gives technology
  exposure. Outcome: derivatives that give exposure to the focus may be counted at notional; the job should
  include them under the rule's valuation method.
