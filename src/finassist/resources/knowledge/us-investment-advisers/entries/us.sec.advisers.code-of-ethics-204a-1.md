---
{
 "id": "us.sec.advisers.code-of-ethics-204a-1",
 "title": "Code of ethics and personal trading (Rule 204A-1)",
 "kind": "regulation",
 "authority_rank": 2,
 "authority": "SEC",
 "citation": "17 CFR 275.204A-1",
 "sources": [
  {
   "title": "eCFR 17 CFR 275.204A-1",
   "url": "https://www.ecfr.gov/current/title-17/section-275.204A-1",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "advisers",
  "personal-trading",
  "code-of-ethics"
 ],
 "triggers": {
  "keywords": [
   "code of ethics",
   "access person",
   "personal trading",
   "holdings report",
   "pre-clearance",
   "reportable security"
  ],
  "paths": [],
  "identifiers": [
   "access_person",
   "personal_trade",
   "preclearance",
   "holdings_report",
   "reportable_security"
  ]
 },
 "effective": {
  "from": "2004-07-09",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "eCFR as of 2026-12-10 (not an official legal edition)",
  "on": "2026-12-10"
 },
 "related": [
  "us.sec.advisers.books-records-204-2"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
A registered adviser's code of ethics must set a standard of conduct reflecting fiduciary duties, require
compliance with the securities laws, require access persons to report holdings and transactions (which the
adviser reviews), require prompt reporting of violations, and require written acknowledgment of the code.
- Initial holdings report within 10 days of becoming an access person, and annual holdings reports, each current
  as of no more than 45 days before submission.
- Quarterly transaction reports no later than 30 days after quarter end.
- Exceptions: accounts the person does not influence or control, automatic investment plans, and duplicate data
  already received from brokers within the deadline.
- Pre-approval before an access person acquires a security in an IPO or a limited offering.
- Reportable securities exclude direct US government obligations, money market instruments and money market
  funds, and open-end funds other than funds the adviser or an affiliate advises or underwrites.

## What a reviewer checks
- Personal-trading tools must compute the 10-day, 45-day-currency and 30-day deadlines from the right event dates.
- The reportable-security filter must keep affiliated ("reportable") open-end funds in scope.
- IPO and limited-offering purchases must be blocked or flagged until pre-approval is recorded.

## Cases
- A filter drops all open-end mutual funds from access-person reports. Outcome: wrong for funds the adviser or an
  affiliate advises; those remain reportable.
