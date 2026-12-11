---
{
 "id": "us.case.advisers.fee-deduction-custody",
 "title": "Case: a billing module that deducts fees, then gains a transfer feature",
 "kind": "case",
 "authority_rank": 6,
 "authority": "Worked example",
 "citation": "17 CFR 275.206(4)-2(a), (b)(3), (d)",
 "sources": [
  {
   "title": "eCFR 17 CFR 275.206(4)-2",
   "url": "https://www.ecfr.gov/current/title-17/section-275.206(4)-2",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "advisers",
  "custody",
  "billing",
  "worked-case"
 ],
 "triggers": {
  "keywords": [
   "fee deduction",
   "custody",
   "billing",
   "money movement",
   "third-party transfer"
  ],
  "paths": [],
  "identifiers": [
   "fee_deduction",
   "deduct_fee",
   "billing_run",
   "transfer_funds",
   "has_custody"
  ]
 },
 "effective": {
  "from": "2010-01-11",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "Checked against the sources listed on 2026-12-10",
  "on": "2026-12-10"
 },
 "related": [
  "us.sec.advisers.custody-rule-206-4-2"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
Synthetic facts: an adviser's billing module instructs the custodian each quarter to deduct advisory fees from
client accounts. A later change adds a feature letting the adviser send client cash to any third-party account on
the adviser's instruction.

## What a reviewer checks
- Authority to deduct fees is custody, but custody arising solely from fee deduction is exempt from the annual
  surprise examination; the other safeguards (qualified custodian, client notice, quarterly custodian statements)
  still apply.
- A general authority to move client funds on the adviser's instruction is custody beyond fee deduction; the
  exemption no longer covers it.

## Cases
Correct outcome: the fee module alone keeps the adviser within the (b)(3) exception. The transfer feature widens
custody, so the surprise examination applies unless another exception fits. The reviewer should flag the change as
a compliance decision, not a routine feature. (SEC staff relief for standing letters of authorization exists but is
not summarized here.)
Rests on: Rule 206(4)-2(a)(1)-(4), (b)(3) and (d).
