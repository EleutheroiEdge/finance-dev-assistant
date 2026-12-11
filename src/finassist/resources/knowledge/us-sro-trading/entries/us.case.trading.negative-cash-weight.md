---
{
 "id": "us.case.trading.negative-cash-weight",
 "title": "Case: a model portfolio with a negative cash weight",
 "kind": "case",
 "authority_rank": 6,
 "authority": "Worked example",
 "citation": "12 CFR 220.8; Release IA-5248",
 "sources": [
  {
   "title": "eCFR 12 CFR 220.8 (Regulation T, cash account)",
   "url": "https://www.ecfr.gov/current/title-12/section-220.8",
   "retrieved": "2026-12-10"
  },
  {
   "title": "Commission Interpretation Regarding Standard of Conduct for Investment Advisers, Release IA-5248, 84 FR 33669 (July 12, 2019)",
   "url": "https://www.govinfo.gov/content/pkg/FR-2019-07-12/html/2019-12208.htm",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "cash",
  "rebalancing",
  "model-portfolio",
  "worked-case"
 ],
 "triggers": {
  "keywords": [
   "negative cash",
   "cash weight",
   "model portfolio",
   "target weight"
  ],
  "paths": [],
  "identifiers": [
   "cash_weight",
   "target_weights",
   "model_weights",
   "cash_target"
  ]
 },
 "effective": {
  "from": "2019-07-12",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "Checked against the sources listed on 2026-12-10",
  "on": "2026-12-10"
 },
 "related": [
  "us.frb.regulation-t-cash-account",
  "us.sec.advisers.fiduciary-duty-interpretation"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
Synthetic facts: a model has equity targets summing to 102% and cash at -2%. Separately, rounding of share
quantities leaves a residual of -0.01% cash in some accounts. The model is applied to cash accounts.

## What a reviewer checks
- A negative cash target is borrowing. In a cash account a purchase must be paid in full within the payment
  period, so the trade list must fit within available cash.
- Weights must be validated: non-cash targets above 100% are rejected or scaled for cash accounts, and rounding
  must round buys down (or sells up) so that cash never goes negative.
- For an adviser, applying leverage outside the client's agreed mandate is also a fiduciary issue.

## Cases
Correct outcome: the model is invalid for cash accounts; the rebalancer must refuse it (or scale it to 100%) with a
clear error, and the rounding residual must be resolved without a negative cash balance. Margin accounts are a
different case whose rules are not summarized here.
Rests on: 12 CFR 220.8(a) and (b); SEC Release IA-5248 (scope of the relationship and duty of care).
