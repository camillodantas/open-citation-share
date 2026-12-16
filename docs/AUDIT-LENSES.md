# Multi-lens audit (judge / market / big tech / human user)

Predictive pass, 2026-12-16. Pre-release audit record.

## Big-tech / abuse lens — found and fixed
- API accepted duplicate JSON keys while the CLI rejected them (spoofing
  inconsistency): now strict, plus NaN/Infinity constants rejected.
- Rate limiter kept one bucket per client forever: key-spraying was an
  unbounded-memory DoS. Now capped (10,000 keys, expired pruned, fail
  closed), thread-locked.
- Wrong method returned 404; now 405 with `allow`. Invalid/negative
  Content-Length crashed the handler; now 400. Handler timeout added
  (slow-loris). Unknown keys in citation-share body silently ignored;
  now rejected (typo cannot pass as intent).

## Human-user lens — checked, sound
- Empty evidence returns `insufficient_evidence` with an attribution
  warning, never a fake zero. Deterministic, input never mutated.
- 100k citation weights score in ~0.03s locally.

## Judge lens — honest gaps (not code-fixable)
- Fudan/CITETRACE claims in README now link the primary arXiv sources
  (2610.11932 / 2605.28565), with single-case and preprint caveats inline
  (closed 2026-12-16).
- Calibration remains simulated; weights are asserted until >=200 real
  labeled samples (see COMMUNITY-LEARNING.md gate).

## Market lens — predictive
- Free API tier is the adoption wedge; abuse cost is bounded by rate
  limit + 256 KB body cap + no URL fetching (SSRF impossible by design).
- Commercial layer stays outside the repo and must never alter the open
  score (documented in API.md).
