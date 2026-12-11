---
{
 "id": "us.irs.qualified-dividends-holding-period",
 "title": "Qualified dividends: the holding-period test",
 "kind": "guidance",
 "authority_rank": 4,
 "authority": "IRS",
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
  "holding-period"
 ],
 "triggers": {
  "keywords": [
   "qualified dividend",
   "ex-dividend",
   "121-day",
   "61 days",
   "dividend holding period",
   "nonqualified dividend"
  ],
  "paths": [],
  "identifiers": [
   "qualified_dividend",
   "is_qualified",
   "ex_dividend_date",
   "ex_date",
   "div_holding_days"
  ]
 },
 "effective": {
  "from": "2025-01-01",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "IRS.gov page as of 2026-12-10 (Publication 550 (2025))",
  "on": "2026-12-10"
 },
 "related": [
  "us.case.tax.qualified-dividend-holding",
  "us.irc.1222-holding-period"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
To be taxed as a qualified dividend, the stock must have been held for more than 60 days during the 121-day period
that begins 60 days before the ex-dividend date. For certain preferred stock (dividends attributable to periods
totalling more than 366 days) the test is more than 90 days in the 181-day period that begins 90 days before the
ex-dividend date. When counting, include the day of disposal but not the day of acquisition, and exclude days on
which the risk of loss was diminished (for example by holding a put or a short position in substantially similar
property). Some distributions are never qualified (Publication 550 lists them).

## What a reviewer checks
- The window is anchored on the ex-dividend date, not the record or pay date, and spans before and after it.
- The count excludes the acquisition day and includes the sale day; hedged days are not counted.
- A position sold a few days after the ex-date can fail the test even if long held before a short gap; compute
  per lot.

## Cases
- See the worked case on the qualified dividend holding period.
