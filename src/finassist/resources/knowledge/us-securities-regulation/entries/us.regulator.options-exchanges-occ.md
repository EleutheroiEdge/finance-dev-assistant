---
{
 "id": "us.regulator.options-exchanges-occ",
 "title": "Options exchanges and the Options Clearing Corporation",
 "kind": "glossary",
 "authority_rank": 6,
 "authority": "SEC / OCC",
 "citation": "15 U.S.C. 78c(a)(26), 78s(b); 17 CFR 240.9b-1; OCC Rule 805",
 "sources": [
  {
   "title": "eCFR 17 CFR 240.9b-1",
   "url": "https://www.ecfr.gov/current/title-17/section-240.9b-1",
   "retrieved": "2026-12-12"
  },
  {
   "title": "SEC Release 34-57163, SR-OCC-2007-18, 73 FR 4297 (Jan. 24, 2008): OCC Rule 805 exercise-by-exception threshold",
   "url": "https://www.govinfo.gov/content/pkg/FR-2008-01-24/html/E8-1155.htm",
   "retrieved": "2026-12-12"
  },
  {
   "title": "FINRA Investor Insights: Trading Options: Understanding Assignment",
   "url": "https://www.finra.org/investors/insights/trading-options-understanding-assignment",
   "retrieved": "2026-12-12"
  },
  {
   "title": "SEC Division of Trading and Markets: Clearing Agencies",
   "url": "https://www.sec.gov/about/divisions-offices/division-trading-markets/clearing-agencies",
   "retrieved": "2026-12-12"
  },
  {
   "title": "SEC Division of Trading and Markets: National Securities Exchanges",
   "url": "https://www.sec.gov/about/divisions-offices/division-trading-markets/national-securities-exchanges",
   "retrieved": "2026-12-12"
  },
  {
   "title": "15 U.S.C. 78c (definitions), US Code 2023 edition",
   "url": "https://www.govinfo.gov/content/pkg/USCODE-2023-title15/html/USCODE-2023-title15-chap2B-sec78c.htm",
   "retrieved": "2026-12-12"
  },
  {
   "title": "15 U.S.C. 78s (registration, responsibilities and oversight of self-regulatory organizations), US Code 2023 edition",
   "url": "https://www.govinfo.gov/content/pkg/USCODE-2023-title15/html/USCODE-2023-title15-chap2B-sec78s.htm",
   "retrieved": "2026-12-12"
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
 "status": "verified",
 "verified": {
  "against": "eCFR as of 2026-12-12 (not an official legal edition); Federal Register via govinfo; SEC and FINRA web pages as of 2026-12-12; US Code 2023 edition (govinfo) for 15 U.S.C. 78c and 78s",
  "on": "2026-12-12"
 },
 "related": [
  "us.options.exercise-assignment",
  "us.sec.exchange-act.rule-9b-1-options-disclosure"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
US-listed options trade on national securities exchanges registered with the SEC; its list of registered exchanges
includes Cboe Exchange, Inc. and other Cboe exchanges. The Options Clearing Corporation (OCC) is a clearing agency
registered with the SEC and, in FINRA's words, the options industry clearing house. National securities exchanges
and registered clearing agencies are self-regulatory organizations: each files its proposed rule changes with the
SEC, and a rule change takes effect only when the SEC approves it or the statute otherwise permits (15 U.S.C.
78s(b)).

The OCC assigns exercise notices at random to firms that hold short positions, and each firm then assigns them to
its customers. OCC Rule 805 sets the expiration-date exercise procedures, including exercise by exception. As
the SEC's 2008 order describes it, an option in the money at expiration by more than a threshold amount is
exercised automatically unless the clearing member carrying the position instructs otherwise; the order also
records that the threshold for equity options had been lowered several times. The options markets prepare the
options disclosure document. A broker or dealer may not accept a customer's order in an options class that has
a definitive options disclosure document, or approve the account for it, unless it furnishes or has furnished
the document to the customer (Exchange Act Rule 9b-1(d)(1)).

## What a reviewer checks
- Option symbols and series should be stored in the standard OCC format with explicit expiration, strike, type
  and style, not parsed ad hoc from display strings.
- The exercise-by-exception threshold belongs in dated configuration with its source, not in code: it is an OCC
  rule value, the 2008 order cited here is one of several changes to it, and this entry does not give today's.

## Cases
- Not applicable; see the exercise and assignment entry.
