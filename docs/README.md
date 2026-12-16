# Documentation

Open Citation Share measures which sources AI answers credit, and how much
evidential weight those citations deserve. Start with the
[project README](../README.md), then use the map below.

## Core design

| Document | What it covers |
|---|---|
| [METHODOLOGY.md](METHODOLOGY.md) | Fixed query panels, repeat sampling, confidence intervals |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Collectors, normalization, scoring, dashboards |
| [DATASET.md](DATASET.md) | Open dataset schema, waves, licensing, opt-out |
| [EEAT-VERIFICATION.md](EEAT-VERIFICATION.md) | Two-stage site + author E-E-A-T, Veracity Weight, Forgery Risk, regional reputation |
| [ATTRIBUTION-STANDARD.md](ATTRIBUTION-STANDARD.md) | Draft attribution and verifiable-authorship standard (RSL-interoperable) |
| [API.md](API.md) | Public API contract: evidence in, score out, versioned, free tier |
| [COMMUNITY-LEARNING.md](COMMUNITY-LEARNING.md) | Auditable recalibration from community labels |
| [METRICS.md](METRICS.md) | Success metrics and guardrails |
| [RISKS.md](RISKS.md) | Risks, ethics, anti-manipulation |
| [ROADMAP.md](ROADMAP.md) | Quarterly plan, Jun 2027 – May 2028 |
| [SCALE.md](SCALE.md) | Scale axes, governance, adoption ladder |
| [MARKET.md](MARKET.md) | Landscape: brand trackers, RSL licensing, research — and the open gap |

## Evidence and audits

| Document | What it covers |
|---|---|
| [CALIBRATION-SIMULATED.md](CALIBRATION-SIMULATED.md) | Simulated calibration rehearsal, labeled as simulation |
| [JUDGE-REVIEW.md](JUDGE-REVIEW.md) | Judge-lens review: gaps fixed, honest risks, out of scope |
| [JUDGE-LOOP.md](JUDGE-LOOP.md) | Judge-loop passes over plan and tool |
| [AUDIT-100.md](AUDIT-100.md) · [AUDIT-200.md](AUDIT-200.md) · [AUDIT-300.md](AUDIT-300.md) | Three 100-check audit loops |
| [AUDIT-FUZZ.md](AUDIT-FUZZ.md) | Fuzz and realistic-case testing |
| [AUDIT-REAL-100.md](AUDIT-REAL-100.md) | 101 realistic cases |
| [AUDIT-LOOP.md](AUDIT-LOOP.md) | Unbounded test–fix–retest loop |
| [AUDIT-LENSES.md](AUDIT-LENSES.md) | Judge / market / big-tech / human-user lenses |

## Honesty contract

Scores measure **verifiability**, never truth, ranking or citation
guarantees. Unknown evidence is excluded and lowers confidence; it is never
scored as absent. Absence from a review platform — or a platform not
operating in the entity's country — is never a penalty. Calibration is
simulated until real labeled samples exist.
