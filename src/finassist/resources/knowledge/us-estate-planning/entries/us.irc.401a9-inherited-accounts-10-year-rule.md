---
{
 "id": "us.irc.401a9-inherited-accounts-10-year-rule",
 "title": "Inherited retirement accounts: beneficiaries and the 10-year rule",
 "kind": "regulation",
 "authority_rank": 2,
 "authority": "Treasury / IRS",
 "citation": "26 U.S.C. 401(a)(9)(H); 26 CFR 1.401(a)(9)-3 to -5",
 "sources": [
  {
   "title": "eCFR 26 CFR 1.401(a)(9)-3",
   "url": "https://www.ecfr.gov/current/title-26/section-1.401(a)(9)-3",
   "retrieved": "2026-12-10"
  },
  {
   "title": "eCFR 26 CFR 1.401(a)(9)-4",
   "url": "https://www.ecfr.gov/current/title-26/section-1.401(a)(9)-4",
   "retrieved": "2026-12-10"
  },
  {
   "title": "eCFR 26 CFR 1.401(a)(9)-5",
   "url": "https://www.ecfr.gov/current/title-26/section-1.401(a)(9)-5",
   "retrieved": "2026-12-10"
  },
  {
   "title": "Required Minimum Distributions, final regulations, 89 FR 58886 (July 19, 2024)",
   "url": "https://www.govinfo.gov/content/pkg/FR-2024-07-19/html/2024-14542.htm",
   "retrieved": "2026-12-10"
  },
  {
   "title": "IRS: Retirement plan and IRA required minimum distributions FAQs",
   "url": "https://www.irs.gov/retirement-plans/retirement-plan-and-ira-required-minimum-distributions-faqs",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "estate",
  "retirement",
  "rmd",
  "beneficiaries"
 ],
 "triggers": {
  "keywords": [
   "inherited ira",
   "beneficiary ira",
   "10-year rule",
   "eligible designated beneficiary",
   "designated beneficiary",
   "beneficiary designation",
   "stretch ira"
  ],
  "paths": [
   "*[/_-]inherited_ira*",
   "*[/_-]inherited_retirement*"
  ],
  "identifiers": [
   "inherited_ira",
   "beneficiary_type",
   "eligible_designated_beneficiary",
   "ten_year_rule",
   "beneficiary_rmd",
   "date_of_death",
   "is_edb"
  ]
 },
 "effective": {
  "from": "2025-01-01",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "eCFR as of 2026-12-10 (not an official legal edition); Federal Register (govinfo); IRS RMD FAQ",
  "on": "2026-12-10"
 },
 "related": [
  "us.irc.401a9-required-minimum-distributions",
  "us.case.estate.inherited-ira-after-rbd"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
For owners who die after December 31, 2019, a designated beneficiary who is not an "eligible designated
beneficiary" must empty the inherited account by the end of the calendar year that includes the tenth anniversary
of the owner's death. Eligible designated beneficiaries are the surviving spouse, a child of the owner who has not
reached the age of majority (age 21 under the regulations, after which the 10-year rule starts), a disabled or
chronically ill individual, and an individual not more than 10 years younger than the owner. Under the final
regulations (published July 19, 2024, applying to distribution calendar years from 2025):
- if the owner died before the required beginning date, the 10-year rule requires no distributions before the end
  of the tenth year;
- if the owner died on or after the required beginning date, annual distributions must continue each year (based
  on the longer of the beneficiary's or the owner's remaining life expectancy), and the account must still be
  emptied by the end of the tenth year.
This entry does not summarize how beneficiaries are identified from beneficiary designations or plan documents.

## What a reviewer checks
- Beneficiary records need type (spouse, minor child with date of birth, disabled, chronically ill, other
  individual, non-individual), the owner's date of death and whether death was before or after the required
  beginning date; the RMD logic branches on all of these.
- After an after-RBD death, years 1 to 9 still need annual RMDs; a schedule that only empties the account in year
  10 is wrong.
- A minor child switches to the 10-year rule at 21; compute that date.

## Cases
- See the worked case on an inherited IRA after the required beginning date.
