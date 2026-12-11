---
{
 "id": "us.case.tax.qualified-dividend-holding",
 "title": "Case: the qualified dividend holding period around an ex-dividend date",
 "kind": "case",
 "authority_rank": 6,
 "authority": "Worked example",
 "citation": "IRS Publication 550 (Qualified dividends)",
 "sources": [
  {
   "title": "IRS Publication 550 (2025), Investment Income and Expenses",
   "url": "https://www.irs.gov/publications/p550",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "tax",
  "dividends",
  "holding-period",
  "worked-case"
 ],
 "triggers": {
  "keywords": [
   "qualified dividend",
   "ex-dividend",
   "121-day",
   "holding period"
  ],
  "paths": [],
  "identifiers": [
   "qualified_dividend",
   "ex_dividend_date",
   "div_holding_days",
   "is_qualified"
  ]
 },
 "effective": {
  "from": "2025-01-01",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "Checked against the sources listed on 2026-12-10",
  "on": "2026-12-10"
 },
 "related": [
  "us.irs.qualified-dividends-holding-period"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
Synthetic facts: a common stock goes ex-dividend on 2026-05-15. The 121-day window runs from 2026-03-16 (60 days
before) to 2026-07-14. Shares are bought on 2026-05-14 and there are no hedges.

## What a reviewer checks
- Count days held within the window, excluding the purchase day and including the sale day.
- The test needs more than 60 days.

## Cases
Correct outcome: sold on 2026-07-10, the shares were held 57 days in the window (May 15 to July 10), so the
dividend is not qualified. Sold on 2026-07-14, they were held 61 days, so it is qualified (absent days with
diminished risk of loss).
Rests on: IRS Publication 550 (qualified dividends, holding period).
