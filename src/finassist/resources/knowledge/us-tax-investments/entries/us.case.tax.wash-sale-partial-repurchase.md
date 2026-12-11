---
{
 "id": "us.case.tax.wash-sale-partial-repurchase",
 "title": "Case: loss sale followed by a partial repurchase within 30 days",
 "kind": "case",
 "authority_rank": 6,
 "authority": "Worked example",
 "citation": "26 U.S.C. 1091(a), (d); IRS Publication 550",
 "sources": [
  {
   "title": "26 U.S.C. 1091",
   "url": "https://www.law.cornell.edu/uscode/text/26/1091",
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
  "wash-sales",
  "cost-basis",
  "worked-case"
 ],
 "triggers": {
  "keywords": [
   "wash sale",
   "disallowed loss",
   "replacement",
   "repurchase"
  ],
  "paths": [],
  "identifiers": [
   "wash_sale",
   "disallowed_loss",
   "wash_sale_adjustment",
   "replacement_lot"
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
  "us.irc.1091-wash-sales"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
Synthetic facts: 200 shares of a stock bought on 2026-02-02 at $50 (basis $10,000). All 200 sold on 2026-06-15 at
$40, a $2,000 loss. On 2026-07-01, 16 days later, 120 shares of the same stock bought at $42.

## What a reviewer checks
- The software must find the purchase inside the window (here after the sale; it must also look 30 days before).
- Only the matched shares are affected: 120 of 200.
- The basis and holding period adjustments must land on the replacement lot.

## Cases
Correct outcome:
- Disallowed loss: 120/200 of $2,000 = $1,200. Deductible loss: $800.
- Replacement lot basis: the 120 sold shares' basis ($6,000) adjusted by the price difference ((42 - 40) x 120 =
  $240), giving $6,240 ($52 per share). Equivalently, cost $5,040 plus the disallowed $1,200.
- The replacement lot's holding period includes the period the sold shares were held (from 2026-02-03 to
  2026-06-15).
- With several replacement purchases, match them in order of acquisition, earliest first.
Rests on: section 1091(a) and (d); IRS Publication 550 (wash sales, more or less stock bought than sold).
