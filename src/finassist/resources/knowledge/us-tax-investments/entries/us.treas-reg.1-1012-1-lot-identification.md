---
{
 "id": "us.treas-reg.1-1012-1-lot-identification",
 "title": "Lot identification and average basis (Treas. Reg. 1.1012-1(c) and (e))",
 "kind": "regulation",
 "authority_rank": 2,
 "authority": "Treasury / IRS",
 "citation": "26 CFR 1.1012-1(c), (e)",
 "sources": [
  {
   "title": "eCFR 26 CFR 1.1012-1",
   "url": "https://www.ecfr.gov/current/title-26/section-1.1012-1",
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
  "cost-basis",
  "lots"
 ],
 "triggers": {
  "keywords": [
   "specific identification",
   "specific lot",
   "fifo",
   "first-in first-out",
   "average cost",
   "average basis",
   "lot relief",
   "highest cost",
   "standing order"
  ],
  "paths": [
   "*[/_-]tax_lot*",
   "*[/_-]taxlot*",
   "*[/_-]lot_selection*",
   "*[/_-]lot_relief*"
  ],
  "identifiers": [
   "lot_method",
   "lot_selection",
   "select_lots",
   "specific_id",
   "fifo",
   "hifo",
   "average_cost",
   "tax_lot",
   "lot_relief_method"
  ]
 },
 "effective": {
  "from": "2010-10-18",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "eCFR as of 2026-12-10 (not an official legal edition)",
  "on": "2026-12-10"
 },
 "related": [
  "us.irc.6045-basis-reporting",
  "us.case.tax.specific-lot-vs-fifo"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
If the taxpayer does not adequately identify which shares are sold, the shares sold are the earliest acquired
(first-in first-out). For shares held by a broker, adequate identification means the taxpayer specifies the
particular shares to the broker and the broker confirms in writing within a reasonable time; the identification
must be made no later than the earlier of the settlement date or the settlement time under Exchange Act Rule
15c6-1, and a standing order (for example "highest cost first") counts. Electronic confirmations are fine.
Shares in a regulated investment company, and dividend-reinvestment-plan shares, may instead use the average basis
method, applied account by account; for covered shares the broker's default method applies unless the taxpayer
elects another. Under averaging, shares sold are treated as the earliest acquired for holding period purposes, and
wash-sale rules still apply. Changing the method is prospective and is not a change in accounting method.

## What a reviewer checks
- The lot method in force for each sale (and any specific lots chosen) must be recorded with the time of the
  instruction, and that time must be no later than settlement.
- A selection made after settlement, or recomputed later for a better tax result, is not adequate identification;
  FIFO (or the account's averaging method) applies.
- Average basis is only for fund and DRP shares; using it for ordinary stock is wrong.
- Lot relief must be deterministic: same lots, same instruction, same result.

## Cases
- See the worked case on specific lot versus FIFO.
