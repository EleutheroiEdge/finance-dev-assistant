---
{
 "id": "us.regulator.options-exchanges-occ",
 "title": "Options exchanges and the Options Clearing Corporation",
 "kind": "glossary",
 "authority_rank": 6,
 "authority": "SEC / OCC",
 "citation": "17 CFR 240.9b-1; OCC Rule 805",
 "sources": [
  {
   "title": "eCFR 17 CFR 240.9b-1",
   "url": "https://www.ecfr.gov/current/title-17/section-240.9b-1",
   "retrieved": "2026-12-10"
  },
  {
   "title": "SEC Release 34-57163, SR-OCC-2007-18, 73 FR 4297 (Jan. 24, 2008): OCC Rule 805 exercise-by-exception threshold",
   "url": "https://www.govinfo.gov/content/pkg/FR-2008-01-24/html/E8-1155.htm",
   "retrieved": "2026-12-10"
  },
  {
   "title": "FINRA Investor Insights: Trading Options: Understanding Assignment",
   "url": "https://www.finra.org/investors/insights/trading-options-understanding-assignment",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "regulators",
  "options"
 ],
 "triggers": {
  "keywords": [
   "options clearing corporation",
   "listed options",
   "options exchange",
   "clearing member",
   "cboe"
  ],
  "paths": [],
  "identifiers": [
   "occ_symbol",
   "option_series",
   "clearing_member"
  ]
 },
 "effective": {
  "from": "2008-01-24",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "draft",
 "related": [
  "us.options.exercise-assignment",
  "us.sec.exchange-act.rule-9b-1-options-disclosure"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
US-listed options trade on registered options exchanges (Cboe and others), which are self-regulatory
organizations whose rules the SEC approves. The Options Clearing Corporation clears listed options: it processes
exercises, assigns exercise notices to clearing members, and runs expiration procedures such as exercise by
exception (OCC Rule 805). The options markets prepare the options disclosure document that brokers must furnish
under Exchange Act Rule 9b-1.

Draft: the OCC's and Cboe's own pages could not be retrieved for this entry. The statements about the OCC rest
on the SEC's 2008 notice on Rule 805 and FINRA's investor guidance; its description as the sole clearing agency
for listed options was seen only in search summaries and is left out until checked.

## What a reviewer checks
- Option symbols and series should be stored in the standard OCC format with explicit expiration, strike, type
  and style, not parsed ad hoc from display strings.

## Cases
- Not applicable; see the exercise and assignment entry.
