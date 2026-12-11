---
{
 "id": "us.finra.5310-best-execution",
 "title": "FINRA Rule 5310: best execution and interpositioning",
 "kind": "sro_rule",
 "authority_rank": 3,
 "authority": "FINRA",
 "citation": "FINRA Rule 5310",
 "sources": [
  {
   "title": "FINRA Rule 5310 (Best Execution and Interpositioning)",
   "url": "https://www.finra.org/rules-guidance/rulebooks/finra-rules/5310",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "broker-dealers",
  "best-execution",
  "order-routing"
 ],
 "triggers": {
  "keywords": [
   "best execution",
   "order routing",
   "execution quality",
   "price improvement",
   "regular and rigorous",
   "interpositioning",
   "payment for order flow"
  ],
  "paths": [],
  "identifiers": [
   "best_execution",
   "route_order",
   "routing_table",
   "execution_quality",
   "price_improvement",
   "venue_score",
   "smart_order_router"
  ]
 },
 "effective": {
  "from": "2014-05-09",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "FINRA rulebook page as of 2026-12-10",
  "on": "2026-12-10"
 },
 "related": [
  "us.case.trading.best-execution-review",
  "us.sec.advisers.fiduciary-duty-interpretation"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
A member must use reasonable diligence to find the best market for a security and trade there so the customer's
price is as favourable as possible under prevailing conditions. Factors include the market's character (price,
volatility, liquidity, pressure on communications), the size and type of the transaction, the number of markets
checked, the accessibility of quotations, and the order's terms as communicated. Inserting an unnecessary third
party between the customer and the best market (interpositioning) is barred, and understaffing is no excuse.
The duty covers agency and principal trades. Firms that route customer orders automatically or internalize them
must do a "regular and rigorous" review of execution quality at least quarterly, by security and order type,
comparing markets on price improvement and disimprovement, likelihood of execution of limit orders, speed, size,
transaction costs, customer needs, and the effect of internalization or payment for order flow, then change
routing or document why not. Securities with limited quotations need written procedures for finding the best
inter-dealer market.

## What a reviewer checks
- Routing logic must not rank venues by rebates or order-flow payments ahead of execution quality.
- The firm needs stored execution-quality data per venue, security and order type to run the quarterly review;
  routing changes and their reasons must be logged.
- For thinly quoted instruments, the code should consult other pricing data rather than accept the only quote.

## Cases
- See the worked case on the quarterly routing review.
