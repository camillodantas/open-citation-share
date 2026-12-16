# Community learning — auditable recalibration, not a black box

Question: can the tool learn from community use over time, and does that
belong in the Mozilla project? **Yes — as governed recalibration of published
weights, never as silent self-modification.** A score that changes itself
without a changelog destroys the trust this project exists to create.

## Design

1. **Opt-in labeled samples.** Publishers/researchers may submit an assessment
   plus a human label (trust 0–3, forgery yes/no, distortion yes/no) with
   consent and provenance. No label is accepted from the assessed entity
   about itself without disclosure; conflicts are recorded, not hidden.
2. **Two independent raters** per sample where possible; inter-rater
   agreement (kappa) published with every calibration report. Disagreement
   is data, not noise to average away silently.
3. **Central store, federated escape hatch.** A small central dataset makes
   calibration comparable; anyone can fork panels/method and publish their
   own wave under the same schema (replication kits, `SCALE.md`). Central
   is a convenience, never a lock-in: full export, CC BY 4.0.
4. **Recalibration by RFC.** Proposed weight changes ship as
   `eeat-weights/vX+1` with: calibration report (precision/recall, bias audit
   by publisher type/language/country), simulated + real sample counts kept
   separate, public comment window, maintainer decision recorded. Old
   versions remain runnable forever; waves cite the version they used.
5. **Anti-poisoning.** Rate limits and provenance per submitter; label
   distribution monitoring (a flood of perfect labels for one cluster is a
   forgery signal, not training data); hold-out set never used for fitting;
   simulated samples are labeled simulation and never mixed into real
   calibration metrics.
6. **Privacy.** Public professional evidence only; no personal data beyond
   public author identity; opt-out/removal honored; LGPD/GDPR-aware
   retention; submitted evidence is not used to train generative models.

## Cost (honest shape, estimates — verified at deployment)

| Piece | Shape | Cost class |
|---|---|---|
| Scoring API | stateless pure function, edge-cacheable | free/low-cost tier |
| Label store | small append-only files + SQLite-class DB | free/low-cost tier |
| Dashboards | static site from published datasets | free/low-cost tier |
| Citation sampling | official AI APIs, per wave | **the real cost** — capped per wave, published in each report |
| Human review | maintainer + advisory circle, appeals <7 days | fellowship time; sustainability plan Q4 |

Centralization risk is therefore governance, not money: the mitigation is
open export, versioned weights, RFC decisions and forkable replication.

## Fellowship fit

This is the sustainability mechanism the LOI promises: the community that
uses the evidence improves the instrument, in public, with the dataset and
weights staying free. Pilot in Q3 (label collection from pilot publishers),
first recalibration report in Q4 — gated on ≥200 real labeled samples with
two raters; below that, weights stay v1 and we say so.
