---
{
 "id": "us.irc.1222-holding-period",
 "title": "Holding period: short-term and long-term (IRC section 1222)",
 "kind": "statute",
 "authority_rank": 1,
 "authority": "US Congress",
 "citation": "26 U.S.C. 1222",
 "sources": [
  {
   "title": "26 U.S.C. 1222",
   "url": "https://www.law.cornell.edu/uscode/text/26/1222",
   "retrieved": "2026-12-10"
  },
  {
   "title": "IRS Publication 550 (2025), Investment Income and Expenses",
   "url": "https://www.irs.gov/publications/p550",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "tax",
  "holding-period",
  "capital-gains"
 ],
 "triggers": {
  "keywords": [
   "holding period",
   "long-term",
   "short-term",
   "long term capital gain",
   "short term capital gain",
   "more than 1 year"
  ],
  "paths": [],
  "identifiers": [
   "holding_period",
   "holding_days",
   "is_long_term",
   "is_short_term",
   "acquired_date"
  ]
 },
 "effective": {
  "from": "1954-08-16",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "US Code text via the LII mirror as of 2026-12-10; IRS Publication 550 (2025)",
  "on": "2026-12-10"
 },
 "related": [
  "us.case.tax.holding-period-boundary",
  "us.irc.1091-wash-sales"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
Gain or loss on a capital asset is long-term if the asset was held "for more than 1 year" and short-term if held
"for not more than 1 year". Per IRS Publication 550, the holding period starts on the day after acquisition and
includes the day of disposal; for securities traded on an established market it runs from the day after the trade
date of purchase to the trade date of sale (settlement dates do not matter). Inherited property is treated as held
long-term regardless of the actual period. A gift takes the donor's holding period when the donee uses the donor's
basis, and starts fresh the day after the gift when fair market value is the basis. Replacement shares in a wash
sale include the sold shares' holding period.

## What a reviewer checks
- Use trade dates, not settlement dates, and compare dates, not a count of 365 days (leap years break that).
- "More than 1 year" means a sale on the one-year anniversary of the purchase is still short-term.
- Tacked holding periods (wash sales, gifts with carryover basis) and inherited lots (always long-term) must
  override the plain date difference.

## Cases
- See the worked case on the one-year boundary.
