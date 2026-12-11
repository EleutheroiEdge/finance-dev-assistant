---
{
 "id": "us.sec.exchange-act.rule-17a-3",
 "title": "Rule 17a-3: records broker-dealers must make",
 "kind": "regulation",
 "authority_rank": 2,
 "authority": "SEC",
 "citation": "17 CFR 240.17a-3",
 "sources": [
  {
   "title": "eCFR 17 CFR 240.17a-3",
   "url": "https://www.ecfr.gov/current/title-17/section-240.17a-3",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "books-and-records",
  "broker-dealers",
  "orders"
 ],
 "triggers": {
  "keywords": [
   "order ticket",
   "order memorandum",
   "blotter",
   "time of entry",
   "time of execution",
   "account record",
   "17a-3"
  ],
  "paths": [],
  "identifiers": [
   "order_ticket",
   "order_memo",
   "time_of_entry",
   "time_of_receipt",
   "execution_time",
   "blotter"
  ]
 },
 "effective": {
  "from": "1948-12-22",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "eCFR as of 2026-12-10 (not an official legal edition)",
  "on": "2026-12-10"
 },
 "related": [
  "us.sec.exchange-act.rule-17a-4",
  "us.finra.4512-customer-account-information"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
Rule 17a-3 lists the records a broker-dealer must create, including:
- (a)(1) blotters of all purchases and sales, receipts and deliveries, with account, security, quantity, unit and
  aggregate price, trade date and counterparty;
- (a)(2) and (a)(3) general and customer ledgers;
- (a)(5) securities position records;
- (a)(6) a memorandum of each brokerage order, executed or not, showing the order's terms and any change or
  cancellation, the account, the time the order was received, the time of entry, the execution price, the
  responsible associated person, who entered or accepted it (or that the customer entered it electronically),
  the time of execution or cancellation to the extent feasible, and whether it was discretionary;
- (a)(7) a memorandum of the firm's own purchases and sales;
- (a)(17) an account record for each natural-person customer (name, tax number, address, phone, date of birth,
  employment, annual income, net worth excluding the primary residence, investment objectives), furnished to the
  customer within 30 days of opening and again at intervals of no more than 36 months.

## What a reviewer checks
- Order objects must capture receipt time, entry time and execution or cancellation time as separate fields, and
  every modification or cancellation, not only the final state.
- Discretionary orders must be flagged as such at creation.
- Account-record refresh logic must track the 36-month cycle and the 30-day updates after a change of name,
  address or investment objective.
- Updates must append history rather than overwrite it.

## Cases
- An order-management change stores only the last version of an order and one timestamp. Outcome: it cannot
  produce the (a)(6) memorandum (received, entered, executed or cancelled, and modifications); keep an
  append-only order history.
