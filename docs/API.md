# Public API (open/scientific tier)

Purpose: let any publisher, researcher or community replicate the measurement
without running code — and make usage itself public evidence of adoption.
The API is **evidence-in, score-out**. It never fetches URLs, never scrapes,
never stores submitted evidence, and never sells visibility.

## Prototype (in this repo)

Stdlib-only, zero dependencies, binds to localhost by default:

```bash
python3 tools/api_server.py --port 8765
curl localhost:8765/health
curl -X POST localhost:8765/v1/assess \
  -H 'Content-Type: application/json' \
  --data @examples/eeat-evidence.example.json
curl -X POST localhost:8765/v1/citation-share \
  -H 'Content-Type: application/json' \
  -d '{"total_answers": 100, "veracity_weights": [80, null]}'
```

| Route | Input | Output |
|---|---|---|
| `GET /health` | — | status, api + weights version |
| `GET /v1/version` | — | versions + what the score measures (verifiability, not truth) |
| `POST /v1/assess` | evidence JSON (schema in `EEAT-VERIFICATION.md`) | site/author E-E-A-T, Veracity Weight + range, Forgery Risk, External Reputation (separate), warnings, what-to-fix |
| `POST /v1/citation-share` | `{total_answers, veracity_weights[]}` (`null` = unknown) | raw share + Wilson 95% CI, trust-weighted share as interval, weight coverage |

Errors are JSON (`error`, `detail`) with 400/404/413/429. Payload cap 256 KB.
Prototype rate limit: 60 req/min per client.

## Hosted deployment (fellowship year)

- **Read-only and stateless.** Scoring is a pure function of evidence +
  `eeat-weights/vX`; identical input ⇒ identical output, cacheable at the edge.
- **Versioned forever.** `/v1/` never changes semantics; new weights ship as
  a new `eeat-weights/vX` and are selectable, so old waves stay reproducible.
- **Free tier with quotas, no account for light use.** Optional API keys only
  raise quotas; keys never unlock different scores. Commercial/premium
  surfaces (bulk audits, seals, support) live outside this repo and cannot
  alter open-tier results.
- **Abuse controls:** per-IP/key rate limits, payload caps, no URL fetching
  (SSRF impossible by design), `no-store` on responses, no evidence logging.
- **Cost shape:** stateless scoring on free/low-cost edge hosting class;
  the expensive part is citation sampling (official AI APIs), which is
  budgeted per wave and published — the scoring API itself is near-zero
  marginal cost. Hard monthly cap; exceeding it degrades quota, never bills
  silently.
- **Availability honesty:** best-effort public service, status + changelog
  public; the CLI/dataset remain the reproducibility path if the API is down.

## Explicitly out of scope

No ranking/citation guarantees, no payment processing, no content seeding,
no real-time monitoring, no training of models on submitted evidence,
no personal-data processing beyond public professional authorship evidence.
