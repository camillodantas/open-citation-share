# Judge review — Mozilla lens, Dec 2026

Reviewed as a fellowship judge would: fit, public benefit, openness,
feasibility in 12 months solo, independence, risk of harm.

## Verdict

Strong fit for "business models for the agentic web": attribution precise
enough to pay the people behind the source, measured in public, PT/LatAm
first, by a practitioner with 50+ publishers in daily use. The two-stage
site+author verification is the differentiator; repetition without
verifiable authorship earning zero weight is the memorable, defensible claim.

## Gaps found and fixed in this pass

1. **No API** — a commons nobody can call is a PDF. → `tools/api_server.py`
   prototype + `docs/API.md` (stateless, versioned, free tier, no URL fetch).
2. **Attribution standard reinvented licensing** — RSL 1.0/ILC already exist.
   → standard v0.2 interoperates and measures compliance instead.
3. **"Self-learning" undefined** — silent weight drift would kill trust.
   → `docs/COMMUNITY-LEARNING.md`: opt-in labels, two raters, RFC-versioned
   weights, anti-poisoning, cost shape, ≥200 real labels gate.
4. **Scope creep** — dashboards+standard+toolkit+workshops+API+learning in
   12 months solo. → explicit out-of-scope list; API/learning gated by quarter.
5. **Repo hygiene for a scientific release** — no citation/security/changelog.
   → `CITATION.cff`, `SECURITY.md`, `CHANGELOG.md`; audit logs kept as rigor
   evidence but indexed, not front-page.
6. **Market blindness** — brand trackers (Profound/Peec/Otterly) own the basic
   layer. → `docs/MARKET.md`: we are the open publisher-side evidence layer.

## Remaining honest risks (no text fixes these)

- 10 fellowships worldwide; spoken-English cohort participation.
- Calibration needs real labeled samples + real raters; simulation only
  rehearsed the pipeline (and found the risk-adjusted-weight fix).
- AI surfaces change/ToS; sampling cost is the real budget line, capped per wave.
- Forgery-risk labels can harm if misread: pattern indicator, human review,
  right of reply, never a public accusation.

## Out of scope, permanently

Ranking/citation guarantees; content seeding or consensus fabrication;
payment processing/royalty collection (RSL/ILC's job); scraping against ToS;
training models on submitted evidence; selling visibility or score changes.
