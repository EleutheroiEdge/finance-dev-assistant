---
{
 "id": "us.case.tax.transfer-noncovered",
 "title": "Case: shares transferred in without a complete transfer statement",
 "kind": "case",
 "authority_rank": 6,
 "authority": "Worked example",
 "citation": "26 CFR 1.6045A-1; 26 U.S.C. 6045(g)(3)",
 "sources": [
  {
   "title": "eCFR 26 CFR 1.6045A-1",
   "url": "https://www.ecfr.gov/current/title-26/section-1.6045A-1",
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
  "transfers",
  "worked-case"
 ],
 "triggers": {
  "keywords": [
   "transfer statement",
   "account transfer",
   "noncovered",
   "missing basis"
  ],
  "paths": [],
  "identifiers": [
   "transfer_statement",
   "acat_transfer",
   "covered_security",
   "basis_unknown"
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
  "us.treas-reg.1-6045a-1-transfer-statements",
  "us.irc.6045-basis-reporting"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
Synthetic facts: a customer moves two lots to a new broker: 300 shares of a stock bought in 2019 and 100 shares of
the same stock bought in 2022. The transfer statement for the 2022 lot arrives without basis.

## What a reviewer checks
- The 2019 lot is noncovered in any case (stock acquired before 2011).
- For the 2022 lot, the receiving broker requests a complete statement; if it still lacks basis, the lot may be
  treated as noncovered on later sale.
- A missing basis must never become zero basis or the transfer-date price.

## Cases
Correct outcome: both lots are reported as noncovered if the complete statement never arrives; basis is shown as
unknown and the taxpayer supplies it. Code that fills in a basis of zero overstates gain; code that uses the
transfer-date value invents a basis.
Rests on: Treas. Reg. 1.6045A-1(a)(3) and (b)(12); section 6045(g)(3).
