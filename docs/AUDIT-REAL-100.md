# Audit — 100 realistic cases

10 lenses x 10 cases: byline author names, CSS-hidden links, creator
metas / JSON-LD profiles, link host/path tricks, reputation formats,
country/sector words, evidence dates, citation statistics, input
robustness, privacy/output spoofing. Probe: 101 cases, 69 pass / 32 fail
before fixes; all failings fixed or explicitly kept strict (below).

## Fixed
1. Generic bylines counted as named authors: "By Staff", "Written by
   Anonymous", "Por Equipe de Redação", "Equipe Editorial", "News Desk".
   Byline prefixes (by/por/written/escrito) are stripped and generic
   editorial words added; real names/agencies still count.
2. CSS-hidden links counted as identity evidence: class hidden/sr-only/
   visually-hidden/invisible/d-none, visibility:collapse, font-size:0,
   color:transparent, clip-path:inset(100%), offscreen positioning.
3. Academic creator metas ignored: DC.creator, dcterms.creator,
   citation_author now count (declared only).
4. JSON-LD author sameAs/url profile links and rel="me" profile links
   now prove credentials at declared level, with the same host/path
   validation as visible links.
5. JSON-LD Comment/Review root author counted as article author; and
   @id author references defined in a later script block were missed.
   Two-pass candidate collection; non-article roots skipped.
6. Reputation real formats: rating without scale now uses the
   platform's typical scale (Reclame Aqui 8.2 -> 82, not an error);
   BBB letter grades A+..F accepted via a documented approximate map
   (docs already promised this conversion; the tool did not do it);
   status "present" with no rating/grade/level is an error, not
   silently unknown.
7. Sector words "health care" and "travel & hospitality" rejected;
   sector keys now normalize punctuation and alias both.
8. Per-signal assessed_at staleness/future dates never warned (only
   top-level did). Site/author/forgery/reputation signals older than
   180 days or future-dated now warn by name.

## Kept strict on purpose
- Rating/review_count as strings or floats stay rejected (AUDIT-100
  wrong-type rule): typed JSON in, no silent coercion.

## Verified unchanged
Strong example Veracity Weight 78.7, reputation 87.3 separate; forged
cluster weight 0, risk 95; absence from any platform never penalizes.
Calibration with labelled real samples remains the open gap.
