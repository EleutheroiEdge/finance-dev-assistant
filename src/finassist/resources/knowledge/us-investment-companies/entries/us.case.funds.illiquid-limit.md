---
{
 "id": "us.case.funds.illiquid-limit",
 "title": "Case: the 15% illiquid investment limit",
 "kind": "case",
 "authority_rank": 6,
 "authority": "Worked example",
 "citation": "17 CFR 270.22e-4(b)(1)(iv)",
 "sources": [
  {
   "title": "eCFR 17 CFR 270.22e-4",
   "url": "https://www.ecfr.gov/current/title-17/section-270.22e-4",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "funds",
  "liquidity",
  "worked-case"
 ],
 "triggers": {
  "keywords": [
   "illiquid",
   "15%",
   "liquidity classification",
   "pre-trade"
  ],
  "paths": [],
  "identifiers": [
   "illiquid_pct",
   "liquidity_bucket",
   "pre_trade_check",
   "net_assets"
  ]
 },
 "effective": {
  "from": "2016-11-18",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "Checked against the sources listed on 2026-12-10",
  "on": "2026-12-10"
 },
 "related": [
  "us.sec.funds.liquidity-rule-22e-4"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
Synthetic facts: an open-end fund with $500 million of net assets holds $70 million (14%) of illiquid investments.
The portfolio manager wants to buy $10 million of an investment classified illiquid, paying cash.

## What a reviewer checks
- The pre-trade check must compute the post-trade illiquid share of net assets (buying with cash leaves net assets
  unchanged).
- A breach caused by market moves or redemptions is a reporting event, not a reason to fail closed on sells.

## Cases
Correct outcome: after the purchase illiquid holdings would be $80 million, 16% of net assets, so the acquisition
is not allowed. If instead a market fall pushed illiquid holdings to 15.5% with no purchase, the fund may not buy
more illiquid investments, the program administrator reports to the board within one business day with a plan, and
the board reassesses at 30-day intervals while the excess lasts.
Rests on: Rule 22e-4(b)(1)(iv).
