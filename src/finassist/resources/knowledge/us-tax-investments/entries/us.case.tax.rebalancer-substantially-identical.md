---
{
 "id": "us.case.tax.rebalancer-substantially-identical",
 "title": "Case: a rebalancer harvests a loss and buys a similar index fund",
 "kind": "case",
 "authority_rank": 6,
 "authority": "Worked example",
 "citation": "26 U.S.C. 1091; IRS Publication 550",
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
  "tax-loss-harvesting",
  "rebalancing",
  "worked-case"
 ],
 "triggers": {
  "keywords": [
   "tax loss harvest",
   "substantially identical",
   "replacement fund",
   "dividend reinvestment"
  ],
  "paths": [],
  "identifiers": [
   "tlh_pair",
   "harvest_pair",
   "substantially_identical",
   "replacement_security",
   "drip"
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
  "us.irs.wash-sales-substantially-identical",
  "us.irc.1091-wash-sales"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
Synthetic facts: a rebalancer sells "Index Fund A" at a loss and on the same day buys "Index Fund B", from a
different sponsor, that tracks the same index. Fund A also pays a dividend that is automatically reinvested in
Fund A 20 days before the sale, in the same account.

## What a reviewer checks
- Identical-security purchases inside the window always count. The dividend reinvestment 20 days before the sale
  bought identical shares, so the loss on that many shares is a wash sale regardless of Fund B.
- Whether Fund B is substantially identical to Fund A has no IRS rule; Publication 550 says it depends on the
  facts. The software must not decide this silently: the pairing policy should be explicit, documented
  configuration, and the same policy must drive both the trade and the tax lot accounting.
- Turn off or account for automatic dividend reinvestment in harvested securities around the sale.

## Cases
Correct outcome: the shares bought by reinvestment within 30 days before the sale make that portion of the loss a
wash sale (basis and holding period carried into those reinvested shares). For the Fund B purchase, the reviewer
should require that the risk is flagged and governed by the documented pairing policy, not treated as settled
either way.
Rests on: section 1091(a); IRS Publication 550 (wash sales; substantially identical).
