# Audit loop 3 — another 100 checks (16/12/2026)

Third pass: another hundred checks, until the controllable surface is closed.
Executed as 10 new lenses x 10 checks = 100, deliberately different from
AUDIT-100/200. Each check was run against code/docs/examples/schema; fixes
landed with tests. Pre-release audit record. "10/10" here means the controllable
surface (code, docs, examples, schema) — calibration on real labelled
samples still needs real use and is named as a gap, not claimed.

Lenses: (1) renormalization gaming / score ranges, (2) statistics promised
vs delivered, (3) HTML rendered-vs-source evidence, (4) path-token and
multilingual matching, (5) profile-identifier validation, (6) byline/
JSON-LD authorship semantics, (7) evidence provenance and leakage,
(8) reputation input-form consistency, (9) CLI input handling, (10) repo
publish-readiness (licence, schema contract, docs index).

## Errors found and fixed
1. Partial evidence could publish VW 95.3 with only a warning. Now every
   stage publishes `score_range` and VW ships `veracity_weight_range`
   (that example: 50.0–97.5). Unknowns can no longer hide inside a point.
2. Methodology promised Wilson 95% CI; the citations tool did not compute
   it. Now `raw_citation_share_wilson95` in JSON and text output.
3. HTML: hidden (`display:none`/`hidden`/`aria-hidden`) and `<template>`
   links counted as page evidence; `<base href>` was ignored so relative
   links were assumed own-domain; an absolute external `/about` counted
   as identity when no page URL was given. All fixed.
4. HTML path matching was substring: `/aboutxyz`, `/contactless`,
   `/privacyx`, `/correctional-facility` manufactured signals, while real
   PT/DE/IT/NL paths (`/correcoes`, `/errata`, `/expediente`, `/impressum`,
   `/chi-siamo`, `/over-ons`) were missed. Now contiguous path-token
   matching, accent-folded, multilingual.
5. www/apex asymmetry: a page on `www.x.com` linking `x.com/about` lost
   identity. Hosts now compare by registrable domain (also fixes own
   subdomains); private suffixes (`*.github.io`, `*.substack.com`, ...)
   count as distinct publishers and more second-level suffixes
   (`co.jp`, `gov.uk`, ...) are known.
6. Profile links were unvalidated: `linkedin.com/in/` (empty), `/in/a`,
   any 10 characters on orcid.org and any Lattes path granted credentials;
   an own `/author/` page also granted credentials. Now LinkedIn slug,
   ORCID format+checksum, 16-digit Lattes, Google Scholar; author page =
   authorship system only. Trailing-dot hosts (`linkedin.com.`) now match.
7. Bylines: "X", "12345", "Anonymous Author", "Equipe de Redação", an
   email and a URL counted as named author; a nested JSON-LD comment
   author counted as article author; duplicate meta author last-won.
   All fixed (any real meta author counts).
8. Primary sources counted trackers/CDNs/shorteners (Google Analytics,
   bit.ly, jsDelivr) as sources. Excluded as infrastructure.
9. Evidence leakage/provenance: `evidence_url` echoed credentials and
   token query strings; per-signal `assessed_at` was accepted then
   silently dropped (invalid dates too); corroborated signals needed no
   evidence reference; undated/future evidence was silent; high Forgery
   Risk beside a published VW was silent. All fixed/warned.
10. Reputation inconsistency: `{"level":"absent"}` scored sentiment 0
    while bare `"absent"` meant not-present — absence must never penalize
    in any input form. `sector:"employer"` still mixed customer platforms
    into employer sentiment. `not_present` + review_count was accepted.
    Platform keys with hyphens/spaces, sector aliases and native country
    names errored. All fixed.
11. CLI: 5 MB cap was checked after reading the whole file (cap defeated
    by a huge file); UTF-8 BOM JSON was rejected; `--as-of` with
    `--citations` was silently ignored; text output dropped claim topic
    without entity and never showed the assessment date. All fixed.
12. Publish-readiness: LICENSE was a truncated MIT (missing conditions/
    warranty paragraphs) — now full text; schema lacked score/VW ranges,
    per-signal dates and the tool's field aliases (`status`,
    `weights_version` vs dataset `verification_status`,
    `eeat_weights_version` — tool now emits both); README docs table
    missed SCALE/JUDGE-LOOP/AUDIT docs and the Python version; `.gitignore`
    did not cover secrets.

## Verified sound (no change)
- Absence from any review platform / non-operating country never
  penalizes, in every input form now tested; reputation never enters
  Veracity Weight; forged anonymous cluster VW 0, risk 95; strong example
  VW 78.7 (range 78.7–78.7), reputation 87.3 separate.
- Weights sum 100/stage; bounded scores; no truth/ranking/citation
  guarantee anywhere; MIT + CC BY 4.0 consistent.

## Open gaps (honest, need real use — text cannot close them)
- Calibration on labelled real samples + inter-rater agreement; the 0.50
  confidence gate and all weights remain asserted until then. Ranges make
  the uncertainty visible; they do not calibrate it.
- HTML extraction is still single-page, declared-level: no rendered-DOM,
  no CSS-file hidden detection, no canonical/base beyond first `<base>`,
  no author-page content reading. Corroboration remains a human/evidence
  step, never scraping.
- Reputation registry is a starting map, not exhaustive availability;
  review volume/recency is warning-only without platform data.

Tests after loop: 59 green (`python3 -m unittest discover -s tests`).
Pre-release audit record.
