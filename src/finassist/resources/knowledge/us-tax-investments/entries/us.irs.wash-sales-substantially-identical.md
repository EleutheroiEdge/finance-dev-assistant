---
{
 "id": "us.irs.wash-sales-substantially-identical",
 "title": "Wash sales: the 'substantially identical' question and IRA purchases",
 "kind": "guidance",
 "authority_rank": 4,
 "authority": "IRS",
 "citation": "IRS Publication 550; Rev. Rul. 2008-5",
 "sources": [
  {
   "title": "IRS Publication 550 (2025), Investment Income and Expenses",
   "url": "https://www.irs.gov/publications/p550",
   "retrieved": "2026-12-10"
  },
  {
   "title": "Internal Revenue Bulletin 2008-3, Rev. Rul. 2008-5 (wash sale through an IRA)",
   "url": "https://www.irs.gov/irb/2008-03_IRB",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "tax",
  "wash-sales",
  "tax-loss-harvesting"
 ],
 "triggers": {
  "keywords": [
   "substantially identical",
   "wash sale",
   "tax loss harvest",
   "replacement security",
   "similar fund",
   "ira purchase"
  ],
  "paths": [],
  "identifiers": [
   "substantially_identical",
   "replacement_security",
   "tlh_pair",
   "harvest_pair",
   "wash_sale_group"
  ]
 },
 "effective": {
  "from": "2008-01-22",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "IRS.gov page as of 2026-12-10 (Publication 550 (2025) and IRB 2008-3)",
  "on": "2026-12-10"
 },
 "related": [
  "us.irc.1091-wash-sales",
  "us.case.tax.rebalancer-substantially-identical",
  "us.case.tax.wash-sale-ira-repurchase"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
Neither the statute nor the regulations define "substantially identical" in general. IRS Publication 550 says the
answer depends on all the facts and circumstances. Stock or securities of one corporation are ordinarily not
substantially identical to those of another (special situations such as reorganizations aside); bonds or preferred
stock of a corporation are ordinarily not substantially identical to its common stock, but they may be when they
are convertible into it and similar in features such as voting rights and dividend restrictions. Options to buy
the same stock count as acquisitions. There is no IRS rule that two funds tracking the same index are, or are not,
substantially identical.

Rev. Rul. 2008-5 holds that a loss on a sale in a taxable account is disallowed when the taxpayer's IRA or Roth IRA
buys substantially identical stock within the window, and that the IRA purchase does not increase the taxpayer's
basis in the IRA. Publication 550 states the same: the disallowed loss is not added to the basis of IRA shares.

## What a reviewer checks
- Treat identical securities (same CUSIP or same share class) as always in scope. Whether a different fund or
  share class is substantially identical is a policy judgment: it should be explicit configuration (a mapping of
  pairs or groups), documented, and applied the same way in planning and in reporting, never an implicit default.
- Share classes of the same fund, and options or convertibles on the same issuer, deserve particular care.
- Tax-loss harvesting that buys the "pair" in an IRA does not avoid the rule; the loss is lost permanently in that
  case because no basis adjustment is available.

## Cases
- See the worked cases on substantially identical funds and on IRA repurchase.
