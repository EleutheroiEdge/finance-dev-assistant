---
{
 "id": "us.case.tax.wash-sale-ira-repurchase",
 "title": "Case: loss sale in a taxable account and repurchase in an IRA",
 "kind": "case",
 "authority_rank": 6,
 "authority": "Worked example",
 "citation": "Rev. Rul. 2008-5; 26 U.S.C. 1091; IRS Publication 550",
 "sources": [
  {
   "title": "Internal Revenue Bulletin 2008-3, Rev. Rul. 2008-5 (wash sale through an IRA)",
   "url": "https://www.irs.gov/irb/2008-03_IRB",
   "retrieved": "2026-12-10"
  },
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
  "retirement",
  "worked-case"
 ],
 "triggers": {
  "keywords": [
   "wash sale",
   "ira",
   "roth ira",
   "cross-account",
   "household"
  ],
  "paths": [],
  "identifiers": [
   "wash_sale",
   "ira_account",
   "cross_account_wash",
   "household_accounts",
   "related_accounts"
  ]
 },
 "effective": {
  "from": "2008-01-22",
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
Synthetic facts: an investor sells 100 shares at a $1,500 loss in a taxable brokerage account. Ten days later a
rebalancing run buys 100 shares of the same stock in the same investor's traditional IRA.

## What a reviewer checks
- Wash-sale detection must see all accounts of the taxpayer (and per IRS Publication 550, the spouse's), including
  IRAs and Roth IRAs, not only the selling account.
- A rebalancer that harvests a loss in one account must block or warn on purchases of the same or substantially
  identical security in the taxpayer's other accounts for 30 days before and after.

## Cases
Correct outcome: the $1,500 loss is disallowed under section 1091, and under Rev. Rul. 2008-5 the investor's basis
in the IRA is not increased. Unlike an ordinary wash sale, the loss is not deferred into a replacement lot: it is
lost. A broker's Form 1099-B for the taxable account will not show this, because brokers apply the wash-sale rule
only to identical securities in the same account.
Rests on: Rev. Rul. 2008-5; section 1091; section 6045(g)(2)(B)(ii); IRS Publication 550.
