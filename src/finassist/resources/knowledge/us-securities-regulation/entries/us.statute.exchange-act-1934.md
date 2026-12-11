---
{
 "id": "us.statute.exchange-act-1934",
 "title": "Securities Exchange Act of 1934: outline for firm software",
 "kind": "statute",
 "authority_rank": 1,
 "authority": "US Congress",
 "citation": "15 U.S.C. 78a et seq. (sections 10, 15, 15B)",
 "sources": [
  {
   "title": "15 U.S.C. 78j (Securities Exchange Act of 1934, section 10)",
   "url": "https://www.law.cornell.edu/uscode/text/15/78j",
   "retrieved": "2026-12-10"
  },
  {
   "title": "15 U.S.C. 78o (Securities Exchange Act of 1934, section 15)",
   "url": "https://www.law.cornell.edu/uscode/text/15/78o",
   "retrieved": "2026-12-10"
  },
  {
   "title": "15 U.S.C. 78o-4 (Securities Exchange Act of 1934, section 15B)",
   "url": "https://www.law.cornell.edu/uscode/text/15/78o-4",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "securities-law",
  "broker-dealers",
  "markets"
 ],
 "triggers": {
  "keywords": [
   "exchange act",
   "broker-dealer",
   "registered broker",
   "municipal securities dealer"
  ],
  "paths": [],
  "identifiers": [
   "broker_dealer",
   "is_broker_dealer",
   "crd_number"
  ]
 },
 "effective": {
  "from": "1934-06-06",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "US Code text via the LII mirror as of 2026-12-10",
  "on": "2026-12-10"
 },
 "related": [
  "us.sec.exchange-act.rule-10b-5",
  "us.sec.exchange-act.rule-17a-3",
  "us.sec.exchange-act.rule-17a-4",
  "us.sec.reg-sho",
  "us.regulator.msrb"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
The Exchange Act governs secondary trading, market participants and self-regulatory organizations. Parts that
matter most to firm software:
- Section 10(b) (15 U.S.C. 78j(b)) forbids using "any manipulative or deceptive device or contrivance" in
  connection with the purchase or sale of any security, in breach of SEC rules; Rule 10b-5 implements it.
- Section 15(a) (15 U.S.C. 78o(a)) makes it unlawful for a broker or dealer to effect or induce securities
  transactions through interstate commerce unless registered, with narrow exceptions.
- Section 15B (15 U.S.C. 78o-4) requires registration of municipal securities dealers and municipal advisors and
  creates the Municipal Securities Rulemaking Board.
- Section 17 is the source of the broker-dealer books-and-records rules (Rules 17a-3 and 17a-4).

## What a reviewer checks
- Features that route, execute or solicit customer orders imply broker-dealer status; the code should not let an
  unregistered party perform those steps.
- Recordkeeping code for a broker-dealer must meet Rules 17a-3 and 17a-4, not a home-grown retention policy.
- Market-facing logic (order marking, short sales) must follow Regulation SHO.

## Cases
- An adviser's tool starts accepting retail orders and routing them for a fee per trade. Outcome: that is broker
  activity under section 15(a); it needs a registered broker-dealer in the flow.
