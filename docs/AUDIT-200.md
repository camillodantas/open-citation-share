# Audit loop 2 — another 100 checks (16/12/2026)

Second pass: another hundred checks for errors, problems,
gaps, opportunities and things we did not think of." Executed as 10 new
lenses x 10 checks = 100, deliberately different from AUDIT-100. Each check
was run against the code/docs/examples; fixes landed with tests.
Pre-release audit record.

Lenses: (1) adversarial gaming/renormalization, (2) provenance/evidence
preservation, (3) output spoofing/injection, (4) HTML/URL parser security,
(5) reputation category/volume/scale, (6) unknown-weight statistics,
(7) temporal staleness, (8) i18n/regional/sector validation,
(9) CLI/JSON strictness & DoS, (10) schema/docs/API contract.

## Errors found and fixed
1. HTML signals matched substrings anywhere: `evil.example/?u=linkedin.com/in/fake`
   granted credentials, `?next=/about` granted identity, `javascript:` hrefs counted.
   Now parsed host+path only, http/https or relative.
2. Own subdomains counted as external primary sources; `max.com` was excluded
   as "social" (endswith `x.com`). Now registrable-domain + exact/subdomain social match.
3. Generic bylines ("Anonymous") and nameless JSON-LD authors counted as named
   author; `Application/LD+JSON` type case was missed. Both fixed.
4. Entity URL echoed userinfo/query/fragment (credential/token leak) and labels
   could inject fake "Veracity Weight: 100/100" lines into text output.
   URLs sanitized; control/bidi characters stripped from labels.
5. Per-signal evidence was dropped from output (score not auditable/appealable).
   Now preserved; typo keys (`levl`) and level+value conflicts rejected.
6. Reputation: free-form rating scale let 0.5/0.5 = 100%; sector typo silently
   shrank the denominator; nested/flat duplicate platform silently kept one;
   country mismatch silently won; foreign-only evidence manufactured
   confidence 1.0; Glassdoor employer sentiment silently mixed into customer
   reputation; `review_count: 0` scored as a zero rating. All fixed
   (scale in 4/5/10/100, sector/country validation, union denominator,
   employer exclusion unless declared, zero reviews = not assessed).
7. Unknown citation weight was silently treated as zero in Trust-Weighted
   Share. Now an interval (lower/upper bound) + weight coverage.
8. Half-assessed strong signals published VW 95.3 with no flag. Now
   partial-evidence warning (<0.75 confidence) + `veracity_confidence`;
   topical match without claim_topic and missing entity also warn.
9. CLI: duplicate JSON keys silently last-won, NaN/Infinity accepted by the
   parser, `--url` ignored without `--html`, citations typo keys ignored and
   `--format text` ignored, no input size cap. All fixed (5 MB cap).
10. Invalid country codes (`XX`) silently treated as global-only. Now valid
    ISO alpha-2 required (closes an AUDIT-100 open gap). Schema/dataset docs
    lacked external_reputation, warnings, assessed_at, evidence fields. Synced.

## Opportunities added
- `assessed_at` + `--as-of` staleness warning (>180 days): temporal decay is
  now enforceable, not just documented.
- Low review-volume warning (<10 reviews) beside reputation score.
- Poor-reputation recommendation now ranks by its value, not after unknowns.
- Citations `--format text` with interval + coverage for publisher reports.

## Verified sound (no change)
- Absence from any review platform / non-operating country never penalizes;
  reputation never enters Veracity Weight; forged anonymous cluster VW 0,
  risk 95; strong example VW 78.7, reputation 87.3 separate.
- Weights sum 100/stage; bounded scores (property test); no truth/ranking/
  citation guarantee anywhere; MIT + CC BY 4.0 consistent.

## Open gaps (honest, need real use — text cannot close them)
- Calibration on labelled real samples + inter-rater agreement; weight
  sensitivity per wave. Renormalization still lets a half-assessed entity
  publish a high VW — now flagged, but the 0.50 confidence gate itself
  should be calibrated, not asserted.
- Review-volume/recency weighting of reputation is warning-only; a
  volume-aware confidence needs platform data we do not scrape.
- HTML extraction remains declared-level, single-page, no hidden-element
  detection (display:none links still count as declared).

Tests after loop: 45 green (`python3 -m unittest discover -s tests`).
Pre-release audit record.
