# Dataset

Each wave publishes: `citations.csv/json` (one row per sampled answer-citation), `entities.csv`, `query-sets/vX.json`, `report.md`, `changelog.md`. Schema: `data/schema.json`.
Licence: CC BY 4.0. No employer/client data. Public web sources only. Removal/opt-out channel documented in every release.
Fields include: wave, date, surface, locale, query_id, query, cited_url, cited_domain, publisher_type, author_named, authorship_signals, citation_position, distortion_flag (audited sample only), claim_topic, eeat_weights_version, site_eeat {score, confidence, signals}, author_eeat {score, confidence, signals}, veracity_weight, veracity_weight_range, risk_adjusted_weight, veracity_confidence, verification_status, assessed_at, warnings, forgery_risk {score, confidence, band}, external_reputation {score, confidence, band, country, sector, applicable/assessed/excluded platforms} (separate sentiment degree, never part of veracity).
