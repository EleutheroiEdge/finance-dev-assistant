---
{
 "id": "us.irc.401a9-required-minimum-distributions",
 "title": "Required minimum distributions: applicable age and required beginning date (IRC 401(a)(9))",
 "kind": "statute",
 "authority_rank": 1,
 "authority": "US Congress",
 "citation": "26 U.S.C. 401(a)(9)(C)",
 "sources": [
  {
   "title": "26 U.S.C. 401 (including 401(a)(9))",
   "url": "https://www.law.cornell.edu/uscode/text/26/401",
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
  "tax",
  "retirement",
  "rmd"
 ],
 "triggers": {
  "keywords": [
   "required minimum distribution",
   "required beginning date",
   "applicable age",
   "rmd age",
   "secure 2.0",
   "uniform lifetime table"
  ],
  "paths": [
   "*[/_-]rmd[._/-]*",
   "*[/_-]required_minimum_distribution*"
  ],
  "identifiers": [
   "rmd",
   "rmd_age",
   "required_beginning_date",
   "applicable_age",
   "rmd_amount",
   "required_minimum_distribution",
   "first_rmd_year"
  ]
 },
 "effective": {
  "from": "2023-01-01",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "US Code text via the LII mirror as of 2026-12-10; IRS RMD FAQ page (updated 2026-01-29)",
  "on": "2026-12-10"
 },
 "related": [
  "us.case.tax.rmd-age-by-birth-year",
  "us.irc.401a9-inherited-accounts-10-year-rule"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
The required beginning date is April 1 of the calendar year after the later of the year the person reaches the
"applicable age" or, for an employer plan, the year the employee retires. The retirement alternative is not
available to 5-percent owners and does not apply to IRAs. Under section 401(a)(9)(C)(v), as amended by SECURE 2.0:
- a person who reaches age 72 after December 31, 2022 and age 73 before January 1, 2033 has an applicable age of
  73;
- a person who reaches age 74 after December 31, 2032 has an applicable age of 75.
The first distribution may be delayed to April 1 of the following year, but the second is still due by December
31 of that year. Roth IRA owners have no lifetime RMDs; designated Roth accounts in employer plans also have none
until after the owner's death. A missed RMD is subject to a 25% excise tax, reduced to 10% if corrected in time
(IRS FAQ).

## What a reviewer checks
- Compute the applicable age from the date of birth with both statutory clauses, not a single constant; the
  clauses overlap for people born in 1959 (see the worked case).
- Delaying the first RMD to April 1 means two distributions in that second year; projections must show both.
- IRAs use the age test only; the still-working exception is for employer plans and not for 5-percent owners.
- Ages and dates belong in configuration with the statute cited, since they changed in 2019 and 2022 and a further step is scheduled.

## Cases
- See the worked case on the RMD age by birth year.
