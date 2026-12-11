---
{
 "id": "us.sec.advisers.fiduciary-duty-interpretation",
 "title": "Adviser fiduciary duty: duty of care and duty of loyalty (SEC 2019 interpretation)",
 "kind": "guidance",
 "authority_rank": 4,
 "authority": "SEC",
 "citation": "Release IA-5248, 84 FR 33669 (July 12, 2019)",
 "sources": [
  {
   "title": "Commission Interpretation Regarding Standard of Conduct for Investment Advisers, Release IA-5248, 84 FR 33669 (July 12, 2019)",
   "url": "https://www.govinfo.gov/content/pkg/FR-2019-07-12/html/2019-12208.htm",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "advisers",
  "fiduciary-duty",
  "best-execution",
  "conflicts"
 ],
 "triggers": {
  "keywords": [
   "fiduciary",
   "duty of care",
   "duty of loyalty",
   "trade allocation",
   "conflict of interest",
   "best execution"
  ],
  "paths": [],
  "identifiers": [
   "allocate_trades",
   "allocation_policy",
   "pro_rata_allocation",
   "conflict_disclosure"
  ]
 },
 "effective": {
  "from": "2019-07-12",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "Federal Register (govinfo) text as of 2026-12-10",
  "on": "2026-12-10"
 },
 "related": [
  "us.statute.advisers-act-1940",
  "us.reg-bi.15l-1"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
The SEC reads section 206 as imposing a fiduciary duty with two parts, applied to the whole relationship and
shaped by its agreed scope:
- Duty of care: advice in the client's best interest based on a reasonable understanding of the client's
  situation and goals (updated as they change); seeking best execution where the adviser selects brokers (best
  total cost or proceeds in the circumstances, not only the lowest commission), and reviewing execution
  periodically; and monitoring at a frequency that fits the agreed relationship.
- Duty of loyalty: not placing the adviser's interests ahead of the client's; full and fair disclosure of all
  material facts, including conflicts, specific enough for informed consent ("may" is not enough when a conflict
  exists); and fair allocation of investment opportunities, with the allocation practice disclosed. Pro rata
  allocation is not required.
The duty cannot be waived, though the scope of the relationship can be set by agreement with full disclosure and
informed consent.

## What a reviewer checks
- Trade allocation across accounts must follow a written, deterministic rule and record the result per account;
  allocation must not systematically favour accounts that pay higher fees (such as performance fees)
  or proprietary accounts, unless that is disclosed and consistent with the duty.
- Code that picks brokers or venues should record the factors considered, not only the cheapest commission.
- Disclosure text generated from templates must state actual conflicts plainly.
- Rebalancing or monitoring schedules should match what the client agreement promises.

## Cases
- A partially filled block order is allocated first to accounts that pay performance fees. Outcome: inconsistent
  with the duty of loyalty unless disclosed and justified; allocate by the disclosed rule (for example pro rata by
  order size) and log it.
