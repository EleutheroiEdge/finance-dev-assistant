---
{
 "id": "us.finra.4512-customer-account-information",
 "title": "FINRA Rule 4512: customer account information and trusted contact",
 "kind": "sro_rule",
 "authority_rank": 3,
 "authority": "FINRA",
 "citation": "FINRA Rule 4512",
 "sources": [
  {
   "title": "FINRA Rule 4512 (Customer Account Information)",
   "url": "https://www.finra.org/rules-guidance/rulebooks/finra-rules/4512",
   "retrieved": "2026-12-10"
  },
  {
   "title": "eCFR 17 CFR 240.17a-3",
   "url": "https://www.ecfr.gov/current/title-17/section-240.17a-3",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "broker-dealers",
  "account-opening",
  "kyc"
 ],
 "triggers": {
  "keywords": [
   "trusted contact",
   "account information",
   "customer account",
   "legal age",
   "account opening",
   "discretionary authority"
  ],
  "paths": [],
  "identifiers": [
   "trusted_contact",
   "account_holder",
   "date_of_birth",
   "tax_id",
   "occupation",
   "employer",
   "discretion_granted"
  ]
 },
 "effective": {
  "from": "2019-05-08",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "FINRA rulebook page as of 2026-12-10",
  "on": "2026-12-10"
 },
 "related": [
  "us.sec.exchange-act.rule-17a-3"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
For each account a member keeps the customer's name and residence, whether the customer is of legal age, the
responsible associated persons, the signature of the partner, officer or manager who accepted the account, the
persons authorized to act for an entity, and the name and contact details of a trusted contact person aged 18 or
older (with reasonable efforts to obtain one; a missing trusted contact does not block the account). For
non-institutional accounts the firm makes reasonable efforts to obtain, before the first trade settles, the tax
identification number, occupation and employer, and whether the customer is associated with another member. For
discretionary accounts it keeps the dated signature of each person authorized to exercise discretion. Updated
information is kept for six years after the update, and the last version for six years after the account closes.

## What a reviewer checks
- Account models need history for each field (not overwrite), with six-year retention after update and closure.
- The trusted-contact flow must record the disclosure given and the reasonable efforts made, not just a nullable
  field.
- Discretion should be stored per authorized person with the date granted.

## Cases
- A profile update overwrites the old address with no history. Outcome: the prior information must be preserved
  for six years after the update.
