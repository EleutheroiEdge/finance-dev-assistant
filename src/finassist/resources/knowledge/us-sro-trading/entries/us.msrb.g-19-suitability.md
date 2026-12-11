---
{
 "id": "us.msrb.g-19-suitability",
 "title": "MSRB Rule G-19: suitability of municipal securities recommendations",
 "kind": "sro_rule",
 "authority_rank": 3,
 "authority": "MSRB",
 "citation": "MSRB Rule G-19",
 "sources": [
  {
   "title": "SEC Release 34-89154, SR-MSRB-2020-02, 85 FR 39613 (July 1, 2020): MSRB rules and Regulation Best Interest",
   "url": "https://www.govinfo.gov/content/pkg/FR-2020-07-01/html/2020-14115.htm",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "municipal-securities",
  "suitability",
  "recommendations"
 ],
 "triggers": {
  "keywords": [
   "suitability",
   "municipal",
   "muni",
   "recommendation",
   "quantitative suitability"
  ],
  "paths": [],
  "identifiers": [
   "muni_recommendation",
   "msrb_g19",
   "suitability_check"
  ]
 },
 "effective": {
  "from": "2020-07-01",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "Federal Register (govinfo) text of the 2020 approval order as of 2026-12-10",
  "on": "2026-12-10"
 },
 "related": [
  "us.reg-bi.15l-1",
  "us.finra.2111-suitability",
  "us.msrb.g-17-fair-dealing"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
Rule G-19 is the MSRB's suitability rule for dealers' recommendations of municipal securities, harmonized with
FINRA's suitability rule. Under the amendments the SEC approved in 2020 (Release 34-89154), G-19 does not apply to
recommendations subject to Regulation Best Interest; it continues to cover, for example, recommendations to
customers who are not retail customers under Regulation Best Interest and recommendations by bank dealers not
subject to it. The same amendments removed the requirement that the dealer control the account before the
quantitative (excessive trading) obligation applies.

## What a reviewer checks
- Route municipal recommendations to the right rule: Regulation Best Interest for retail recommendations by
  broker-dealers, G-19 for the rest.
- Excessive-trading checks for municipal accounts should not be gated on a "control" flag.

## Cases
- A muni recommendation engine skips quantitative checks unless the account is discretionary. Outcome: since the
  2020 amendments the control element is gone; run the check on recommended series regardless.

Note: the MSRB's own rule pages could not be retrieved for this entry; it was checked against the SEC's approval
order in the Federal Register.
