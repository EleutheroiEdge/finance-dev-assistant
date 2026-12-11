---
{
 "id": "us.statute.securities-act-1933",
 "title": "Securities Act of 1933, section 5: registration of offers and sales",
 "kind": "statute",
 "authority_rank": 1,
 "authority": "US Congress",
 "citation": "15 U.S.C. 77e",
 "sources": [
  {
   "title": "15 U.S.C. 77e (Securities Act of 1933, section 5)",
   "url": "https://www.law.cornell.edu/uscode/text/15/77e",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "securities-law",
  "registration",
  "offerings"
 ],
 "triggers": {
  "keywords": [
   "registration statement",
   "securities act",
   "prospectus",
   "public offering",
   "unregistered"
  ],
  "paths": [],
  "identifiers": [
   "registration_statement",
   "prospectus_delivered",
   "offering_exempt",
   "is_registered_offering"
  ]
 },
 "effective": {
  "from": "1933-05-27",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "US Code text via the LII mirror as of 2026-12-10",
  "on": "2026-12-10"
 },
 "related": [
  "us.statute.exchange-act-1934",
  "us.sec.exchange-act.rule-10b-5"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
Section 5 of the Securities Act of 1933 is the registration requirement for public offerings. Using the mails or
interstate commerce to offer a security is unlawful unless a registration statement has been filed (and is not
under a refusal or stop order), and selling or delivering it after sale is unlawful unless the registration
statement is in effect. Prospectuses used in the offering must meet the statutory content requirements of
section 10 of the Act. Exemptions (private placements and others) live in other sections and SEC rules; this note
does not cover them.

## What a reviewer checks
- Software that originates, allocates or distributes new issues must know whether an offering is registered or
  relies on an exemption, and must carry that status as data on the security, not infer it.
- Order flows that let users buy in an offering before effectiveness need a hard gate on the effective date.
- A prospectus or offering-document delivery step that is required by a flow should be recorded (what was
  delivered, when, to whom).

## Cases
- A platform lists a new fund interest and accepts binding purchase orders before the registration statement is
  effective. Outcome: the order flow conflicts with section 5(a); orders must wait for effectiveness or an
  exemption must be documented.
