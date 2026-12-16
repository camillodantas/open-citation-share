# Fuzz / realistic / varied-terms audit (2026-12-16)

Method: randomized JSON evidence fuzz (20k cases), HTML fragment fuzz
(20k), citations fuzz (5k), realistic page shapes (WordPress PT news with
Yoast-style JSON-LD `@graph`, German magazine, forged anonymous cluster),
and varied terms (PT/ES level names, accented platform names, native
country/sector names, multilingual URL paths, non-Latin author names).
Loop: probe → fix → regression test → re-probe. Pre-release audit record.

## Problems found and fixed
1. **Credential leak via entity**: `entity` pasted as a URL echoed
   userinfo/query token. Now sanitized like evidence URLs; scheme-less
   `example.com?token=...` also stripped. Relative evidence URLs kept
   their query (`/evidence?token=...`) — now stripped everywhere.
   IPv6 hosts lost brackets — fixed.
2. **Look-alike credential hosts**: `scholar.google.evil.com` and
   `fakelattes.cnpq.br` counted as credentials. Scholar host is now a
   strict pattern, Lattes exact/subdomain only, LinkedIn slug needs an
   alphanumeric.
3. **`<base href>` to an external host with no page URL** made relative
   links count as the page's own identity pages. Fixed; base-retargeted
   relative links also count as external sources correctly.
4. **Registrable domain**: IPs collapsed to `1.10`; Brazilian category
   domains (`court.jus.br`) collapsed to `jus.br`. IPs are their own
   identity; ccTLD category second levels (jus/leg/edu/gov/…) handled.
5. **Non-Latin author names rejected**: Chinese, Cyrillic, Arabic, Greek,
   Japanese names were "not a named author". Unicode letter matching now.
6. **Yoast/RankMath JSON-LD ignored**: `author: {"@id": ...}` referencing
   a Person node in `@graph` now resolves. `article:author` and
   `rel="author"` prove an authorship system (declared only).
7. **Varied terms rejected**: PT/ES levels (`corroborado`, `declarada`,
   `ausente`, `desconhecido`), accented keys (`Google Meu Negócio`,
   `consumidor.gov.br`, `avis vérifiés`), PT sectors (`saúde`, `turismo`,
   `aplicativos`, `empregador`), native country names (`Alemanha`,
   `Japão`) now accepted as input aliases; output stays canonical EN.
   Alias-vs-canonical sector no longer false-conflicts.
8. **Multilingual paths + false positives**: identity/editorial/privacy/
   author paths in PT/ES/DE/FR/IT/NL/ZH/RU recognized, with segment
   equality so `/sobre-o-produto` and `/equipe-de-vendas` no longer
   prove identity transparency while `/sobre`, `/about-us`,
   `/sobre.html` do.
9. **Hidden ancestors**: links/metas inside `display:none` / `hidden` /
   `aria-hidden` / `opacity:0` containers no longer count.
10. **Crash on lone surrogate** in entity (CLI exit 1 traceback): control/
    format/surrogate/line-separator characters are cleaned; error
    printing is encoding-safe. `assessed_at: 20261216` (int) silently
    parsed — dates are now strict `YYYY-MM-DD` strings.
11. Citations text output printed `weight coverage None` for zero
    citations — now `n/a`.

## Proof
- Tests 59 → 71, all green, including a seeded 3,000-case fuzz test in
  the suite (clean `ValueError` or serializable output, never a crash).
- Strong example unchanged: Veracity Weight 78.7, reputation 87.3
  separate. Forged cluster unchanged: weight 0, Forgery Risk 95.
- Absence from review platforms still never penalizes any score.
- Realistic PT WordPress page: all site/author signals `declared`,
  still no published Veracity Weight from one page (by design).

## Honest gaps
- Calibration with real labelled samples / inter-rater agreement still
  needs real use; no text closes it.
- Declared-level HTML extraction remains a weak signal by design:
  corroboration always requires independent evidence.
