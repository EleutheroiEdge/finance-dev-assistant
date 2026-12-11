---
{
 "id": "us.case.tax.specific-lot-vs-fifo",
 "title": "Case: specific lot identification versus the FIFO default",
 "kind": "case",
 "authority_rank": 6,
 "authority": "Worked example",
 "citation": "26 CFR 1.1012-1(c); 26 U.S.C. 6045(g)",
 "sources": [
  {
   "title": "eCFR 26 CFR 1.1012-1",
   "url": "https://www.ecfr.gov/current/title-26/section-1.1012-1",
   "retrieved": "2026-12-10"
  },
  {
   "title": "26 U.S.C. 6045",
   "url": "https://www.law.cornell.edu/uscode/text/26/6045",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "tax",
  "cost-basis",
  "lots",
  "worked-case"
 ],
 "triggers": {
  "keywords": [
   "specific identification",
   "fifo",
   "lot selection",
   "settlement"
  ],
  "paths": [],
  "identifiers": [
   "lot_method",
   "select_lots",
   "specific_id",
   "fifo",
   "tax_lot",
   "settlement_date"
  ]
 },
 "effective": {
  "from": "2010-10-18",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "Checked against the sources listed on 2026-12-10",
  "on": "2026-12-10"
 },
 "related": [
  "us.treas-reg.1-1012-1-lot-identification"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
Synthetic facts: lot 1, 100 shares bought 2024-01-10 at $20; lot 2, 100 shares bought 2026-03-01 at $60. On
2026-09-01 the account sells 100 shares at $50; the trade settles 2026-09-02.

## What a reviewer checks
- The identification (which lot) must be given to the broker no later than settlement and confirmed in writing;
  the system must record the instruction time.
- Without a timely identification, the default is first-in first-out.
- A post-settlement "optimization" that re-picks lots is not an identification.

## Cases
Correct outcome:
- Lot 2 identified at order entry and confirmed: short-term loss of $1,000 (100 x (50 - 60)).
- No timely identification: FIFO sells lot 1, a long-term gain of $3,000 (100 x (50 - 20)).
- Lot 2 chosen on 2026-09-05, after settlement: not adequate identification; FIFO applies (lot 1).
Rests on: Treas. Reg. 1.1012-1(c)(1), (c)(3) and (c)(8); section 6045(g)(2)(B)(i).
