# Audit loop — unlimited pass (16/12/2026)

Method: loop without a fixed count — test, find, fix, re-test — until
everything controllable is resolved. Pre-release audit record.

## Rounds

1. **Adversarial probe** (reputation contradictions, overflow, archive
   paths, hidden links, JSON-LD types, low-confidence display).
2. **Realistic cases** (bylines, HTML attribute tricks, platform formats,
   dates, spoofing, CLI).
3. **Fuzz + invariants**: 20,000 mutated evidence objects and 20,000
   mutated HTML pages — only `ValueError` allowed, scores/confidence
   always in bounds, one HTML page never publishes a Veracity Weight.
   Zero crashes. Doc links all resolve; examples validate against
   `data/schema.json` (Draft 2020-12, zero errors).

## Errors found and fixed

1. Huge ints (`10**400`) crashed with `OverflowError` in signal,
   reputation rating, citation weights and `total_answers` — now clean
   `ValueError` (range-check before `float()`).
2. Reputation contradictions silently ignored: `not_present` + BBB
   grade, `absent` level + rating — now rejected. Letter grades are
   BBB-only (a Google "A+" was scoring 97). Legacy `review_platforms`
   bucket combined with named platforms double-counted the same
   reviews — now rejected with guidance.
3. Archive paths manufactured identity: `/category/about`,
   `/2026/01/about`, `/tag/privacy` counted as about/privacy pages.
   Same-site signal paths must now sit in the first two segments,
   depth ≤ 3, never under an archive/numeric prefix. `/en/about`,
   `/company/about-us`, `/legal/privacy-policy` still count.
4. Hidden-link variants counted: `<noscript>` content, `opacity:.0`,
   `transform:scale(0)`, `width:0;height:0` — now excluded like
   template/display:none.
5. Search engines, marketplaces and Wikipedia counted as "primary
   sources" — excluded as infrastructure/secondary surfaces.
6. JSON-LD `author` on WebSite/Organization/Person/ProfilePage counted
   as article authorship — typed nodes must now be article-like
   (Article, NewsArticle, WebPage, CreativeWork family, …).
7. Generic bylines counted: "AI Assistant", "ChatGPT", "Dr",
   "Equipe do G1", "Redação G1" — no meaningful named person, no
   identity signal. Duplicate HTML attributes now follow browsers
   (first wins, not last). Tab/newline inside hrefs is stripped like
   browsers do.
8. Provisional scores looked settled: stage scores and External
   Reputation below 0.50 confidence are now labelled "provisional" in
   text output, reputation carries a partial-coverage warning, and
   assessed reputation/forgery signals without an evidence reference
   warn as not auditable. Signal evidence dated after the assessment
   date warns.
9. Realistic inputs rejected: `U.S.A.`, `Trustpilot.com`, `BBB.org`
   platform/country spellings now resolve; Consumidor.gov.br ratings
   default to their real 0–100 scale; scheme-less `sameAs` profile
   URLs and `/IN/` LinkedIn paths resolve.

## Verified sound (re-probed, unchanged)

- Absence from Google/Reclame Aqui/any platform never penalizes any
  score; reputation never enters the Veracity Weight.
- Strong example VW 78.7, reputation 87.3 separate; forged cluster
  VW 0, Forgery Risk 95; US reputation 84.2 provisional at 0.364.
- No truth/ranking/citation guarantee anywhere in docs or output.

## Honest remaining gap

Calibration with labelled real samples and inter-rater agreement —
only real use closes that; no text or test count fakes it. Weights and
the 0.50 confidence gate remain asserted until then, with ranges and
provisional labels exposing the uncertainty instead of hiding it.
