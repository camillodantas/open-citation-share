# Security Policy

## Supported versions

| Version | Supported |
|---|---|
| 0.1.x (pre-release prototype) | Yes — security fixes on the main line |

## Reporting a vulnerability

Report vulnerabilities **privately** to the maintainer via
https://camillodantas.com. Please do not open a public issue with an
exploit, especially for any hosted deployment. Include the affected file or
endpoint, reproduction steps with synthetic input, and impact. Corrections
ship with a changelog entry and a regression test.

## Design guarantees

- The checker and API prototype make **no network calls** and never fetch
  submitted URLs — SSRF is impossible by design. Evidence is scored, not
  stored.
- Input is size-capped and strictly validated (duplicate JSON keys,
  NaN/Infinity, unknown keys and oversized integers are rejected).
- The API prototype rate-limits per client with bounded memory and
  fail-closed behavior; see [docs/API.md](docs/API.md).
- Scores measure **verifiability, not truth**. A high score is never a
  safety certification; Forgery Risk is a pattern indicator requiring human
  review before any public claim, with a correction/appeal path.
