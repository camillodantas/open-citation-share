# Methodology

## Citation Share
For entity E, query panel P, surface S, window W:
`CitationShare = answers citing E / total sampled answers`, reported with n and Wilson 95% CI. Also: peer share-of-voice, citation position, unique citing queries, distortion rate (audited sample).

## Sampling rules
- Fixed query sets, versioned (`query-sets/vX`), PT + EN first.
- Repeat sampling: minimum 3 runs per query per wave, spread across days/times; report variance, not just mean.
- Same locale/settings per wave; log model/surface version when exposed.
- No result is published without n, dates, panel version and CI.

## Authorship (E-E-A-T) checklist — descriptive signals
Named real author; public bio with study/work history; topical consistency; editorial policy/corrections; citable primary sources in context; semantic clarity; on-page quality/UX. Signals describe verifiability; they do not guarantee citation or ranking.

## Waves
Quarterly public waves + monthly pilot dashboards. Each wave: dataset, report, changelog, known limitations.

## Limitations (stated in every report)
AI surfaces change without notice; citation ≠ endorsement; sampling error; language/sector coverage bias; authorship signals are proxies, not truth certificates.

## Two-stage E-E-A-T verification
Every cited claim is verified in two stages — Site E-E-A-T and Author E-E-A-T
(public study/work track record, e.g. LinkedIn/institutional/ORCID/Lattes) —
combined as Veracity Weight = sqrt(Site x Author), with confidence and a
separate Forgery Risk pattern score. Trust-Weighted Citation Share is
published next to raw Citation Share. Full spec, weights and calibration:
`docs/EEAT-VERIFICATION.md` (eeat-weights/v1).
