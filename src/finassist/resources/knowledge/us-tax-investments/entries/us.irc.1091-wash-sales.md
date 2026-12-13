---
{
 "id": "us.irc.1091-wash-sales",
 "title": "Wash sales (IRC section 1091)",
 "kind": "statute",
 "authority_rank": 1,
 "authority": "US Congress",
 "citation": "26 U.S.C. 1091",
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
  "tax-loss-harvesting"
 ],
 "triggers": {
  "keywords": [
   "wash sale",
   "disallowed loss",
   "substantially identical",
   "replacement shares",
   "tax loss harvest"
  ],
  "paths": [
   "*[/_-]wash_sale*",
   "*[/_-]wash-sale*",
   "*[/_-]washsale*"
  ],
  "identifiers": [
   "wash_sale",
   "is_wash_sale",
   "wash_sale_adjustment",
   "disallowed_loss",
   "washSale",
   "wash_window_days",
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
  "against": "US Code text via the LII mirror as of 2026-12-10; IRS Publication 550 (2025)",
  "on": "2026-12-10"
 },
 "related": [
  "us.irs.wash-sales-substantially-identical",
  "us.irc.6045-basis-reporting",
  "us.case.tax.wash-sale-partial-repurchase",
  "us.case.tax.wash-sale-ira-repurchase",
  "us.case.tax.rebalancer-substantially-identical"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
A loss on a sale or other disposition of stock or securities is not deductible if, within the period beginning 30
days before the sale and ending 30 days after it (61 days including the sale date), the taxpayer acquires
substantially identical stock or securities by purchase or fully taxable exchange, or enters into a contract or
option to acquire them. Dealers acting in the ordinary course are excepted. The disallowed loss is not lost: the
replacement shares take the basis of the sold shares adjusted by the difference between the two prices, which in
effect adds the disallowed loss to the replacement basis (section 1091(d)), and per IRS Publication 550 the
replacement's holding period includes that of the shares sold. If fewer shares are acquired than sold, only the
matched shares are affected; IRS Publication 550 matches replacement shares in order of acquisition, earliest
first. Similar rules apply to closing short sales (1091(e)), and options and contracts count even if cash-settled
(1091(f)). Publication 550 also applies the rule when a spouse or a controlled corporation buys the replacement,
and when the replacement is bought in the taxpayer's IRA or Roth IRA.

## What a reviewer checks
- The window is both sides of the sale: 30 days before and 30 days after. Code that only looks forward misses
  purchases made just before a loss sale.
- Window arithmetic uses calendar days on trade dates, inclusive of both ends.
- A disallowed loss must be carried into the replacement lot's basis and its holding period tacked on; dropping
  the adjustment overstates the next gain.
- Partial replacements disallow only the matched shares, matched in acquisition order.
- Purchases in all of the taxpayer's accounts (including IRAs, a spouse's accounts and dividend reinvestments)
  can trigger the rule; a check limited to one taxable account is incomplete. Brokers report wash sales only for
  identical securities in the same account (see the 6045 entry).

## Cases
- See the worked cases on partial repurchase, IRA repurchase and substantially identical funds.
