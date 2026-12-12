---
{
 "id": "us.regulator.sec",
 "title": "The SEC: role and reach",
 "kind": "glossary",
 "authority_rank": 6,
 "authority": "SEC",
 "citation": "SEC mission statement; Exchange Act",
 "sources": [
  {
   "title": "SEC: Mission",
   "url": "https://www.sec.gov/about/mission",
   "retrieved": "2026-12-10"
  },
  {
   "title": "15 U.S.C. 78d (Securities Exchange Act of 1934, section 4), US Code 2023 edition",
   "url": "https://www.govinfo.gov/content/pkg/USCODE-2023-title15/html/USCODE-2023-title15-chap2B-sec78d.htm",
   "retrieved": "2026-12-12"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "regulators"
 ],
 "triggers": {
  "keywords": [
   "securities and exchange commission",
   "sec filing",
   "sec registered",
   "edgar"
  ],
  "paths": [],
  "identifiers": [
   "sec_registered",
   "sec_file_number",
   "cik"
  ]
 },
 "effective": {
  "from": "1934-06-06",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "SEC web page as of 2026-12-10; US Code 2023 edition (govinfo) for 15 U.S.C. 78d as of 2026-12-12",
  "on": "2026-12-12"
 },
 "related": [
  "us.regulator.finra",
  "us.regulator.msrb"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
The Securities and Exchange Commission is the federal agency for the securities markets, established by section 4
of the Securities Exchange Act of 1934, enacted June 6, 1934 (15 U.S.C. 78d). It describes its mission
as protecting investors, maintaining fair, orderly and efficient markets, and facilitating capital formation. It
writes and enforces rules under the 1933, 1934 and 1940 Acts; registers and examines investment advisers,
investment companies and broker-dealers; and oversees the self-regulatory organizations (FINRA, the MSRB, the
exchanges and the clearing agencies), whose rules it approves.

## What a reviewer checks
- An authority label in code or data should name the right body: an SEC rule (17 CFR), an SRO rule (FINRA, MSRB,
  an exchange) and IRS guidance have different force and different update cycles.
- Rule references should cite the CFR section, not a press release.

## Cases
- A compliance table labels FINRA Rule 2111 as an SEC rule. Outcome: wrong authority; SRO rules are approved by
  the SEC but are the SRO's rules, and the label drives which source is checked for updates.
