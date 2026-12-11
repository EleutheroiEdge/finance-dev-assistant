---
{
 "id": "us.options.exercise-assignment",
 "title": "Listed options: style, exercise, assignment and exercise by exception",
 "kind": "guidance",
 "authority_rank": 4,
 "authority": "FINRA / SEC",
 "citation": "FINRA investor guidance; OCC Rule 805 (SEC Release 34-57163)",
 "sources": [
  {
   "title": "FINRA Investor Insights: Trading Options: Understanding Assignment",
   "url": "https://www.finra.org/investors/insights/trading-options-understanding-assignment",
   "retrieved": "2026-12-10"
  },
  {
   "title": "SEC Release 34-57163, SR-OCC-2007-18, 73 FR 4297 (Jan. 24, 2008): OCC Rule 805 exercise-by-exception threshold",
   "url": "https://www.govinfo.gov/content/pkg/FR-2008-01-24/html/E8-1155.htm",
   "retrieved": "2026-12-10"
  },
  {
   "title": "FINRA Rule 2360 (Options)",
   "url": "https://www.finra.org/rules-guidance/rulebooks/finra-rules/2360",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "options",
  "exercise",
  "assignment"
 ],
 "triggers": {
  "keywords": [
   "early exercise",
   "assignment",
   "american-style",
   "european-style",
   "exercise by exception",
   "expiration",
   "in the money"
  ],
  "paths": [],
  "identifiers": [
   "exercise_style",
   "is_american",
   "assignment_risk",
   "auto_exercise",
   "exercise_threshold",
   "early_assignment"
  ]
 },
 "effective": {
  "from": "2008-01-24",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "FINRA investor page and Federal Register notice as of 2026-12-10",
  "on": "2026-12-10"
 },
 "related": [
  "us.case.trading.early-exercise-ex-dividend",
  "us.case.trading.exercise-by-exception",
  "us.finra.2360-options"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
- Style: American-style options can be exercised at any time before expiration; European-style options only at
  or near expiration. Stock and ETF options are generally American-style; many index options are European-style.
- Assignment: a writer of an American-style option can be assigned on any trading day while the position is open.
  The clearing corporation assigns exercise notices at random among clearing firms with short positions in the
  series, and each firm allocates them to its customers by its disclosed method (random or first-in first-out
  under FINRA Rule 2360).
- Exercise by exception: at expiration, the OCC's Rule 805 treats expiring equity options in the money by at least
  a threshold amount as exercised unless contrary instructions are given. The SEC approved lowering that threshold
  from $0.05 to $0.01 for equity options in all account types in 2008 (Release 34-57163). Clearing members can
  instruct the OCC not to exercise an option above the threshold, or to exercise one below it.

## What a reviewer checks
- Option position models must store exercise style; risk code must treat American-style short options as
  assignable before expiration, not only at expiry.
- Expiration processing must assume in-the-money equity options at or above the threshold will be exercised unless
  an instruction is recorded, and must project the resulting stock positions and cash needs.
- Thresholds and cut-off times belong in configuration with a cited source, since the clearing rules can change.

## Cases
- See the worked cases on early exercise before an ex-dividend date and on exercise by exception.
