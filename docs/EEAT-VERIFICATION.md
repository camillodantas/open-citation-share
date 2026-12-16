# Two-stage E-E-A-T verification: site + author

Design addition (2026-12-16): citation alone is not enough. A cited claim
gets **two further verification stages** before it carries weight:

1. **Site E-E-A-T** — is the publishing site accountable?
2. **Author E-E-A-T** — is a real, identifiable author behind the claim, with
   public evidence of study/work experience in the topic (e.g. LinkedIn,
   institutional page, ORCID, Lattes, publisher author page)?

The output is a **Veracity Weight** (how much evidential weight a citation
deserves) and a separate **Forgery Risk** signal (how strongly the pattern
resembles fabricated consensus). Neither is a truth certificate. They are
transparent, reproducible indicators with published weights, evidence links,
confidence and an appeal/correction path.

## Why two stages

- A strong site can publish a weak/anonymous piece.
- A strong author can be impersonated by a forged site.
- Repetition across many weak sites can make AI systems believe a false claim
  ([Liu et al., Fudan University, arXiv:2610.11932](https://arxiv.org/abs/2610.11932):
  in a single commercial case, US$14 produced 13 posts and one platform cited
  the planted content within one hour). Counting citations
  without weighting them rewards the forgery.
- Google/AI systems today largely count and rank sources; they do not publish
  an auditable site+author veracity weight per citation. That is the gap.

## Evidence levels (every signal)

| Level | Meaning | Value |
|---|---|---:|
| Corroborated | Independent/public third-party evidence (institution, registry, reputable profile with history) | 1.0 |
| Declared | Self-declared on the site/profile, not independently checked | 0.5 |
| Absent | Looked for, not found | 0.0 |
| Unknown | Not assessed / not assessable | excluded, lowers confidence |

Unknown is never scored as false. Missing evidence lowers **confidence**,
not automatically the score. This protects new/small/non-English publishers.

## Stage 1 — Site E-E-A-T (0–100)

| Signal | Weight | What counts |
|---|---:|---|
| Identity & transparency (about, legal entity, ownership, contact) | 15 | Named organization, reachable contact, ownership disclosed |
| Editorial policy & corrections | 15 | Public policy, corrections log, update timestamps |
| Primary, citable sources | 20 | Claims link to primary sources in context, not only to other summaries |
| Topical consistency & history | 10 | Sustained coverage of the topic over time (not domain age alone) |
| Authorship system | 15 | Bylines, author pages, structured data, responsible editor |
| Security, compliance & UX | 10 | HTTPS, privacy/ads disclosure, no deceptive patterns, accessible page |
| External corroboration | 15 | Independent reputable references to the site/entity |

## Stage 2 — Author E-E-A-T (0–100)

Author may be a person, or an organization with a named responsible editor
(government, university, newsroom). Anonymous = absent, not unknown, when a
byline was looked for and none exists.

| Signal | Weight | What counts |
|---|---:|---|
| Verifiable identity | 20 | Real named person/entity, consistent across public profiles |
| Credentials corroborated | 25 | Study/work history corroborated in public: LinkedIn with history, institutional page, ORCID, Lattes, registry |
| Topical experience match | 20 | Experience is in the claim's topic, not generic fame |
| Publication history | 15 | Consistent body of work on the topic over time |
| External recognition | 10 | Institution affiliation, citations, teaching, talks, awards |
| Transparency | 10 | Conflicts disclosed, corrections owned, contactable |

LinkedIn is an **example** of a public track record, never a requirement and
never scraped against terms. Any equivalent public evidence counts; no single
platform is the standard. A newly created profile with no history is declared
(0.5) at best, not corroborated.

## Combined measures

- **Site score** and **Author score**: weighted mean of assessed signals,
  renormalized over assessed weight. **Confidence** = assessed weight / 100.
- **Veracity Weight** `VW = sqrt(Site × Author)` (geometric mean). The weak
  stage drags the result: a forged site cannot borrow a real author's weight,
  and a strong site cannot launder an anonymous claim. Reported only when
  both stages have confidence ≥ 0.50; otherwise `insufficient_evidence`.
- **Trust-Weighted Citation Share** = Σ(VW/100 per citation) / sampled answers.
  Published next to raw Citation Share, never instead of it. Unknown weight is
  not zero weight: the tool reports an interval (lower bound counting unknown
  as 0, upper bound counting it as 100) plus weight coverage.
- **Risk-flagged share** = citations in the high forgery-risk band / sampled.
- **Risk-Adjusted Weight** = VW × (1 − forgery_score/100), a separate field
  published when VW is published and forgery confidence ≥ 0.5. Added after
  the simulated calibration rehearsal (2026-12-16,
  `docs/CALIBRATION-SIMULATED.md` — simulation, not validation): a
  declared-everything SEO farm scores VW 50.0, indistinguishable from a
  small expert blog on VW alone; the risk discount separates them
  (50.0 → 7.9). The audit warning fires from the elevated forgery band
  (≥50) beside any published VW. VW itself is unchanged.

## External Reputation (0–100, separate degree — sentiment, not veracity)

Review-platform sentiment is reported as its **own degree**, never mixed
into Site/Author E-E-A-T or the Veracity Weight: a well-liked company can
publish a false claim, and an unknown company can publish a true one.
Reputation answers "do customers trust this organization?", veracity answers
"is this claim's source accountable and checkable?" — different questions,
different numbers, published side by side.

Reputation platforms are **regional** — there is no single worldwide
"Reclame Aqui". The applicable set is computed from the entity's country
(ISO alpha-2) plus an optional sector; confidence is assessed weight /
applicable weight. A platform that does not operate in that country is
not-applicable, exactly like absence: excluded, never a penalty. A US
entity is never "missing" Reclame Aqui; a Brazilian entity is never
"missing" BBB.

| Scope | Platforms (registry in `tools/eeat_checker.py`) | Typical scale |
|---|---|---|
| Global anchors | Google Business Profile (40), Trustpilot (25) | 5 |
| Brazil | Reclame Aqui (35), Consumidor.gov.br (20) | 10 / resolution |
| US / Canada | BBB (35), Yelp (25) | grade / 5 |
| Europe | Trusted Shops (DE/AT/CH/FR/ES/IT/NL/PL), eKomi, ProvenExpert (DACH), Avis Vérifiés (FR/ES/IT), Feefo & REVIEWS.io (GB/IE), Klantenvertellen (NL/BE) | 5 (10 NL) |
| Asia-Pacific / Africa | ProductReview.com.au (AU), MouthShut (IN), HelloPeter (ZA, 35) | 5 |
| Sector only* | TripAdvisor (travel), G2/Capterra (software), Glassdoor (employer sentiment), Healthgrades (US healthcare), app stores (apps), Angi/HomeStars (home services) | 5 |

\* Sector platforms enter the confidence denominator only when that sector
is declared or the platform was actually assessed — a magazine is not
"missing" TripAdvisor, and Glassdoor employer sentiment is never silently
mixed with customer sentiment. Weights in parentheses are relative evidence
weights, renormalized over assessed platforms. The registry is a starting
map, not an exhaustive availability claim; new regional platforms are added
by registry entry + changelog, with the same absence rule. Evidence from
another region (e.g. a Brazilian company with a BBB page for its US
operation) still counts — evidence is evidence, no mismatch penalty.

Input: `{"country": "US", "platforms": {"bbb": {"rating": 4, "scale": 5},
"yelp": {"rating": 4.5, "scale": 5}}}` — country names ("Brasil", "USA")
and platform aliases ("google", "reclameaqui") are accepted. No country =
legacy three-bucket set (Google 40 / Reclame Aqui 35 / other 25), unchanged.

Rules (2026-12-16):

- **Absence never penalizes.** Not being on Reclame Aqui, BBB, Yelp,
  Trustpilot, Google Business Profile or any review platform — or the
  platform not operating in the entity's country — is `unknown`/
  not-applicable: excluded from the reputation
  score, lowering only reputation **confidence** (assessed weight /
  applicable weight for that country+sector).
  It never lowers Site/Author scores, the Veracity Weight, or appears as a
  "what to fix" defect. A small/new/regional publisher is not worse for
  having no review profile.
- Presence with a poor rating is real evidence and scores low — that is
  sentiment evidence, still separate from factual veracity.
- Score is renormalized over assessed platforms only; no platform assessed
  → `not_assessed`, score `null`, confidence 0.
- Bands: 0–39 poor · 40–59 mixed · 60–79 good · 80–100 excellent.
- Ratings are public evidence with URL + date; no scraping against terms,
  no fake-review detection claims, appeal/correction path applies.

## Forgery Risk (0–100, separate from VW)

Pattern signals, each 0–1: repetition cluster of the same claim; near-identical
claim text across domains; temporal burst (many pages at once); low-authority
domain network; no primary source anywhere in the cluster; anonymous
authorship across the cluster; newly-created domains in the cluster;
contradiction with primary sources.

Weights: repetition 20, identical text 15, burst 15, low-authority network 15,
no primary source 15, anonymous cluster 10, new-domain cluster 5,
contradiction 5 (total 100, renormalized over assessed signals).

Bands: 0–24 low · 25–49 mixed · 50–74 elevated · 75–100 high.
A high band means "pattern resembles fabricated consensus — audit before
trusting", never a public accusation against a named publisher without human
review and right of reply.

## Worked intuition

- Established magazine + named specialist author with corroborated history:
  Site 85, Author 90 → VW ≈ 87. Citation carries near-full weight.
- Anonymous blog repeating a claim, no sources: Site 20, Author 0 → VW 0.
  Citation is counted in raw share, contributes ~0 to weighted share.
- Fifty new anonymous sites repeating one claim in a day: each VW ≈ 0 and
  Forgery Risk high. Repetition stops looking like consensus.

## Calibration & fairness (what must not be forgotten)

- **Claim-level, not only page-level:** the same author/site can be strong on
  one topic and weak on another; topical-match signals are per claim topic.
- **Temporal decay:** re-verify each wave; profiles, ownership and policies
  change; hacked/expired domains lose corroboration.
- **Fake-author attacks:** AI personas, bought profiles, impersonation —
  corroboration requires history + cross-profile consistency, not one link.
- **Bias audit:** new, small, regional and non-English publishers must not be
  structurally zeroed; unknown ≠ absent, confidence is published, and score
  distributions are audited by publisher type/language each wave.
- **Validation:** weights are versioned (`eeat-weights/v1`); calibrate against
  labeled samples (distortion audits, known fabricated-consensus cases),
  report inter-rater agreement, sensitivity to weight changes, and
  precision/recall of the high-risk band. No weight change without changelog.
- **Privacy/LGPD:** public professional evidence only; no private personal
  data; opt-out/correction channel; evidence URLs stored, not profile scraping.
- **Explainability:** every score ships with per-signal evidence and level, so
  a publisher can see exactly what to fix — that fix list is a product feature.
- **No guarantees:** VW predicts verifiability, not ranking, citation or truth.

## Prototype

`tools/eeat_checker.py` implements this specification locally: evidence-JSON
scoring, conservative HTML signal extraction (declared level only), forgery
risk, and trust-weighted citation share. See `examples/`.


## Audit-200 hardening (16/12/2026, second 100 checks)

- **Partial evidence is flagged, not hidden:** a Veracity Weight published at
  confidence < 0.75 in either stage carries a warning; topical match assessed
  without a `claim_topic`, a missing entity, low review volume (<10) and
  evidence older than 180 days (vs `--as-of`) also warn. `assessed_at` (ISO
  date) is recorded per assessment.
- **Evidence is preserved:** per-signal `evidence`/`evidence_url` ships in the
  output, so every score is auditable and appealable. Unknown/typo keys in
  signal or reputation objects are rejected, never silently dropped;
  conflicting level+value or rating+level is rejected.
- **Reputation guards:** rating scale must be 4/5/10/100 (a free-form scale
  would let any rating become 100%); `review_count: 0` is not assessed, never
  a zero rating; unknown sector and conflicting country/sector are rejected;
  country must be a valid ISO alpha-2 code. Employer sentiment (Glassdoor)
  is excluded from customer reputation unless `sector: "employer"` is
  declared. Confidence denominator is applicable ∪ assessed platforms, so
  foreign evidence counts but cannot manufacture confidence 1.0 alone.
  A rating without a scale uses the platform's typical scale (Reclame
  Aqui 10, Google 5); BBB letter grades are accepted as `grade` (A+..F)
  via a documented approximate map in the tool. Consumidor.gov.br
  resolution indexes default to their real 0-100 scale.
- **HTML extraction matches parsed host+path only:** query strings,
  `javascript:`/`data:` hrefs and look-alike hosts cannot manufacture
  identity, credentials or primary sources; own subdomains are not external
  sources; generic bylines ("Anonymous", "Admin", "By Staff", "Equipe Editorial"), CSS-hidden links (hidden/sr-only classes, visibility/font-size/color/clip/offscreen tricks) and nameless JSON-LD
  authors do not count. Entity URLs are sanitized (no userinfo/query/fragment)
  and labels are stripped of control/bidi characters so output cannot be
  spoofed with fake score lines.
- **CLI strictness:** duplicate JSON keys and NaN/Infinity constants are
  rejected, input is capped at 5 MB, `--url` requires `--html`, citations
  files reject unknown keys and support `--format text`.

## Audit-300 hardening (16/12/2026, third 100 checks)

- **Score ranges, not just points:** every stage publishes `score_range`
  (unknowns resolving absent vs corroborated) and a published Veracity
  Weight ships `veracity_weight_range` — a half-assessed 95.3 now visibly
  reads as a 50.0–97.5 range. Citation share ships its Wilson 95% interval.
- **HTML extraction is token-based and rendered-only:** path phrases match
  contiguous tokens (`/about-us` yes, `/aboutxyz`/`/contactless` no),
  PT/ES/DE/FR/IT/NL identity/corrections/privacy paths count, hidden and
  `<template>` links do not, `<base href>` re-targets relative links, and
  an absolute link with no page URL is not provably the site's own.
  www/apex are the same site. An author-page link proves an authorship
  system, not credentials — credentials need a validated external profile
  (LinkedIn slug, ORCID with checksum, 16-digit Lattes, Google Scholar).
  Trackers/CDNs/shorteners are not primary sources; private-suffix
  publishers (`*.github.io`, `*.substack.com`, ...) are distinct sources.
  Generic bylines ("Anonymous Author", "Equipe de Redação", "X", an email
  or a URL) are not a named author; a nested comment/review author in
  JSON-LD is not the article author.
- **Evidence hygiene:** `evidence_url` is sanitized (credentials/query/
  fragment stripped, dangerous schemes rejected), per-signal
  `assessed_at` is validated and preserved, corroborated signals without
  an evidence reference warn, undated/future evidence warns, and high
  Forgery Risk beside a published Veracity Weight warns to audit first.
- **Reputation consistency:** `{"level": "absent"}` means not-present
  (excluded), exactly like the bare string — absence is never a zero
  sentiment score in any input form. `sector: "employer"` assesses employer
  sentiment only (customer platforms excluded, and vice versa). Platform
  keys, sector aliases (hospitality/saas/health) and native country names
  (Deutschland, España, ...) normalize instead of erroring or shrinking
  the denominator.
- **CLI:** input is read with a hard byte cap (not checked after reading
  whole), UTF-8 BOM files are accepted, `--as-of` with `--citations` is
  rejected instead of silently ignored.

## Audit-loop hardening (16/12/2026, unlimited loop)

- Scores below 0.50 confidence are labelled **provisional** (stage scores
  and External Reputation); partial reputation coverage warns.
- Reputation contradictions are rejected (`not_present`/`absent` carrying
  a rating or grade); letter grades are a BBB-only scale; the legacy
  `review_platforms` bucket cannot combine with named platforms.
  Consumidor.gov.br defaults to its 0–100 scale.
- HTML extraction: archive paths (`/category/about`, `/2026/01/about`)
  do not prove identity; `<noscript>` and opacity/scale/zero-size hidden
  links do not count; search/marketplace/Wikipedia links are not primary
  sources; JSON-LD authors count only on article-like typed nodes;
  AI/generic bylines ("ChatGPT", "Equipe do G1") are not a named author.
- Detail: `docs/AUDIT-LOOP.md`.
