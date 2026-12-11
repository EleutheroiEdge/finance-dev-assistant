---
{
 "id": "us.irc.6045-basis-reporting",
 "title": "Broker basis reporting on Form 1099-B (IRC section 6045(g))",
 "kind": "statute",
 "authority_rank": 1,
 "authority": "US Congress",
 "citation": "26 U.S.C. 6045(g), (h)",
 "sources": [
  {
   "title": "26 U.S.C. 6045",
   "url": "https://www.law.cornell.edu/uscode/text/26/6045",
   "retrieved": "2026-12-10"
  },
  {
   "title": "eCFR 26 CFR 1.6045A-1",
   "url": "https://www.ecfr.gov/current/title-26/section-1.6045A-1",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "tax",
  "cost-basis",
  "reporting",
  "1099-b"
 ],
 "triggers": {
  "keywords": [
   "1099-b",
   "1099b",
   "covered security",
   "noncovered",
   "cost basis reporting",
   "adjusted basis",
   "gross proceeds"
  ],
  "paths": [
   "**/*1099b*",
   "**/*1099_b*",
   "**/*1099-b*"
  ],
  "identifiers": [
   "form_1099b",
   "covered_security",
   "is_covered",
   "noncovered",
   "basis_reported",
   "gross_proceeds",
   "cost_basis"
  ]
 },
 "effective": {
  "from": "2008-10-03",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "US Code text via the LII mirror as of 2026-12-10",
  "on": "2026-12-10"
 },
 "related": [
  "us.treas-reg.1-1012-1-lot-identification",
  "us.treas-reg.1-6045a-1-transfer-statements",
  "us.irc.1091-wash-sales",
  "us.case.tax.transfer-noncovered"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
When a broker reports gross proceeds of a "covered security", it must also report the customer's adjusted basis and
whether the gain or loss is short-term or long-term. Covered status depends on the acquisition date: corporate
stock acquired on or after January 1, 2011; stock eligible for average basis (mutual fund and dividend reinvestment
plan shares) on or after January 1, 2012; other specified securities (such as most debt instruments and options)
on or after January 1, 2013 or later dates set by Treasury; digital assets on or after January 1, 2023. A security
transferred into an account stays covered only if a transfer statement under section 6045A accompanies it. For
basis, the broker uses first-in first-out unless the customer adequately identifies the lots (or, for
average-basis stock, the account's average-basis method), and it applies the wash-sale rule only to identical
securities bought and sold in the same account. Options granted or acquired on or after January 1, 2013 have
their own reporting rules (section 6045(h)).

## What a reviewer checks
- Each lot needs an acquisition date and a covered/noncovered flag derived from those dates and from transfer
  statements, not assumed.
- Broker 1099-B data is not a complete wash-sale computation for the taxpayer: cross-account, IRA, spouse and
  substantially-identical purchases are not reflected, so tax software must not treat it as final.
- The default lot method is FIFO unless an identification was made in time; a missing identification must not be
  silently replaced by a tax-optimal choice.
- Short-term versus long-term must follow the holding-period rules, with wash-sale tacking.

## Cases
- See the worked case on a transfer without a transfer statement.
