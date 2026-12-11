---
{
 "id": "us.sec.funds.derivatives-rule-18f-4",
 "title": "Use of derivatives by funds (Rule 18f-4)",
 "kind": "regulation",
 "authority_rank": 2,
 "authority": "SEC",
 "citation": "17 CFR 270.18f-4",
 "sources": [
  {
   "title": "eCFR 17 CFR 270.18f-4",
   "url": "https://www.ecfr.gov/current/title-17/section-270.18f-4",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "funds",
  "derivatives",
  "leverage",
  "risk"
 ],
 "triggers": {
  "keywords": [
   "derivatives exposure",
   "value at risk",
   "relative var",
   "absolute var",
   "limited derivatives user",
   "designated reference portfolio",
   "18f-4"
  ],
  "paths": [],
  "identifiers": [
   "derivatives_exposure",
   "var_limit",
   "relative_var",
   "absolute_var",
   "designated_reference_portfolio",
   "gross_notional"
  ]
 },
 "effective": {
  "from": "2020-12-21",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "eCFR as of 2026-12-10 (not an official legal edition)",
  "on": "2026-12-10"
 },
 "related": [
  "us.statute.investment-company-act-1940"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
A registered fund may enter derivatives transactions despite the senior-security
limits of section 18 if it meets the rule:
- a written derivatives risk management program run by a derivatives risk manager who is not a portfolio
  manager, with risk guidelines, weekly stress testing and weekly VaR backtesting;
- a leverage limit tested at least once each business day: the relative VaR test (portfolio VaR no more than 200%
  of the VaR of a designated reference portfolio; 250% for a closed-end fund with outstanding preferred stock),
  or, if no suitable reference portfolio exists, the absolute VaR test (VaR no more than 20% of net assets; 25%
  for such closed-end funds). VaR uses a 99% confidence level, a 20-trading-day horizon and at least three years of
  history;
- board oversight and reporting, and Form N-RN filings for certain breaches.
A limited derivatives user, with derivatives exposure of no more than 10% of net assets (excluding certain
currency and interest-rate hedges), needs only written policies to manage derivatives risk. Derivatives exposure
is the sum of gross notional amounts plus short-sale exposure; options may be delta-adjusted and interest-rate
derivatives converted to 10-year bond equivalents. Reverse repos are treated either under the section 18
asset-coverage limits or as derivatives, by the fund's documented choice.

## What a reviewer checks
- Derivatives exposure is gross notional (with the permitted adjustments), not net market value; netting long
  and short positions is allowed only for the specified closed-out positions.
- The VaR model parameters (99%, 20 trading days, three years of data) should be configuration with these
  defaults and checked, not silently changed.
- Breaches lasting more than five business days require board reporting; the code should track their duration.

## Cases
- A risk report computes derivatives exposure as the net market value of swaps (near zero) and labels the fund a
  limited derivatives user. Outcome: exposure is gross notional; the 10% test must use notional amounts.
