# Audit loop — 100 checks (16/12/2026)

Method: analyse repeatedly until errors surface, fix,
re-test. Executed as 10 rounds x 10 lenses = 100 checks over plan, docs,
tool, examples, schema and tests. Not a claim of 100 independent human
reviews; each check below was run against the files/code.

Rounds: (1) edital fit, (2) claim honesty, (3) scoring maths,
(4) absence/unknown semantics, (5) regional reputation, (6) input
validation/fuzz, (7) HTML extraction false positives, (8) CLI/UX,
(9) docs/schema/example consistency, (10) privacy/abuse/licence.
Each round applied the same 10 lenses: correctness, false safety,
false penalty, gaming, bias (small/new/non-English publisher),
explainability, reproducibility, failure mode, wording, test coverage.

## Errors found and fixed in this loop
1. Wrong-typed stage (`"site": []`) silently scored as empty evidence.
2. Top-level typo (`"sites"`) silently ignored -> false "insufficient".
3. Reputation as list / sector as list / rating as string accepted.
4. Author "detected" from an HTML comment containing `"author"`.
5. Primary sources counted own-domain and social links as sources.
6. `HTTPS://` uppercase failed the HTTPS signal; `url=None` crashed.
7. Regional denominator double-counted the legacy review bucket
   (BR confidence understated); foreign assessed platform inflated it.
8. Recommendations sorted alphabetically, not by signal weight.
9. Forgery score printed next to "insufficient_evidence" (false safety).
10. `--evidence` + `--html` together: one silently won.

## Verified sound (no change)
- Absence from Google/Reclame Aqui/any platform never penalizes score;
  unknown != absent; reputation never enters Veracity Weight.
- Geometric mean: weak stage drags weight; forged anonymous cluster = 0.
- Weights sum to 100 per stage; scores/confidence bounded (200-case
  seeded property test); bool/NaN/out-of-range rejected.
- No truth/ranking/citation guarantee in README, docs or tool output.
- MIT code + CC BY 4.0 data/docs consistent across README/LICENSE.

## Open gaps (honest, need real use — text cannot close them)
- Calibration on labelled real samples + inter-rater agreement.
- Weight sensitivity analysis published per wave.
- Country code accepts any alpha-2 (no ISO table bundled yet).
- HTML extraction is declared-level only by design; corroboration is
  a human/evidence step, never scraped.

Tests after loop: 33 green (`python3 -m unittest discover -s tests`).
Pre-release audit record.
