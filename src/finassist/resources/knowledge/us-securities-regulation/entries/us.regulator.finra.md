---
{
 "id": "us.regulator.finra",
 "title": "FINRA: self-regulatory organization for broker-dealers",
 "kind": "glossary",
 "authority_rank": 6,
 "authority": "FINRA",
 "citation": "FINRA: About FINRA",
 "sources": [
  {
   "title": "FINRA: About FINRA",
   "url": "https://www.finra.org/about",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "regulators",
  "broker-dealers"
 ],
 "triggers": {
  "keywords": [
   "finra",
   "registered representative",
   "self-regulatory organization",
   "member firm"
  ],
  "paths": [],
  "identifiers": [
   "finra_rule",
   "crd_number",
   "registered_rep"
  ]
 },
 "effective": {
  "from": "2007-07-30",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "FINRA web page as of 2026-12-10",
  "on": "2026-12-10"
 },
 "related": [
  "us.regulator.sec",
  "us.finra.2111-suitability",
  "us.finra.5310-best-execution"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
FINRA is a private, not-for-profit self-regulatory organization that writes and enforces rules for its member
broker-dealers and their registered representatives, examines firms, and administers qualification exams. It is
registered with the SEC and works under SEC supervision; it is not a government agency and is funded by its
members.

## What a reviewer checks
- FINRA rules bind member firms and their associated persons, not investment advisers acting only as advisers.
  Code that applies FINRA rules to an adviser-only flow (or skips them for a broker flow) has the scope wrong.
- FINRA rule text is copyrighted: paraphrase and link, do not copy it into products.

## Cases
- An adviser-only portfolio tool enforces FINRA options-account approval for its own clients. Outcome: harmless
  but mis-scoped; the duty sits with the executing broker. The adviser's own duties come from the Advisers Act.
