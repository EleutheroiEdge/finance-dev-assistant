---
{
 "id": "us.sec.advisers.books-records-204-2",
 "title": "Adviser books and records (Rule 204-2)",
 "kind": "regulation",
 "authority_rank": 2,
 "authority": "SEC",
 "citation": "17 CFR 275.204-2",
 "sources": [
  {
   "title": "eCFR 17 CFR 275.204-2",
   "url": "https://www.ecfr.gov/current/title-17/section-275.204-2",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "advisers",
  "books-and-records",
  "retention"
 ],
 "triggers": {
  "keywords": [
   "books and records",
   "order memorandum",
   "performance support",
   "record retention",
   "five years",
   "discretionary"
  ],
  "paths": [],
  "identifiers": [
   "retention_years",
   "order_memo",
   "performance_workpapers",
   "audit_log"
  ]
 },
 "effective": {
  "from": "1961-06-06",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "eCFR as of 2026-12-10 (not an official legal edition)",
  "on": "2026-12-10"
 },
 "related": [
  "us.sec.exchange-act.rule-17a-4",
  "us.sec.advisers.marketing-rule-206-4-1"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
A registered adviser must keep, among others: journals and ledgers; (a)(3) a memorandum of each order given and
instruction received, showing its terms, who recommended and who placed it, the account, the date of entry and
the executing broker, with discretionary orders so marked; (a)(7) written communications about advice, orders and
performance; (a)(11) its advertisements; (a)(16) all records needed to form the basis for or demonstrate the
calculation of any performance it communicates; (a)(17) its compliance policies and annual reviews. Records are
generally kept five years from the end of the fiscal year of the last entry, the first two in an appropriate
office; advertisement and performance records five years from the end of the fiscal year in which they were last
disseminated. Electronic records must be indexed, protected against loss, alteration and destruction, limited to
authorized access, and promptly producible.

## What a reviewer checks
- Performance engines must persist the inputs (positions, prices, cash flows, fee assumptions) and the method
  version behind each published number, for at least the retention window after the last use.
- Order records need who recommended, who placed, the account and the date, with discretion flagged.
- Storage must prevent silent alteration (audit log or write-once storage).

## Cases
- A performance service recomputes history with corrected prices and overwrites the old results. Outcome:
  figures already published can no longer be demonstrated; keep versioned results and inputs.
