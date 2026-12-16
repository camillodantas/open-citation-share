# Contributing

Open Citation Share measures citation; it never fabricates consensus.
Contributions are welcome under the [Code of Conduct](CODE_OF_CONDUCT.md).

## Ground rules

- **Evidence only:** every number ships with query set, sample size, date
  and confidence interval.
- **Unknown is not absent.** Never score what was not assessed; missing
  evidence lowers confidence, not automatically the score.
- **Absence is never a penalty:** not being on a review platform, or a
  platform not operating in the entity's country, must never lower a score.
- **Reputation stays separate** from factual Veracity Weight.
- **Public professional evidence only;** no scraping private data, no
  employer/client data, no fabricated labels or citations.
- **No guarantees:** never add truth, ranking or citation promises to code,
  docs or output.
- **Weights are versioned** (`eeat-weights/v1`). Propose changes with
  labeled samples and calibration results; see
  [docs/COMMUNITY-LEARNING.md](docs/COMMUNITY-LEARNING.md).

## Development

Python 3.9+, zero dependencies, no network calls in the checker or API
prototype.

```bash
python3 -m compileall -q tools tests
python3 -m unittest discover -s tests -v
python3 tools/eeat_checker.py --evidence examples/eeat-evidence.example.json --format text
python3 tools/eeat_checker.py --evidence examples/forged-cluster.example.json --format text
python3 tools/eeat_checker.py --citations examples/citations.example.json
```

CI runs the same suite on Python 3.9–3.13 (`.github/workflows/tests.yml`).

## Pull requests

- One logical change per PR; new behavior needs a regression test.
- Update docs and `CHANGELOG.md` with behavior changes.
- Fill in the honesty checklist in the PR template.

## Corrections and appeals

Open an issue with the record ID and the public evidence (see the score
appeal template). Appeals are part of the method, not an exception to it.
