---
{
 "id": "us.case.tax.holding-period-boundary",
 "title": "Case: selling on the one-year anniversary",
 "kind": "case",
 "authority_rank": 6,
 "authority": "Worked example",
 "citation": "26 U.S.C. 1222; IRS Publication 550",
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
  "worked-case"
 ],
 "triggers": {
  "keywords": [
   "holding period",
   "long-term",
   "short-term",
   "anniversary"
  ],
  "paths": [],
  "identifiers": [
   "holding_period",
   "is_long_term",
   "holding_days",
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
  "against": "Checked against the sources listed on 2026-12-10",
  "on": "2026-12-10"
 },
 "related": [
  "us.irc.1222-holding-period"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
Synthetic facts: shares bought with a trade date of 2025-03-10.

## What a reviewer checks
- The holding period starts the day after the trade date and includes the sale's trade date.
- "More than 1 year" is a date comparison; do not use `days > 365` or settlement dates.

## Cases
Correct outcome: a sale with trade date 2026-03-10 is short-term (held not more than 1 year); a sale on 2026-03-11
is long-term. Code computing `(sale - purchase).days >= 365` would wrongly call the 2026-03-10 sale long-term.
Rests on: section 1222; IRS Publication 550 (holding period; securities traded on an established market).
