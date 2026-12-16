# Market & landscape — where this sits, honestly

Checked Dec 2026 (vendor pricing pages via independent roundups; prices move monthly).

## The crowded basic layer: brand AI-visibility trackers

Profound, Peec AI, Otterly.AI, Scrunch, Semrush/Ahrefs add-ons and peers sell
the same basic job to marketing teams: run prompts, report brand visibility,
position, sentiment and cited domains. Entry prices roughly US$29–99/month,
advanced tiers to ~US$495/month; enterprise quote-only. Closed data, closed
methodology, optimized for "win AI search" — i.e., for the brand being cited,
not for the publisher being used or the reader being misled.

**Building another one of these would be basic, late and unfundable as
public-interest work.** That is explicitly not this project.

## The licensing layer already exists — interoperate, don't reinvent

Really Simple Licensing (RSL 1.0, Dec 2025; Internet Licensing Collective
commercial from Nov 2026, first licensee Yahoo Scout, 3,000+ participating
brands by its count) lets publishers declare machine-readable AI use terms
(`ai-train`, `ai-input`, `ai-index`, `search`) and payment types including
`attribution` and pay-per-use. Cloudflare Content Signals / Pay Per Crawl
cover adjacent ground. Our attribution standard therefore **references and
measures compliance with RSL-style declarations** instead of inventing a
competing vocabulary (see `ATTRIBUTION-STANDARD.md`). What RSL cannot do:
prove whether credit actually happened, whether the cited author is real,
or whether repetition is fabricated consensus. That measurement gap is ours.

## The research layer is scientific-citation only

Open benchmarks (CiteME, SemanticCite, SciCiteVal, AuthBench) verify
scientific claim attribution or stylometric authorship. None measures
open-web publisher citation share, verifiable editorial authorship
(site + author E-E-A-T), forgery-pattern risk, or regional reputation —
and none is built for small PT/LatAm publishers.

## Direction verdict

| Layer | Who owns it | Our stance |
|---|---|---|
| Brand visibility tracking | Profound/Peec/Otterly/Scrunch, paid, closed | Do not compete; different user (publisher/reader, not brand marketer) |
| Licensing declaration + royalties | RSL/ILC, Cloudflare | Interoperate; measure whether terms/credit were honored |
| Scientific citation verification | academia, open | Cite and learn; different domain (open web, editorial) |
| **Public citation measurement + verifiable authorship** | **nobody open** | **This project: open dataset, two-stage E-E-A-T, Forgery Risk, PT/EN first** |

Aligned with the Mozilla track ("business models for the agentic web"):
attribution precise enough to pay the people behind the source requires
public measurement of who was credited and whether that credit is
trustworthy. Disruption here is not a better dashboard; it is making the
evidence layer a commons before it becomes another closed toll booth.

## Gaps this analysis forced into the plan

1. RSL interoperability in the attribution standard (done, v0.2).
2. Public API so others build on the commons (prototype done, `API.md`).
3. Community recalibration with anti-poisoning (designed, `COMMUNITY-LEARNING.md`).
4. Schema.org/ORCID/Lattes author signals already in the checker; C2PA
   content provenance tracked as a future signal, not a dependency.
5. Sustainability must not recreate the toll booth: open tier free forever,
   commercial services outside the repo cannot alter open scores.
