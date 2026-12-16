# Simulated calibration rehearsal — NOT real labeled data

**Simulation only.** This rehearsal (2026-12-16) simulates the real
labeled samples so more tests could run before real labeled data exists.
Nothing here is validation: evidence is generated from archetypes, so
perfect-looking metrics are artifacts. Real calibration still requires
real labeled samples, real raters and inter-rater agreement.

- Generator + metrics: `tools/simulated_calibration.py` (deterministic)
- Samples: `data/simulated-labeled-samples.json` (100 samples:
  20 publisher archetypes × 5 variants, simulated trust label 0–3 from
  two simulated raters, simulated forgery label)

## Results (simulation)

- Coverage: 95/100 published a Veracity Weight; the 5 unpublished are
  `retired_expert_no_web` — correctly `insufficient_evidence`, not zeroed.
  Small/new/regional/non-English archetypes all published.
- Spearman(simulated trust, VW) = **0.804**;
  Spearman(simulated trust, risk-adjusted weight) = **0.856**.
- Simulated inter-rater Cohen's kappa = 0.448 (borderline archetypes
  disagree by design — a reminder that real labels will be noisy).
- Forgery band ≥50: precision/recall 1.0/1.0; ≥75: 1.0/0.75;
  AUC 1.0 — **artifact**: forgery signals were generated from the label.
- Declared-value sensitivity (Spearman): declared=0.3 → 0.751,
  0.5 → 0.815, 0.7 → 0.823. No basis to change 0.5 from simulation.

## Findings and corrections applied

1. **Declared-everything inflation (real design gap).** An SEO farm with
   every signal merely *declared* scores VW **50.0** — indistinguishable
   from a small expert blog (50.0–55.3) and above an influencer without
   credentials (45.0) only by 5 points. VW alone cannot separate them;
   Forgery Risk can (farm 84.2 vs blog 9.2).
   **Correction:** new separate field `risk_adjusted_weight`
   = VW × (1 − forgery_score/100), published when VW is published and
   forgery confidence ≥ 0.5 (farm 50.0 → **7.9**; AI persona 36.1 → 11.1;
   impersonation 26.0 → 5.4; established magazine ~95 → ~91).
   VW itself is unchanged (`eeat-weights/v1`); trust-label means become
   monotone under the adjusted weight (14.2 / 20.6 / 57.4 / 86.7 for
   labels 0/1/2/3, vs the inverted 33.4 / 30.2 / 64.2 / 89.6 for raw VW).
2. **Audit warning fired too late.** It required VW ≥ 50 *and* forgery
   ≥ 75, so the AI-persona archetype (VW 36.1, forgery 69.2 elevated)
   published silently. **Correction:** warning from the elevated band
   (forgery ≥ 50) whenever a VW is published, pointing at
   `risk_adjusted_weight`.
3. **Anonymous-by-design zero.** Strong site + anonymous wire copy and
   aggregator both score VW 0 (author stage absent). This is the spec's
   conservative choice ("a strong site cannot launder an anonymous
   claim"); the accountable-organization-as-author path is the remedy.
   Kept, documented — real raters may label these higher (simulated
   rater B did), which real calibration must settle.
4. **Coverage gap is honest, not a penalty.** The retired expert with
   mostly-unknown signals gets no VW rather than a low one. Kept:
   unknown ≠ absent.

## What simulation cannot settle

Weights, the 0.50 confidence gate, declared=0.5, forgery thresholds and
real precision/recall. Those wait for real labeled samples (distortion
audits, known fabricated-consensus cases) with real inter-rater
agreement, per `docs/EEAT-VERIFICATION.md` § Calibration & fairness.
