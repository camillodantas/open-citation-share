# Open Citation Share

**Who AI answers credit, measured publicly.**

An open measurement layer that shows which sources AI answers cite — so small publishers can prove value, negotiate payment, and stop being invisible.

> AI answers mediate discovery, yet cited sources cannot see how often they are credited, compared with whom, or what that credit is worth. Citability today is weak and manipulable: when many sites repeat false information, AI systems can believe and cite it. Open Citation Share is building the missing public evidence layer: today this repository publishes the methodology and a working E-E-A-T checker prototype; open dashboards and the first dataset are fellowship-year deliverables (see Status and `docs/ROADMAP.md`). Its two verification stages are — **Site E-E-A-T** and **Author E-E-A-T** (real author, public study/work track record) — combined into a published **Veracity Weight**, a separate **Forgery Risk** pattern score, and a separate **External Reputation** degree (regional review-platform sentiment — Reclame Aqui in Brazil, BBB/Yelp in North America, Trusted Shops in DACH, Trustpilot/Google globally, TripAdvisor/G2/Glassdoor by sector — never mixed into factual veracity, and absence from a platform, or a platform not operating in the entity's country, is never a penalty), so repetition of a false claim stops looking like consensus.

**Try the checker (paste text or a URL; pasted text never leaves your browser):**
https://camillodantas.github.io/open-citation-share/

## Why this exists

- Liu et al. (Fudan University, 2026) found that 8 of 10 AI-search platforms cited a fabricated concept within seven days; in a single commercial case, a US$14 purchase produced 13 public posts and one platform cited the planted content within one hour — a single case, not a success rate. Primary source: [*From Public Posts to AI-Search Citations: Measuring the Fragility of AI Search*, arXiv:2610.11932](https://arxiv.org/abs/2610.11932).
- Seo et al.'s CITETRACE preprint (2026; 761,495 evaluable citation pairs) found 30.6% of citations distort their sources and 27.1% originate from domain-inappropriate sources. Primary source: [*Verified Misguidance: Measuring Structural Citation Failures in Search-Augmented LLMs*, arXiv:2605.28565](https://arxiv.org/abs/2605.28565v1).
- Small and independent publishers — starting in Brazil and Latin America — have no public way to prove how often AI answers use their work, or how rarely they are credited.

## Try the prototype

Python 3.9+, zero dependencies, no network.

```bash
python3 tools/eeat_checker.py --evidence examples/eeat-evidence.example.json --format text
python3 tools/eeat_checker.py --evidence examples/forged-cluster.example.json --format text
python3 tools/eeat_checker.py --citations examples/citations.example.json
python3 -m unittest discover -s tests
python3 tools/api_server.py --port 8765  # optional: local API prototype
```

Sample output (strong example): Site E-E-A-T 75.0/100, Author E-E-A-T 82.5/100, Veracity Weight 78.7/100, Forgery Risk low, External Reputation 87.3/100 excellent (separate degree) — plus a prioritized "what to fix first" list. Partial evidence also publishes a Veracity Weight range (unknowns resolving absent vs corroborated), and citation share ships with a Wilson 95% interval. The forged-cluster example scores Veracity Weight 0.0 with Forgery Risk high (95/100): repetition without verifiable authorship earns no weight.

## What this repository contains

| Path | Contents |
|---|---|
| `docs/ARCHITECTURE.md` | System design: collectors, normalization, scoring, dashboards |
| `docs/METHODOLOGY.md` | Fixed query sets, repeat sampling, confidence intervals |
| `docs/DATASET.md` | Open dataset schema, waves, licensing |
| `docs/ATTRIBUTION-STANDARD.md` | Draft attribution + verifiable-authorship standard |
| `docs/EEAT-VERIFICATION.md` | Two-stage site+author E-E-A-T, Veracity Weight, Forgery Risk |
| `docs/index.html` | Browser checker (GitHub Pages), same weights |
| `tools/eeat_checker.py` | Working local prototype of the verification scoring |
| `docs/ROADMAP.md` | Quarterly plan, Jun 2027 – May 2028 |
| `docs/METRICS.md` | Success metrics and guardrails |
| `docs/RISKS.md` | Risks, ethics, anti-manipulation |
| `data/schema.json` | Machine-readable citation record schema |
| `docs/SCALE.md` | Scale axes, governance, adoption ladder |
| `docs/API.md` · `tools/api_server.py` | Local API prototype: evidence-in, score-out, versioned; hosted free tier is planned, not live yet |
| `docs/COMMUNITY-LEARNING.md` | Auditable recalibration from community labels, cost shape |
| `docs/MARKET.md` | Landscape: brand trackers, RSL licensing, research — and our gap |
| `docs/JUDGE-REVIEW.md` | Judge-lens review: gaps fixed, honest risks, out of scope |
| `docs/JUDGE-LOOP.md` | Judge-loop passes over plan and tool |
| `docs/AUDIT-100.md` · `docs/AUDIT-200.md` · `docs/AUDIT-300.md` | Three 100-check audit loops, errors found and fixed |
| `docs/AUDIT-FUZZ.md` · `docs/AUDIT-REAL-100.md` · `docs/AUDIT-LOOP.md` · `docs/AUDIT-LENSES.md` | Fuzz, realistic-case, unbounded-loop and multi-lens audits |
| `docs/CALIBRATION-SIMULATED.md` · `tools/simulated_calibration.py` | Simulated calibration rehearsal, labeled as simulation |
| `examples/` | Sample records and a worked mini-report |
| `tests/` | 107 unit tests: `python3 -m unittest discover -s tests` |

## Evidence so far

- Public benchmark (Dec 2026): 6.1 million impressions, 61.0 thousand clicks; AI Overview CTR 1.00% vs 7.34% organic, open data — https://benchmark.camillodantas.com.br/en/
- Method in daily use with 50+ publishers; author of *SEO para Inteligências Artificiais* (2025); 3,000+ students, 300+ courses; 1,000+ WordPress plugins over 25+ years in web and technical SEO.

## Principles

1. **Open by default.** Code, data, methodology and guides are public and replicable in any language community without a vendor contract.
2. **Independent.** This work does not use employer or client data.
3. **Evidence, not claims.** Published citation measurements ship with query set, sample size, date and confidence interval; checker scores ship with confidence and an evidence checklist.
4. **No manipulation.** We measure citation; we never fabricate consensus, seed false claims, or sell visibility.
5. **Portuguese and English first** by design, for global replication. The current checker and documentation are in English (the checker also reads Portuguese page signals); Portuguese guides are a fellowship-year deliverable.

## Status

Working prototype / public benchmark — **the browser checker is hosted on GitHub Pages; the citation-measurement platform, hosted API and first open dataset are not live yet, and calibration is simulated until real labeled samples exist** (see `docs/CALIBRATION-SIMULATED.md`). Scores measure verifiability, never truth, ranking or citation guarantees. Fellowship-year plan: platform v1, first open dataset, pilot publishers in Brazil/Latin America, dashboards, editorial guides, licensing evidence toolkit, attribution standard v1.0. See `docs/ROADMAP.md`.

## Documentation

Full map: [docs/README.md](docs/README.md) — methodology, architecture,
dataset, E-E-A-T verification, attribution standard, API, community
learning, metrics, risks, roadmap, scale, market and audit records.

## Development

```bash
python3 -m compileall -q tools tests
python3 -m unittest discover -s tests -v   # 107 tests, Python 3.9+
```

CI (`.github/workflows/tests.yml`) runs compile, the full suite and example
smoke tests on Python 3.9, 3.11, 3.12 and 3.13. Zero runtime dependencies;
the API prototype makes no network calls and never fetches submitted
URLs. The browser checker fetches a pasted URL through a free public
reader proxy (r.jina.ai, falling back to AllOrigins), so that proxy sees
the URL checked; pasted text is scored locally and never sent anywhere.

## References

1. Liu, Q., Hong, G., Zhang, X., Chen, P., Li, Y. & Yang, M. (Fudan University, 2026). *From Public Posts to AI-Search Citations: Measuring the Fragility of AI Search.* arXiv:2610.11932. https://arxiv.org/abs/2610.11932
2. Seo, Y., Jeong, W., Kim, E., Jang, H. & Lee, D. (2026). *Verified Misguidance: Measuring Structural Citation Failures in Search-Augmented LLMs* (CITETRACE). arXiv:2605.28565. https://arxiv.org/abs/2605.28565v1
3. Dantas, C. (2026). *AI CTR vs. organic CTR benchmark.* https://benchmark.camillodantas.com.br/en/

## Contributing and support

- [CONTRIBUTING.md](CONTRIBUTING.md) — ground rules and development setup
- [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)
- [SUPPORT.md](SUPPORT.md) — questions, score appeals, commercial contact
- [SECURITY.md](SECURITY.md) — private vulnerability reporting
- [CHANGELOG.md](CHANGELOG.md)

## Citation

If you use this tool or dataset, please cite it using
[CITATION.cff](CITATION.cff):

> Dantas, C. (2026). *Open Citation Share: who AI answers credit, measured
> publicly* (v0.1.0). https://camillodantas.com
## License

Code: [MIT](LICENSE). Datasets and documentation: [CC BY 4.0](LICENSE-DATA.md).

## Author

Camillo Dantas — CEO, Success Makers; SEO-for-AI specialist and author, São Paulo, Brazil. https://camillodantas.com

