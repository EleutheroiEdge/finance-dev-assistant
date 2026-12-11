---
{
 "id": "us.case.trading.best-execution-review",
 "title": "Case: the quarterly regular and rigorous routing review",
 "kind": "case",
 "authority_rank": 6,
 "authority": "Worked example",
 "citation": "FINRA Rule 5310, Supplementary Material .09",
 "sources": [
  {
   "title": "FINRA Rule 5310 (Best Execution and Interpositioning)",
   "url": "https://www.finra.org/rules-guidance/rulebooks/finra-rules/5310",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "best-execution",
  "order-routing",
  "worked-case"
 ],
 "triggers": {
  "keywords": [
   "best execution",
   "routing review",
   "execution quality",
   "price improvement",
   "order flow"
  ],
  "paths": [],
  "identifiers": [
   "route_order",
   "routing_table",
   "execution_quality",
   "price_improvement",
   "venue_score"
  ]
 },
 "effective": {
  "from": "2014-05-09",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "Checked against the sources listed on 2026-12-10",
  "on": "2026-12-10"
 },
 "related": [
  "us.finra.5310-best-execution"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
Synthetic facts: a broker routes retail market orders automatically to venue V, which pays for order flow. The
quarterly data show V's price improvement on large-cap market orders well below that of two other venues, with
similar speed and fill rates.

## What a reviewer checks
- The review must exist at least quarterly, by security and by order type, comparing venues on the factors the
  rule lists (price improvement and disimprovement, limit-order fill likelihood, speed, size, costs, customer
  needs, and order-flow payments).
- The routing configuration must change, or a documented rationale must explain why not.

## Cases
Correct outcome: the material difference must lead to a routing change or a written justification; continuing to
route to V because of the payment alone conflicts with the rule. The code should store the review inputs and the
decision with its date.
Rests on: FINRA Rule 5310(a)(1) and Supplementary Material .09.
