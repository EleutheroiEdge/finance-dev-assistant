---
{
 "id": "us.sec.reg-sho",
 "title": "Regulation SHO: short sales (Rules 200, 201, 203 and 204) in outline",
 "kind": "regulation",
 "authority_rank": 2,
 "authority": "SEC",
 "citation": "17 CFR 242.200-204",
 "sources": [
  {
   "title": "eCFR 17 CFR 242.200",
   "url": "https://www.ecfr.gov/current/title-17/section-242.200",
   "retrieved": "2026-12-10"
  },
  {
   "title": "eCFR 17 CFR 242.201",
   "url": "https://www.ecfr.gov/current/title-17/section-242.201",
   "retrieved": "2026-12-10"
  },
  {
   "title": "eCFR 17 CFR 242.203",
   "url": "https://www.ecfr.gov/current/title-17/section-242.203",
   "retrieved": "2026-12-10"
  },
  {
   "title": "eCFR 17 CFR 242.204",
   "url": "https://www.ecfr.gov/current/title-17/section-242.204",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "short-sales",
  "trading",
  "settlement"
 ],
 "triggers": {
  "keywords": [
   "short sale",
   "short exempt",
   "locate",
   "fail to deliver",
   "threshold security",
   "close-out",
   "regulation sho",
   "net long"
  ],
  "paths": [],
  "identifiers": [
   "short_sale",
   "is_short",
   "locate_id",
   "short_exempt",
   "sell_short",
   "order_side"
  ]
 },
 "effective": {
  "from": "2004-08-06",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "eCFR as of 2026-12-10 (not an official legal edition)",
  "on": "2026-12-10"
 },
 "related": [
  "us.statute.exchange-act-1934"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
- Rule 200: a short sale is a sale of a security the seller does not own, or one completed with borrowed
  shares. Ownership counts only to the extent of a net long position. Every sell order in an equity security must
  be marked "long", "short" or "short exempt"; "long" only if the seller is deemed to own the security and it is
  in the broker's possession or control, or reasonably expected to be by settlement.
- Rule 201: when a security falls 10% or more from the prior day's close, trading centers must stop short sales
  at or below the national best bid for the rest of that day and the next day, with exceptions.
- Rule 203(b): a broker-dealer may not accept or effect a short sale unless it has borrowed the security, has a
  bona fide arrangement to borrow it, or has reasonable grounds to believe it can be borrowed in time (the
  "locate"), and it must document this. Exceptions include bona fide market making.
- Rule 204: a clearing participant with a fail to deliver must close it out by the start of regular trading on
  the settlement day after settlement date (later deadlines apply to long-sale and market-maker fails). Until
  closed out, it and the brokers it clears for must pre-borrow before further short sales in that security.

## What a reviewer checks
- Sell orders must be marked from the account's net position across the aggregation unit, not from a single lot or
  a single sub-account.
- Short orders need a recorded locate (source, time, quantity) before acceptance.
- A sell order that turns a long position short (selling more than is held) must be split or marked short.
- Rebalancers that sell before the purchase settles must not mark the sale "long" without the deemed-ownership
  facts.

## Cases
- A model rebalance sells 1,200 shares while the account holds 1,000. Outcome: 1,000 may be marked long and 200
  are a short sale needing a locate, or the order must be capped at the holding.
