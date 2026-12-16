# Architecture

## Goal
Measure, reproducibly and in public, which sources AI answers cite — by topic, language, publisher type and time — and whether credited authorship is verifiable.

## Pipeline
1. **Query sets (fixed, versioned).** Curated panels per sector/language; every change is a new version, never silent edits. Each query has intent, locale, expected source types.
2. **Collectors.** Scheduled sampling of AI answer surfaces via official APIs / permitted interfaces only; respect robots, ToS and rate limits. Store raw response, timestamp, model/surface, locale, citations extracted.
3. **Normalization.** Canonicalize cited URLs/domains; classify publisher type (independent, regional news, educator, niche creator, platform, government, other); language detection; dedupe.
4. **Two-stage E-E-A-T verification.** Stage 1 Site E-E-A-T (identity, editorial policy/corrections, primary sources, topical history, authorship system, security/compliance/UX, external corroboration). Stage 2 Author E-E-A-T (verifiable identity, corroborated study/work credentials, topical match, publication history, recognition, transparency). Combined Veracity Weight = sqrt(Site x Author) + separate Forgery Risk pattern score. Spec: `docs/EEAT-VERIFICATION.md`; prototype: `tools/eeat_checker.py`. Descriptive, never a ranking promise.
5. **Scoring.** Citation Share = cited answers / sampled answers per entity, with Wilson confidence intervals; share-of-voice vs peers; distortion flag when answer text contradicts cited source (manual audit sample).
6. **Publication.** Open dashboards (static, cacheable), downloadable CSV/JSON datasets per wave, methodology changelog, reproducibility bundle (query set + code + seed dates).

## Stack (lean, replicable)
- Collectors: Python, scheduled jobs, official APIs first.
- Storage: append-only files (Parquet/CSV) + SQLite for local audit; no lock-in.
- Dashboard: static site (Cloudflare Pages-class hosting), charts from published datasets only.
- Tool for publishers: CLI + simple web checker — enter domain, get citation share vs peer set, authorship checklist.

## Anti-manipulation
- Fixed query sets prevent cherry-picking; repeat sampling exposes volatility.
- Publish negative results and volatility; flag suspected fabricated consensus (many low-authority domains repeating identical claims).
- Never seed content to influence citations. Measurement only.

## Privacy & compliance
- Public web data only; no personal data beyond public author names/bios; opt-out/removal channel for publishers; LGPD/GDPR-aware retention.
