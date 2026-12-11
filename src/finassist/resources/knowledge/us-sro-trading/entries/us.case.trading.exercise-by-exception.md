---
{
 "id": "us.case.trading.exercise-by-exception",
 "title": "Case: a long call one cent in the money at expiration",
 "kind": "case",
 "authority_rank": 6,
 "authority": "Worked example",
 "citation": "OCC Rule 805 (SEC Release 34-57163)",
 "sources": [
  {
   "title": "SEC Release 34-57163, SR-OCC-2007-18, 73 FR 4297 (Jan. 24, 2008): OCC Rule 805 exercise-by-exception threshold",
   "url": "https://www.govinfo.gov/content/pkg/FR-2008-01-24/html/E8-1155.htm",
   "retrieved": "2026-12-10"
  },
  {
   "title": "FINRA Investor Insights: Trading Options: Understanding Assignment",
   "url": "https://www.finra.org/investors/insights/trading-options-understanding-assignment",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "options",
  "exercise",
  "expiration",
  "worked-case"
 ],
 "triggers": {
  "keywords": [
   "exercise by exception",
   "expiration",
   "auto exercise",
   "in the money",
   "do not exercise"
  ],
  "paths": [],
  "identifiers": [
   "auto_exercise",
   "exercise_threshold",
   "expiration_processing",
   "do_not_exercise"
  ]
 },
 "effective": {
  "from": "2008-01-24",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "Checked against the sources listed on 2026-12-10",
  "on": "2026-12-10"
 },
 "related": [
  "us.options.exercise-assignment"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
Synthetic facts: an account holds one long equity call, strike $100, expiring today. The stock closes at $100.01.
The account has $2,000 cash.

## What a reviewer checks
- Expiration processing must assume exercise of equity options in the money by at least the threshold, unless a
  do-not-exercise instruction is recorded.
- The resulting stock position and cash need must be projected before expiration.
- The threshold must come from configuration with its source.

## Cases
Correct outcome: under exercise by exception the call is exercised automatically (threshold $0.01 since the 2008
change), creating a purchase of 100 shares for $10,000 that the account cannot pay for. The tool should warn and
offer to close the position or record a contrary instruction before the broker's cut-off. Cut-off times are set by
brokers and the clearing rules and are not summarized here.
Rests on: OCC Rule 805 as amended (SEC Release 34-57163); FINRA investor guidance on assignment.
