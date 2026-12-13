---
{
 "id": "us.treas-reg.1-6045a-1-transfer-statements",
 "title": "Transfer statements for covered securities (Treas. Reg. 1.6045A-1)",
 "kind": "regulation",
 "authority_rank": 2,
 "authority": "Treasury / IRS",
 "citation": "26 CFR 1.6045A-1",
 "sources": [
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
  "transfers"
 ],
 "triggers": {
  "keywords": [
   "transfer statement",
   "acat",
   "account transfer",
   "transferred securities",
   "noncovered"
  ],
  "paths": [],
  "identifiers": [
   "transfer_statement",
   "acat_transfer",
   "incoming_transfer",
   "basis_transfer"
  ]
 },
 "effective": {
  "from": "2010-10-18",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "eCFR as of 2026-12-10, and as of 2026-12-12 for paragraphs (a)(1)(vi) and (a)(3) (not an official legal edition)",
  "on": "2026-12-12"
 },
 "related": [
  "us.irc.6045-basis-reporting",
  "us.case.tax.transfer-noncovered"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
When custody of a specified security moves to another broker, the transferring party must give the receiving
broker a transfer statement within 15 days after the settlement date of the transfer. For a covered security it
includes the total adjusted basis, the original acquisition date and any wash-sale holding-period adjustment,
separately for each acquisition date and price. If a statement is missing or incomplete, the receiving broker
must request it (once); if it still does not arrive complete, the broker may treat the security as noncovered when
it is later sold or transferred. Corrections are due within 15 days of learning new information (not required
after 18 months). No transfer statement is required for a specified security whose sale is reportable as a
digital asset under the coordination rules of 26 CFR 1.6045-1(c)(8) (paragraph (a)(1)(vi)); a transferor that
chooses to send one for a tokenized security is not penalized under section 6722 for errors in it.

## What a reviewer checks
- Incoming transfers must keep per-lot basis, acquisition dates and wash-sale holding-period adjustments, not a
  single average.
- A position received without a complete statement must be marked noncovered, not given a zero or today's-price
  basis.
- Outgoing transfers must produce the statement within 15 days of settlement.
- A transfer of an asset that is reportable as a digital asset is outside this rule: code must not wait for,
  or require, a transfer statement for it. The coordination rules decide which assets those are; a dual
  classification asset they leave out of digital-asset reporting (certain section 1256 contracts, assets on a
  limited-access regulated network, money market fund shares) is not within this exception, and the ordinary
  transfer-statement rules apply to it.

## Cases
- See the worked case on a transfer without a transfer statement.
