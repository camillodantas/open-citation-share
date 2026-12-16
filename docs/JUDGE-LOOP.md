# Judge loop (10/10 passes)
Pass 1 Clarity: one-liner understandable in 5s? Yes. Weak: "measurement layer" jargon -> README leads with who/what/for whom.
Pass 2 Edital fit: attribution precise enough to pay = literal RFP ask. Kept front.
Pass 3 Evidence: Fudan + CITETRACE + own benchmark EN. No invented numbers.
Pass 4 Feasibility: lean stack, quarterly waves, exit criteria numeric.
Pass 5 Independence/ethics: no client data, no seeding, descriptive E-E-A-T only.
Pass 6 Scale: languages/sectors/surfaces/publishers axes + replication kit + governance (SCALE.md added).
Pass 7 Sustainability: cooperative/public-interest home, tool/dataset free forever.
Residual risks (not 10): 10 fellowships worldwide; spoken-English cohort; platform ToS changes. Named, mitigated, not hidden.
Pass 8 Tool usability (16/12/2026): CLI gained human-readable --format text, actionable "what to fix first" recommendations, friendly errors (exit 2, no traceback), stdin input, --version, citations example; tests 7 -> 12, all green. Zero dependencies, no network, no scraping.

Audit 2026-12-16 (true safety, not false): bool/bad-type inputs rejected (True no longer scores 1.0), citation weights bounded 0-100 and count <= total, evidence must be object, HTML extraction missing signal = unknown not absent (one page cannot prove absence). Reputation absence still no penalty. Tests 17 green.

Pass 9 Audit-100 (16/12/2026): 10 rounds x 10 lenses over plan/tool/docs;
10 errors found and fixed (silent wrong types, typo keys, comment-author
false positive, own/social links as primary sources, regional denominator
double-count, recommendation ordering, insufficient-evidence score display,
CLI source ambiguity); 33 tests green. Detail: docs/AUDIT-100.md.
Pass 10 Audit-200 (16/12/2026): second 100 checks, 10 new lenses
(gaming/renormalization, provenance, output spoofing, HTML host/path
security, reputation category/volume/scale, unknown-weight statistics,
temporal staleness, i18n/sector validation, CLI/JSON strictness,
schema/docs contract); errors fixed incl. substring HTML false positives,
Glassdoor mixing, free-form rating scale, unknown citation weight treated
as zero, evidence dropped from output, duplicate JSON keys; 45 tests green.
Detail: docs/AUDIT-200.md.

Pass 11 Audit-300 (16/12/2026): third 100 checks, 10 new lenses. Score/VW
ranges expose partial-evidence gaming, Wilson CI delivered, HTML token/
rendered-only extraction, validated profiles, evidence-URL sanitization,
reputation absent/employer consistency; 59 tests green. Detail:
docs/AUDIT-300.md. Pre-release audit record.

Pass 12 Audit-loop (16/12/2026): unlimited test/fix/re-test loop —
adversarial + realistic probes, 40k-case fuzz with invariants, schema
validation of examples. Overflow crashes, reputation contradictions,
archive-path identity, noscript/hidden variants, non-article JSON-LD
authors, AI/generic bylines and unlabelled provisional scores fixed.
Detail: docs/AUDIT-LOOP.md. Pre-release audit record.
