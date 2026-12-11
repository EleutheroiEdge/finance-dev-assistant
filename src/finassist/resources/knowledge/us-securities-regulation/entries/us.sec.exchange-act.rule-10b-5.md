---
{
 "id": "us.sec.exchange-act.rule-10b-5",
 "title": "Rule 10b-5: employment of manipulative and deceptive devices",
 "kind": "regulation",
 "authority_rank": 2,
 "authority": "SEC",
 "citation": "17 CFR 240.10b-5",
 "sources": [
  {
   "title": "eCFR 17 CFR 240.10b-5",
   "url": "https://www.ecfr.gov/current/title-17/section-240.10b-5",
   "retrieved": "2026-12-10"
  },
  {
   "title": "15 U.S.C. 78j (Securities Exchange Act of 1934, section 10)",
   "url": "https://www.law.cornell.edu/uscode/text/15/78j",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "antifraud",
  "disclosure",
  "trading"
 ],
 "triggers": {
  "keywords": [
   "10b-5",
   "material misstatement",
   "material omission",
   "misleading statement",
   "insider trading",
   "market manipulation"
  ],
  "paths": [],
  "identifiers": [
   "material_nonpublic",
   "mnpi",
   "restricted_list",
   "watch_list"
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
  "us.statute.exchange-act-1934",
  "us.finra.3110-supervision"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
Rule 10b-5 makes it unlawful, in connection with the purchase or sale of any security and through interstate
commerce, the mails or an exchange, to (a) use any device, scheme or artifice to defraud, (b) make an untrue
statement of a material fact or omit a material fact needed to make statements not misleading, or (c) engage in
any act, practice or course of business that operates as a fraud or deceit. It is the general antifraud rule
behind insider-trading and misstatement cases.

## What a reviewer checks
- Customer-facing figures (performance, yields, fees, risk scores) must be computed from the data they claim to
  describe; a silent fallback, stale cache or default that produces a confident but wrong number is a
  misstatement risk.
- Restricted and watch lists for material nonpublic information must be enforced before order entry, not only
  reported after the fact.
- Generated disclosures must not drop a material caveat when an input is missing.

## Cases
- A report shows a portfolio return computed while silently skipping positions with missing prices, and the
  report is sent to clients. Outcome: the omission can make the statement misleading; the code must fail or
  disclose the gap.
