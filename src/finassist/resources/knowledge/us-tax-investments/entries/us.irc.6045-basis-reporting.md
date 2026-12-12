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
   "title": "eCFR 26 CFR 1.6045-1",
   "url": "https://www.ecfr.gov/current/title-26/section-1.6045-1",
   "retrieved": "2026-12-11"
  },
  {
   "title": "IRS, Instructions for Form 1099-DA (2026)",
   "url": "https://www.irs.gov/instructions/i1099da",
   "retrieved": "2026-12-11"
  },
  {
   "title": "eCFR 26 CFR 1.6045A-1",
   "url": "https://www.ecfr.gov/current/title-26/section-1.6045A-1",
   "retrieved": "2026-12-12"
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
   "1099-da",
   "1099da",
   "covered security",
   "noncovered",
   "cost basis reporting",
   "adjusted basis",
   "gross proceeds"
  ],
  "paths": [
   "*[/_-]1099b*",
   "*[/_-]1099_b*",
   "*[/_-]1099-b*"
  ],
  "identifiers": [
   "form_1099b",
   "form_1099da",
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
  "against": "US Code text via the LII mirror as of 2026-12-10; eCFR (not an official legal edition) as of 2026-12-11 for 26 CFR 1.6045-1 and 2026-12-12 for 1.6045-1(d)(2)(ii)(B) and 1.6045A-1; IRS Instructions for Form 1099-DA (2026) as of 2026-12-11",
  "on": "2026-12-12"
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
plan shares) on or after January 1, 2012; other specified securities on or after
January 1, 2013 or later dates set by Treasury. The statute names digital assets acquired on or after January 1,
2023 as specified securities, but under the regulations digital assets become covered securities from 2026: 26 CFR
1.6045-1(a)(15)(i)(J) covers a digital asset that a broker providing custodial services acquires in the customer's
account on or after January 1, 2026 (for cash, stored-value cards, other digital assets or other property or
services), and paragraphs (H) and (K) use the same date for digital asset options and other digital asset
contracts. A security
transferred into an account stays covered only if a transfer statement under section 6045A accompanies it. No
transfer statement is required for a specified security whose sale is reportable as a digital asset (26 CFR
1.6045A-1(a)(1)(vi)), so the receiving broker cannot count on one for such an asset. For
basis, the broker uses first-in first-out unless the customer adequately identifies the lots (or, for
average-basis stock, the account's average-basis method), and it applies the wash-sale rule only to identical
securities bought and sold in the same account. Options granted or acquired on or after January 1, 2013 have
their own reporting rules (section 6045(h)).

Sales of digital assets are reported on Form 1099-DA. The IRS instructions for Form 1099-DA (2026) have
brokers file it for digital asset sales they effect for customers, and say that a digital asset that is also a
security should generally go on Form 1099-DA and not Form 1099-B, with listed exceptions (certain section 1256
contracts, assets cleared on a limited-access regulated network, and money market fund shares).

## What a reviewer checks
- Each lot needs an acquisition date and a covered/noncovered flag derived from those dates and from transfer
  statements, not assumed.
- Broker 1099-B data is not a complete wash-sale computation for the taxpayer: cross-account, IRA, spouse and
  substantially-identical purchases are not reflected, so tax software must not treat it as final.
- The default lot method is FIFO unless an identification was made in time; a missing identification must not be
  silently replaced by a tax-optimal choice.
- Short-term versus long-term must follow the holding-period rules, with wash-sale tacking.
- Digital assets need their own covered-status rule (acquisition in a custodial broker account on or after
  2026-01-01, not the statute's 2023 date) and their own form: code that routes them through 1099-B logic is wrong outside the
  listed exceptions.
- An asset reportable as a digital asset that is transferred into an account must not be assumed to come with
  a transfer statement: none is required for it. Without acquisition information from the customer that the
  broker takes into account, 26 CFR 1.6045-1(d)(2)(ii)(B)(1) has the broker treat the units as acquired at
  the date and time of the transfer when it orders the units sold; code should record which of the two it used.

## Cases
- See the worked case on a transfer without a transfer statement.
