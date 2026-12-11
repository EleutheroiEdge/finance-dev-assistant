---
{
 "id": "us.ica.diversification-5b1",
 "title": "Diversified management company test (section 5(b)(1))",
 "kind": "statute",
 "authority_rank": 1,
 "authority": "US Congress",
 "citation": "15 U.S.C. 80a-5(b)(1), (c)",
 "sources": [
  {
   "title": "15 U.S.C. 80a-5 (Investment Company Act of 1940, section 5)",
   "url": "https://www.law.cornell.edu/uscode/text/15/80a-5",
   "retrieved": "2026-12-10"
  }
 ],
 "jurisdiction": "US-federal",
 "topics": [
  "funds",
  "diversification",
  "concentration"
 ],
 "triggers": {
  "keywords": [
   "diversification",
   "diversified company",
   "5% of total assets",
   "10% of voting securities",
   "non-diversified"
  ],
  "paths": [],
  "identifiers": [
   "is_diversified",
   "diversification_test",
   "issuer_weight",
   "issuer_limit",
   "voting_securities_pct"
  ]
 },
 "effective": {
  "from": "1940-08-22",
  "until": null
 },
 "review_by": "2027-12-10",
 "status": "verified",
 "verified": {
  "against": "US Code text via the LII mirror as of 2026-12-10",
  "on": "2026-12-10"
 },
 "related": [
  "us.statute.investment-company-act-1940",
  "us.case.funds.diversification-drift"
 ],
 "supersedes": [],
 "superseded_by": null
}
---
## In short
A management company is diversified if at least 75% of the value of its total assets is in cash and cash items
(including receivables), Government securities, securities of other investment companies, and other securities
where holdings of any one issuer are limited to no more than 5% of the fund's total assets and no more than 10% of
the issuer's outstanding voting securities. The other 25% is unconstrained by this test. Any other management
company is non-diversified. Under section 5(c), a registered diversified company does not lose that status
because of a later change in market values; it does lose it if the gap exists immediately after an acquisition
and results wholly or partly from that acquisition.

## What a reviewer checks
- The test is on total assets (not net assets), and the 5% and 10% limits apply per issuer within the 75%
  bucket; aggregate all share classes and instruments of the same issuer correctly.
- Government securities, cash items and investment-company shares are excluded from the per-issuer limits.
- Compliance checks must run pre-trade: a purchase that causes or worsens a breach is the violation; passive
  drift from price moves is not.
- The 10% voting-securities limit needs the issuer's outstanding voting shares as data, with an as-of date.

## Cases
- A pre-trade check evaluates diversification on net assets and only after the trade settles. Outcome: use total
  assets and test before the acquisition, since section 5(c) turns on whether the acquisition caused the gap.
