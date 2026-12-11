---
{
 "id": "us.finra.2360-options",
 "title": "FINRA Rule 2360: options accounts, disclosure, suitability and assignment allocation",
 "kind": "sro_rule",
 "authority_rank": 3,
 "authority": "FINRA",
 "citation": "FINRA Rule 2360(b)(11), (b)(16), (b)(19), (b)(23)",
 "sources": [
  {
   "title": "FINRA Rule 2360 (Options)",
   "url": "https://www.finra.org/rules-guidance/rulebooks/finra-rules/2360",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "options",
  "broker-dealers",
  "account-opening"
 ],
 "triggers": {
  "keywords": [
   "options account",
   "options approval",
   "options disclosure document",
   "uncovered",
   "naked option",
   "exercise assignment notice",
   "options level"
  ],
  "paths": [],
  "identifiers": [
   "options_level",
   "options_approval",
   "options_approved",
   "uncovered_writing",
   "odd_delivered",
   "assignment_allocation"
  ]
 },
 "effective": {
  "from": "2026-10-22",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "FINRA rulebook page as of 2026-12-10",
  "on": "2026-12-10"
 },
 "related": [
  "us.sec.exchange-act.rule-9b-1-options-disclosure",
  "us.options.exercise-assignment"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
- Disclosure ((b)(11)): the current options disclosure document goes to the customer at or before approval of
  the account for options; later amendments no later than the confirmation of a related trade. Customers approved
  for uncovered writing also get a special written statement.
- Opening accounts ((b)(16)): a designated principal approves or disapproves the account in writing, after the
  disclosure document has been furnished, based on information including investment objectives, employment,
  estimated annual income, net worth (excluding the family residence), liquid net worth, marital status and
  dependents, age, and investment experience and knowledge. The background and financial information is sent to
  the customer for verification within 15 days of approval, and a written agreement to abide by the rules is
  obtained within 15 days. Firms allowing uncovered short options need written criteria and minimum equity.
- Suitability ((b)(19)): recommendations need reasonable grounds; opening transactions need a reasonable basis
  that the customer has the knowledge and financial capacity to bear the risk.
- Allocation of exercise notices ((b)(23)(C)): each firm allocates assignments to customers by a fixed method,
  first-in first-out or an approved random method, and tells customers which in writing.

## What a reviewer checks
- Order entry for options must check the account's approved options level (for example covered calls only versus
  uncovered writing) before acceptance.
- The disclosure-document delivery date must be recorded and must precede the approval date.
- The 15-day verification and agreement deadlines should be tracked from the approval date.
- Assignment allocation must follow the disclosed method deterministically and keep its work papers.

## Cases
- An onboarding flow approves options trading and emails the disclosure document the next day. Outcome: delivery
  must be at or before approval.
