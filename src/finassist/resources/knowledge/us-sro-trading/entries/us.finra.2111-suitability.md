---
{
 "id": "us.finra.2111-suitability",
 "title": "FINRA Rule 2111: suitability",
 "kind": "sro_rule",
 "authority_rank": 3,
 "authority": "FINRA",
 "citation": "FINRA Rule 2111",
 "sources": [
  {
   "title": "FINRA Rule 2111 (Suitability)",
   "url": "https://www.finra.org/rules-guidance/rulebooks/finra-rules/2111",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "broker-dealers",
  "recommendations",
  "suitability"
 ],
 "triggers": {
  "keywords": [
   "suitability",
   "suitable",
   "investment profile",
   "risk tolerance",
   "time horizon",
   "quantitative suitability",
   "churning"
  ],
  "paths": [],
  "identifiers": [
   "suitability_check",
   "is_suitable",
   "investment_profile",
   "risk_tolerance",
   "turnover_rate",
   "cost_equity_ratio"
  ]
 },
 "effective": {
  "from": "2020-06-30",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "FINRA rulebook page as of 2026-12-10",
  "on": "2026-12-10"
 },
 "related": [
  "us.reg-bi.15l-1",
  "us.msrb.g-19-suitability"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
A member firm or associated person needs a reasonable basis, from reasonable diligence into the customer's
investment profile, to believe a recommended transaction or strategy is suitable. The profile covers age, other
investments, financial situation and needs, tax status, objectives, experience, time horizon, liquidity needs,
risk tolerance and anything else the customer discloses. The supplementary material describes three obligations:
reasonable-basis (suitable for at least some investors), customer-specific, and quantitative (a series of trades
must not be excessive taken together; turnover rate, cost-equity ratio and in-and-out trading are indicators).
Institutional accounts can be handled differently when the firm reasonably believes the institution evaluates
risk independently and the institution affirms it does. Since June 30, 2020 the rule does not apply to
recommendations covered by Regulation Best Interest (SEC Rule 15l-1).

## What a reviewer checks
- Decide which rule governs: retail recommendations by a broker-dealer fall under Regulation Best Interest;
  Rule 2111 remains for others (for example non-retail customers).
- Profile fields used in a suitability decision must be the ones captured at the time, with their as-of date.
- Excessive-trading checks should compute turnover and cost-equity ratios over the series of recommended trades.

## Cases
- A churning monitor checks each trade alone against the profile. Outcome: quantitative suitability looks at the
  pattern; add turnover and cost-equity metrics over a window.
