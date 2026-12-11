---
{
 "id": "us.case.trading.early-exercise-ex-dividend",
 "title": "Case: early assignment of a short call before an ex-dividend date",
 "kind": "case",
 "authority_rank": 6,
 "authority": "Worked example",
 "citation": "FINRA investor guidance on assignment; Cboe guidance on dividends",
 "sources": [
  {
   "title": "Cboe Insights: Don't Get Stuck Paying the Dividend on Your Short Trade",
   "url": "https://www.cboe.com/insights/posts/dont-get-stuck-paying-the-dividend-on-your-short-trade",
   "retrieved": "2026-12-10"
  },
  {
   "title": "FINRA Investor Insights: Trading Options: Understanding Assignment",
   "url": "https://www.finra.org/investors/insights/trading-options-understanding-assignment",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "options",
  "assignment",
  "dividends",
  "worked-case"
 ],
 "triggers": {
  "keywords": [
   "early exercise",
   "early assignment",
   "ex-dividend",
   "short call",
   "covered call",
   "time value"
  ],
  "paths": [],
  "identifiers": [
   "early_assignment",
   "assignment_risk",
   "ex_dividend_date",
   "time_value",
   "short_call"
  ]
 },
 "effective": {
  "from": "2008-01-24",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "Checked against the sources listed on 2026-12-10",
  "on": "2026-12-10"
 },
 "related": [
  "us.options.exercise-assignment"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
Synthetic facts: an account is short one American-style call, strike $40, on a stock trading at $50, three weeks
before expiration. The stock goes ex-dividend tomorrow with a $1.00 dividend, and the call trades at $10.20 (time
value $0.20).

## What a reviewer checks
- Risk logic must flag in-the-money short American-style calls where the coming dividend exceeds the call's
  remaining time value before the ex-dividend date.
- Assignment can occur on any trading day; the system must handle an assignment arriving before expiration.

## Cases
Correct outcome: early exercise by the holder before the ex-dividend date is likely, because the dividend ($1.00)
exceeds the time value ($0.20). If assigned, the writer delivers 100 shares at $40 and does not receive the
dividend; a covered writer loses the shares and the dividend, an uncovered writer ends up short the stock. The
tool should warn before the ex-date and offer the closing or rolling decision; European-style options do not carry
this early-exercise risk.
Rests on: FINRA investor guidance on assignment; Cboe guidance on dividends and early exercise.
