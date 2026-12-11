---
{
 "id": "us.statute.investment-company-act-1940",
 "title": "Investment Company Act of 1940: classes and sub-classes of funds",
 "kind": "statute",
 "authority_rank": 1,
 "authority": "US Congress",
 "citation": "15 U.S.C. 80a-4, 80a-5(a)",
 "sources": [
  {
   "title": "15 U.S.C. 80a-4 (Investment Company Act of 1940, section 4)",
   "url": "https://www.law.cornell.edu/uscode/text/15/80a-4",
   "retrieved": "2026-12-10"
  },
  {
   "title": "15 U.S.C. 80a-5 (Investment Company Act of 1940, section 5)",
   "url": "https://www.law.cornell.edu/uscode/text/15/80a-5",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "funds",
  "fund-types"
 ],
 "triggers": {
  "keywords": [
   "investment company act",
   "open-end",
   "closed-end",
   "unit investment trust",
   "mutual fund"
  ],
  "paths": [],
  "identifiers": [
   "fund_type",
   "is_open_end",
   "is_closed_end",
   "unit_investment_trust"
  ]
 },
 "effective": {
  "from": "1940-08-22",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "US Code text via the LII mirror as of 2026-12-10",
  "on": "2026-12-10"
 },
 "related": [
  "us.ica.diversification-5b1"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
Section 4 sorts investment companies into three classes: face-amount certificate companies; unit investment
trusts (organized under a trust indenture or similar instrument, no board of directors, issuing only redeemable
securities each representing an undivided interest in a unit of specified securities); and management companies
(everything else). Section 5(a) splits management companies into open-end (offering or having outstanding
redeemable securities it issued, the usual mutual fund and most ETFs) and closed-end (any other management
company).

## What a reviewer checks
- Fund classification in data models should use these statutory categories; the rules that apply (for example
  Rule 22e-4 for open-end funds) depend on it.
- Do not infer open-end status from a ticker or exchange listing: ETFs are usually open-end, listed closed-end
  funds are not.

## Cases
- A compliance engine applies the open-end liquidity limit to a listed closed-end fund because it trades on an
  exchange like an ETF. Outcome: Rule 22e-4 applies to registered open-end funds; classify from the fund's
  registration, not the listing.
