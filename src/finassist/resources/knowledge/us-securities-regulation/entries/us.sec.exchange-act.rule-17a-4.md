---
{
 "id": "us.sec.exchange-act.rule-17a-4",
 "title": "Rule 17a-4: preservation of broker-dealer records",
 "kind": "regulation",
 "authority_rank": 2,
 "authority": "SEC",
 "citation": "17 CFR 240.17a-4",
 "sources": [
  {
   "title": "eCFR 17 CFR 240.17a-4",
   "url": "https://www.ecfr.gov/current/title-17/section-240.17a-4",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "books-and-records",
  "retention",
  "broker-dealers"
 ],
 "triggers": {
  "keywords": [
   "retention period",
   "record retention",
   "worm",
   "non-rewriteable",
   "audit trail",
   "17a-4",
   "records preservation"
  ],
  "paths": [],
  "identifiers": [
   "retention_days",
   "retention_years",
   "retention_policy",
   "worm_storage",
   "legal_hold"
  ]
 },
 "effective": {
  "from": "1948-12-22",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "eCFR as of 2026-12-10 (not an official legal edition)",
  "on": "2026-12-10"
 },
 "related": [
  "us.sec.exchange-act.rule-17a-3",
  "us.sec.advisers.books-records-204-2"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
Rule 17a-4 says how long broker-dealer records are kept and how electronic records are stored.
- Paragraph (a): blotters, ledgers, securities position records and certain other 17a-3 records are kept at
  least 6 years, the first 2 years in an easily accessible place.
- Paragraph (b): most other records, including order memoranda and business communications (originals of
  communications received and copies of those sent relating to the business), are kept at least 3 years, the
  first 2 easily accessible.
- Paragraph (f): an electronic recordkeeping system must either keep a complete time-stamped audit trail of all
  modifications and deletions (who, what, when) that lets the original be recreated, or keep records
  exclusively in a non-rewriteable, non-erasable format.

## What a reviewer checks
- Retention periods come from configuration keyed by record type, with defaults no shorter than the rule.
- Deletion jobs must exclude records still inside their retention period and records on legal hold.
- Storage that allows in-place edits needs a full audit trail of each change, or the records must be written to
  non-rewriteable storage.
- Communications archives must not be dropped when a messaging integration is replaced.

## Cases
- A clean-up job deletes order records older than 2 years to save space. Outcome: order memoranda must be kept at
  least 3 years under paragraph (b); the job breaks the rule.
