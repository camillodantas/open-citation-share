#!/usr/bin/env python3
"""Open Citation Share — two-stage E-E-A-T verification prototype.

Scores Site E-E-A-T and Author E-E-A-T from evidence, combines them into a
Veracity Weight, computes a separate Forgery Risk pattern score and a
separate External Reputation degree (review-platform sentiment — never mixed
into factual veracity), and can extract conservative (declared-level)
signals from a local HTML file.

Specification: docs/EEAT-VERIFICATION.md (eeat-weights/v1).
No network access. No scraping. Public evidence only.
"""
import argparse
import datetime
import ipaddress
import json
import math
import re
import sys
import unicodedata
from html.parser import HTMLParser
from urllib.parse import parse_qs, unquote, urlparse, urlunparse
from pathlib import Path

WEIGHTS_VERSION = "eeat-weights/v1"

SITE_WEIGHTS = {
    "identity_transparency": 15,
    "editorial_policy_corrections": 15,
    "primary_sources": 20,
    "topical_consistency_history": 10,
    "authorship_system": 15,
    "security_compliance_ux": 10,
    "external_corroboration": 15,
}
AUTHOR_WEIGHTS = {
    "identity_verifiable": 20,
    "credentials_corroborated": 25,
    "topical_experience_match": 20,
    "publication_history": 15,
    "external_recognition": 10,
    "transparency": 10,
}
FORGERY_WEIGHTS = {
    "repetition_cluster": 20,
    "identical_claim_text": 15,
    "temporal_burst": 15,
    "low_authority_network": 15,
    "no_primary_source": 15,
    "anonymous_cluster": 10,
    "new_domain_cluster": 5,
    "contradiction_primary": 5,
}
LEVELS = {"corroborated": 1.0, "declared": 0.5, "absent": 0.0}
# Literal PT/ES translations of the level names are accepted as aliases
# (input convenience only; output always uses the canonical EN levels).
_LEVEL_ALIASES = {"corroborado": "corroborated", "corroborada": "corroborated",
                  "declarado": "declared", "declarada": "declared",
                  "ausente": "absent"}
_UNKNOWN_ALIASES = {"unknown", "", "desconhecido", "desconhecida",
                    "desconocido", "desconocida"}
# External reputation is a SEPARATE degree (sentiment on review platforms),
# never an input to Site/Author E-E-A-T or the Veracity Weight: a well-liked
# company can still publish a false claim, and an unknown company can publish
# a true one. Absence from a platform (no Google Business Profile, no
# Reclame Aqui page) is "unknown": excluded from the reputation score and
# lowering only its confidence — it never penalizes any score.
REPUTATION_WEIGHTS = {
    "google_business_profile": 40,
    "reclame_aqui": 35,
    "review_platforms": 25,
}

# Reputation platforms are regional: Reclame Aqui is Brazil, BBB/Yelp are
# North America, Trusted Shops is DACH, HelloPeter is South Africa, and so
# on. A platform that does not operate in the entity's country is not
# "missing" -- it is simply not applicable, exactly like absence: excluded,
# never a penalty. Sector platforms (TripAdvisor=travel, G2/Capterra=
# software, Glassdoor=employer sentiment, Healthgrades=US healthcare) only
# enter the confidence denominator when that sector is declared or the
# platform was actually assessed, so a magazine is not "missing" TripAdvisor.
# weights are relative evidence weights, renormalized over assessed
# platforms; typical_scale is a hint only -- always pass rating+scale.
# countries: "global", or ISO-3166 alpha-2 codes where the platform is a
# primary consumer-reputation surface (not an exhaustive availability list).
REPUTATION_PLATFORMS = {
    # global anchors
    "google_business_profile": {"name": "Google Business Profile", "countries": "global", "category": "local_business", "weight": 40, "typical_scale": 5},
    "trustpilot": {"name": "Trustpilot", "countries": "global", "category": "consumer_reviews", "weight": 25, "typical_scale": 5},
    "review_platforms": {"name": "Other review platforms (legacy bucket)", "countries": "global", "legacy": True, "category": "consumer_reviews", "weight": 25, "typical_scale": None},
    # Brazil / Latin America
    "reclame_aqui": {"name": "Reclame Aqui", "countries": ["BR"], "category": "consumer_complaints", "weight": 35, "typical_scale": 10},
    "consumidor_gov_br": {"name": "Consumidor.gov.br", "countries": ["BR"], "category": "consumer_complaints", "weight": 20, "typical_scale": 100},
    # North America
    "bbb": {"name": "Better Business Bureau (BBB)", "countries": ["US", "CA"], "category": "consumer_complaints", "weight": 35, "typical_scale": None},
    "yelp": {"name": "Yelp", "countries": ["US", "CA"], "category": "local_business", "weight": 25, "typical_scale": 5},
    "angi": {"name": "Angi", "countries": ["US"], "category": "home_services", "weight": 20, "typical_scale": 5, "sector": "home_services"},
    "homestars": {"name": "HomeStars", "countries": ["CA"], "category": "home_services", "weight": 20, "typical_scale": 10, "sector": "home_services"},
    # Europe
    "trusted_shops": {"name": "Trusted Shops", "countries": ["DE", "AT", "CH", "FR", "ES", "IT", "NL", "PL"], "category": "ecommerce_reviews", "weight": 25, "typical_scale": 5},
    "ekomi": {"name": "eKomi", "countries": ["DE", "AT", "CH", "ES", "FR", "IT", "NL", "GB"], "category": "ecommerce_reviews", "weight": 20, "typical_scale": 5},
    "provenexpert": {"name": "ProvenExpert", "countries": ["DE", "AT", "CH"], "category": "consumer_reviews", "weight": 20, "typical_scale": 5},
    "avis_verifies": {"name": "Avis Vérifiés", "countries": ["FR", "ES", "IT"], "category": "ecommerce_reviews", "weight": 25, "typical_scale": 5},
    "feefo": {"name": "Feefo", "countries": ["GB", "IE", "AU", "NZ", "US"], "category": "consumer_reviews", "weight": 20, "typical_scale": 5},
    "reviews_io": {"name": "REVIEWS.io", "countries": ["GB", "IE", "AU", "NZ", "US"], "category": "ecommerce_reviews", "weight": 20, "typical_scale": 5},
    "klantenvertellen": {"name": "Klantenvertellen", "countries": ["NL", "BE"], "category": "consumer_reviews", "weight": 20, "typical_scale": 10},
    # Asia-Pacific / Africa / Middle East
    "productreview_au": {"name": "ProductReview.com.au", "countries": ["AU"], "category": "consumer_reviews", "weight": 25, "typical_scale": 5},
    "hellopeter": {"name": "HelloPeter", "countries": ["ZA"], "category": "consumer_complaints", "weight": 35, "typical_scale": 5},
    "mouthshut": {"name": "MouthShut", "countries": ["IN"], "category": "consumer_reviews", "weight": 20, "typical_scale": 5},
    # sector platforms: denominator only when sector declared or assessed
    "tripadvisor": {"name": "TripAdvisor", "countries": "global", "category": "travel_hospitality", "weight": 25, "typical_scale": 5, "sector": "travel"},
    "g2": {"name": "G2", "countries": "global", "category": "software_reviews", "weight": 20, "typical_scale": 5, "sector": "software"},
    "capterra": {"name": "Capterra", "countries": "global", "category": "software_reviews", "weight": 20, "typical_scale": 5, "sector": "software"},
    "glassdoor": {"name": "Glassdoor", "countries": "global", "category": "employer_reviews", "weight": 15, "typical_scale": 5, "sector": "employer"},
    "healthgrades": {"name": "Healthgrades", "countries": ["US"], "category": "healthcare_reviews", "weight": 20, "typical_scale": 5, "sector": "healthcare"},
    "app_stores": {"name": "App stores (Apple/Google Play)", "countries": "global", "category": "app_reviews", "weight": 20, "typical_scale": 5, "sector": "apps"},
}
REPUTATION_ALIASES = {
    "google": "google_business_profile", "google_maps": "google_business_profile",
    "google_meu_negocio": "google_business_profile", "gmb": "google_business_profile",
    "reclameaqui": "reclame_aqui", "consumidor_gov": "consumidor_gov_br",
    "better_business_bureau": "bbb", "productreview": "productreview_au",
    "avis_verifies_fr": "avis_verifies",
    "productreview_com_au": "productreview_au",
    "google_business": "google_business_profile",
    "consumidor_gov_br_": "consumidor_gov_br", "trustpilot_com": "trustpilot",
    "bbb_org": "bbb", "yelp_com": "yelp", "tripadvisor_com": "tripadvisor",
    "glassdoor_com": "glassdoor", "reclameaqui_com_br": "reclame_aqui",
}
_COUNTRY_NAMES = {
    "brasil": "BR", "brazil": "BR", "usa": "US", "united states": "US",
    "estados unidos": "US", "canada": "CA", "canadá": "CA",
    "united kingdom": "GB", "uk": "GB", "germany": "DE", "alemanha": "DE",
    "france": "FR", "frança": "FR", "spain": "ES", "espanha": "ES",
    "italy": "IT", "itália": "IT", "netherlands": "NL", "holanda": "NL",
    "australia": "AU", "austrália": "AU", "south africa": "ZA",
    "áfrica do sul": "ZA", "india": "IN", "índia": "IN", "mexico": "MX",
    "méxico": "MX", "portugal": "PT", "argentina": "AR", "chile": "CL",
    "deutschland": "DE", "österreich": "AT", "austria": "AT", "suisse": "CH",
    "schweiz": "CH", "switzerland": "CH", "españa": "ES", "italia": "IT",
    "nederland": "NL", "belgië": "BE", "belgique": "BE", "belgium": "BE",
    "polska": "PL", "poland": "PL", "ireland": "IE", "éire": "IE",
    "new zealand": "NZ", "aotearoa": "NZ", "south korea": "KR",
    "coreia do sul": "KR", "japan": "JP", "japão": "JP", "china": "CN",
    "peru": "PE", "perú": "PE", "colombia": "CO", "colômbia": "CO",
    "uruguay": "UY", "uruguai": "UY", "paraguay": "PY", "paraguai": "PY",
}
_SECTOR_ALIASES = {"hospitality": "travel", "hotel": "travel", "hotels": "travel",
                   "hotelaria": "travel", "viagens": "travel", "turismo": "travel",
                   "saas": "software", "health": "healthcare", "medical": "healthcare",
                   "saude": "healthcare", "mobile": "apps", "app": "apps",
                   "aplicativos": "apps", "home": "home_services",
                   "employers": "employer", "workplace": "employer",
                   "empregador": "employer", "health_care": "healthcare",
                   "travel_hospitality": "travel", "hospitality_travel": "travel"}

_ISO_COUNTRIES = set(
    "AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL BM BN BO BQ BR BS BT BV BW BY BZ CA CC CD CF CG CH CI CK CL CM CN CO CR CU CV CW CX CY CZ DE DJ DK DM DO DZ EC EE EG EH ER ES ET FI FJ FK FM FO FR GA GB GD GE GF GG GH GI GL GM GN GP GQ GR GS GT GU GW GY HK HM HN HR HT HU ID IE IL IM IN IO IQ IR IS IT JE JM JO JP KE KG KH KI KM KN KP KR KW KY KZ LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MF MG MH MK ML MM MN MO MP MQ MR MS MT MU MV MW MX MY MZ NA NC NE NF NG NI NL NO NP NR NU NZ OM PA PE PF PG PH PK PL PM PN PR PS PT PW PY QA RE RO RS RU RW SA SB SC SD SE SG SH SI SJ SK SL SM SN SO SR SS ST SV SX SY SZ TC TD TF TG TH TJ TK TL TM TN TO TR TT TV TW TZ UA UG UM US UY UZ VA VC VE VG VI VN VU WF WS YE YT ZA ZM ZW".split())
_SECTORS = {m["sector"] for m in REPUTATION_PLATFORMS.values() if m.get("sector")}


def _clean_text(raw, field, limit=200):
    """Strip control/bidi characters so a label cannot spoof output lines."""
    if raw is None:
        return None
    if not isinstance(raw, str):
        raise ValueError(f"{field} must be a string")
    # Category C* (control, format/bidi, surrogate, private use) and
    # Zl/Zp line/paragraph separators become spaces: a label can neither
    # spoof an output line nor crash UTF-8 printing (lone surrogates).
    cleaned = "".join(" " if unicodedata.category(c)[0] == "C"
                      or unicodedata.category(c) in ("Zl", "Zp") else c
                      for c in raw)
    cleaned = " ".join(cleaned.split())[:limit].strip()
    return cleaned or None


def _norm_country(raw):
    if raw is None:
        return None
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError(f"country must be an ISO alpha-2 code or name: {raw!r}")
    key = _fold(raw.strip()).replace(".", "")
    folded_names = {_fold(k): v for k, v in _COUNTRY_NAMES.items()}
    if key in folded_names:
        return folded_names[key]
    if len(key) == 2 and key.isalpha() and key.upper() in _ISO_COUNTRIES:
        return key.upper()
    raise ValueError(f"unknown country: {raw!r} (use ISO alpha-2, e.g. 'BR', 'US')")


def _norm_sector(raw):
    if raw is None:
        return None
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError(f"unknown sector: {raw!r} (known: {sorted(_SECTORS)})")
    key = re.sub(r"[^a-z0-9]+", "_", _fold(raw.strip())).strip("_")
    sector = _SECTOR_ALIASES.get(key, key)
    if sector not in _SECTORS:
        raise ValueError(f"unknown sector: {raw!r} (known: {sorted(_SECTORS)})")
    return sector


def reputation_platforms_for(country=None, sector=None):
    """Platform keys applicable to a country (+ optional sector).

    Global consumer platforms always apply; regional ones only in their
    countries; sector platforms only when their sector is declared.
    With no country, the legacy three-bucket set applies (back-compat).
    """
    country = _norm_country(country)
    sector = _norm_sector(sector)
    if sector == "employer":
        # Employer sentiment is a different subject from customer sentiment:
        # its denominator is employer platforms only, never diluted/mixed.
        return [k for k, m in REPUTATION_PLATFORMS.items()
                if m["category"] == "employer_reviews"
                and (m["countries"] == "global" or country in m["countries"])]
    if country is None and not sector:
        return list(REPUTATION_WEIGHTS)
    out = []
    for key, meta in REPUTATION_PLATFORMS.items():
        if meta.get("legacy"):
            continue  # legacy bucket only in no-country mode; named platforms replace it
        if meta.get("sector"):
            if sector and meta["sector"] == sector:
                if meta["countries"] == "global" or country in meta["countries"]:
                    out.append(key)
            continue
        if key == "review_platforms":
            continue  # legacy bucket: only in the no-country back-compat set
        if meta["countries"] == "global" or (country and country in meta["countries"]):
            out.append(key)
    return out


_SIGNAL_KEYS = {"level", "value", "evidence", "evidence_url", "assessed_at"}


def _signal_value(raw):
    """Accept level name, number 0..1, or {'level':..., 'evidence':...}. None=unknown."""
    if raw is None:
        return None
    if isinstance(raw, dict):
        unknown = set(raw) - _SIGNAL_KEYS
        if unknown:
            raise ValueError(f"unknown signal keys: {sorted(unknown)}")
        if "level" in raw and "value" in raw:
            raise ValueError("signal must give level or value, not both")
        raw = raw.get("level", raw.get("value"))
        if raw is None:
            return None
    if isinstance(raw, str):
        key = _fold(raw.strip())
        if key in _UNKNOWN_ALIASES:
            return None
        key = _LEVEL_ALIASES.get(key, key)
        if key not in LEVELS:
            raise ValueError(f"unknown evidence level: {raw!r}")
        return LEVELS[key]
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise ValueError(f"signal must be a level or number 0..1: {raw!r}")
    if not 0 <= raw <= 1:  # range-check before float(): huge ints overflow
        raise ValueError(f"signal value out of range 0..1: {raw!r}")
    value = float(raw)
    if not math.isfinite(value):
        raise ValueError(f"signal value out of range 0..1: {value}")
    return value


def _netloc(host, port):
    host = (host or "").rstrip(".")
    if ":" in host and not host.startswith("["):  # IPv6 literal needs brackets
        host = f"[{host}]"
    return host + (f":{port}" if port else "")


def _sanitize_evidence_url(raw):
    """Evidence URLs ship in output: strip credentials/query/fragment so a
    signed or tokened URL pasted as evidence cannot leak. Dangerous schemes
    are rejected, never echoed."""
    if raw is None:
        return None
    text = _clean_text(raw, "evidence_url", limit=500)
    if text is None:
        return None
    parts = urlparse(text)
    if parts.scheme and parts.scheme.lower() not in ("http", "https"):
        raise ValueError(f"evidence_url scheme not allowed: {parts.scheme!r}")
    if " " in text:
        raise ValueError(f"evidence_url must not contain spaces: {text!r}")
    if parts.netloc:
        try:
            port = parts.port
        except ValueError:
            raise ValueError(f"evidence_url has an invalid port: {text!r}")
        return urlunparse((parts.scheme.lower(),
                           _netloc(parts.hostname, port), parts.path, "", "", ""))
    # Relative or scheme-less evidence: query/fragment can still carry a
    # token, so they never ship in output either.
    return parts.path


def _signal_evidence(raw):
    if not isinstance(raw, dict):
        return None
    ev = raw.get("evidence")
    return _clean_text(ev, "evidence", limit=500) if ev is not None else None


def _parse_date(raw, field):
    """Strict YYYY-MM-DD string only: an int like 20261216 or a datetime
    string is a data-entry error, never silently reinterpreted."""
    if not isinstance(raw, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
        raise ValueError(f"{field} must be an ISO date (YYYY-MM-DD): {raw!r}")
    try:
        return datetime.date.fromisoformat(raw).isoformat()
    except ValueError:
        raise ValueError(f"{field} must be an ISO date (YYYY-MM-DD): {raw!r}")


def _signal_date(raw):
    if not isinstance(raw, dict) or raw.get("assessed_at") is None:
        return None
    return _parse_date(raw["assessed_at"], "signal assessed_at")


def score_stage(signals, weights):
    """Weighted score 0..100 renormalized over assessed signals + confidence."""
    if signals is None:
        signals = {}
    if not isinstance(signals, dict):
        raise ValueError(f"signals must be a JSON object, got {type(signals).__name__}")
    unknown_keys = set(signals) - set(weights)
    if unknown_keys:
        raise ValueError(f"unknown signals: {sorted(unknown_keys)}")
    assessed_weight = 0
    weighted = 0.0
    detail = {}
    for name, weight in weights.items():
        value = _signal_value(signals.get(name))
        raw_sig = signals.get(name)
        detail[name] = {"weight": weight, "value": value,
                        "evidence": _signal_evidence(raw_sig),
                        "evidence_url": _sanitize_evidence_url(raw_sig.get("evidence_url")) if isinstance(raw_sig, dict) else None,
                        "assessed_at": _signal_date(raw_sig)}
        if value is not None:
            assessed_weight += weight
            weighted += weight * value
    confidence = assessed_weight / sum(weights.values())
    score = round(100 * weighted / assessed_weight, 1) if assessed_weight else None
    # Bounds if every unknown turned out absent (min) or corroborated (max):
    # renormalization must never hide how far unknowns could move the score.
    score_range = [round(weighted, 1),
                   round(weighted + (sum(weights.values()) - assessed_weight), 1)]
    return {"score": score, "score_range": score_range,
            "confidence": round(confidence, 3), "signals": detail}


_REPUTATION_KEYS = {"rating", "scale", "grade", "level", "value", "status",
                    "evidence", "evidence_url", "review_count", "assessed_at"}
_RATING_SCALES = {4.0, 5.0, 10.0, 100.0}


_BBB_GRADES = {"A+": .97, "A": .94, "A-": .91, "B+": .88, "B": .85,
               "B-": .82, "C+": .78, "C": .75, "C-": .72, "D+": .68,
               "D": .65, "D-": .62, "F": .30}


def _as_number(raw):
    if isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        return float(raw)
    if isinstance(raw, str) and re.fullmatch(r"[+-]?(\d+(\.\d*)?|\.\d+)", raw.strip()):
        return float(raw.strip())
    return None


def _reputation_value(raw, platform=None):
    """Reputation signal -> 0..1, or None when unknown / not present.

    Accepted: number 0..1; {'value': 0..1}; {'rating': r, 'scale': s}
    (s in 4/5/10/100 -- a free-form scale would let any rating become
    100%); {'level': 'corroborated'|...}; {'status': 'not_present'} -> None.
    review_count 0 means no reviews yet = not assessed, never a 0 rating.
    """
    if raw is None:
        return None
    if isinstance(raw, str):
        if _fold(raw.strip()).replace(" ", "_").replace("-", "_") in (
                "unknown", "not_present", "absent", "", "ausente",
                "nao_presente", "desconhecido", "desconocido"):
            return None
        return _signal_value(raw)
    if isinstance(raw, dict):
        unknown = set(raw) - _REPUTATION_KEYS
        if unknown:
            raise ValueError(f"unknown reputation keys: {sorted(unknown)}")
        status = _fold(str(raw.get("status", "")).strip()).replace(" ", "_").replace("-", "_")
        status = {"nao_presente": "not_present", "ausente": "absent",
                  "desconhecido": "unknown", "desconocido": "unknown",
                  "presente": "present"}.get(status, status)
        if status not in ("", "present", "not_present", "unknown", "absent"):
            raise ValueError(f"unknown reputation status: {status!r}")
        if status in ("not_present", "unknown", "absent"):
            if any(raw.get(k) is not None for k in ("rating", "level", "value", "grade")):
                raise ValueError("not_present reputation cannot also carry a rating")
            if isinstance(raw.get("review_count"), int) and raw["review_count"] > 0:
                raise ValueError("not_present reputation cannot carry a review_count")
            return None
        if isinstance(raw.get("level"), str) and _fold(raw["level"].strip()) in ("absent", "ausente"):
            if any(raw.get(k) is not None for k in ("rating", "value", "grade")):
                raise ValueError("absent reputation cannot also carry a rating")
            # Same rule as the bare string "absent": not present on the
            # platform is unknown/excluded, never a zero sentiment score.
            return None
        rc = raw.get("review_count")
        if rc is not None:
            rc_num = rc if isinstance(rc, int) and not isinstance(rc, bool) else None
            if rc_num is None or rc_num < 0:
                raise ValueError("review_count must be a non-negative integer")
            if rc_num == 0:
                return None
        if raw.get("grade") is not None:
            if any(raw.get(k) is not None for k in ("rating", "level", "value")):
                raise ValueError("reputation must give grade or rating/level/value, not both")
            if platform is not None and platform != "bbb":
                raise ValueError("letter grades are a BBB scale; other platforms need rating+scale")
            grade = str(raw["grade"]).strip().upper()
            if grade not in _BBB_GRADES:
                raise ValueError(f"unknown reputation grade: {raw['grade']!r} (use A+..F)")
            return _BBB_GRADES[grade]
        if raw.get("rating") is not None:
            if raw.get("level") is not None or raw.get("value") is not None:
                raise ValueError("reputation must give rating or level/value, not both")
            rating = float(raw["rating"]) if isinstance(raw["rating"], (int, float)) and not isinstance(raw["rating"], bool) and abs(raw["rating"]) <= 1000 else None
            default_scale = (REPUTATION_PLATFORMS.get(platform) or {}).get("typical_scale") or 5
            _scale_raw = raw.get("scale", default_scale)
            scale = float(_scale_raw) if isinstance(_scale_raw, (int, float)) and not isinstance(_scale_raw, bool) and abs(_scale_raw) <= 1000 else None
            if rating is None or scale is None:
                raise ValueError("reputation rating/scale must be numeric")
            if scale not in _RATING_SCALES or not math.isfinite(rating):
                raise ValueError(f"reputation scale must be one of {sorted(_RATING_SCALES)}")
            value = rating / scale
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"reputation rating out of range: {raw['rating']}/{scale}")
            return value
        if status == "present" and raw.get("level") is None and raw.get("value") is None:
            raise ValueError("reputation status 'present' needs a rating, grade, level or value")
        return _signal_value({k: raw[k] for k in ("level", "value") if k in raw} or None)
    return _signal_value(raw)


def reputation_band(score):
    if score is None:
        return "not_assessed"
    if score < 40:
        return "poor"
    if score < 60:
        return "mixed"
    if score < 80:
        return "good"
    return "excellent"


def score_reputation(signals, country=None, sector=None):
    """Separate sentiment degree, renormalized over assessed platforms only.

    Input forms (all equivalent):
      {"google_business_profile": {"rating": 4.6, "scale": 5}, ...}  (legacy)
      {"country": "US", "platforms": {"bbb": ..., "yelp": ...}}
      {"country": "BR", "sector": "travel", "tripadvisor": ...}
    Country may also come from evidence["country"] via assess().
    Absence / not-applicable-in-country / not-present: excluded, lowers
    only confidence, never any score. Confidence denominator is the
    applicable platform set for that country (+sector), so a Brazilian
    entity is never "missing" BBB and a US entity is never "missing"
    Reclame Aqui. Assessed evidence from another region still counts
    (evidence is evidence) and joins the denominator.
    """
    if signals is None:
        signals = {}
    if not isinstance(signals, dict):
        raise ValueError("reputation must be a JSON object")
    signals = dict(signals)
    nested_country = _norm_country(signals.pop("country", None))
    outer_country = _norm_country(country)
    if nested_country and outer_country and nested_country != outer_country:
        raise ValueError(f"conflicting country: {outer_country} vs {nested_country}")
    country = nested_country or outer_country
    nested_sector = _norm_sector(signals.pop("sector", None))
    outer_sector = _norm_sector(sector)
    if nested_sector and outer_sector and nested_sector != outer_sector:
        raise ValueError(f"conflicting sector: {outer_sector!r} vs {nested_sector!r}")
    sector = nested_sector or outer_sector
    nested = signals.pop("platforms", None)
    if nested is not None:
        if not isinstance(nested, dict):
            raise ValueError("reputation.platforms must be a JSON object")
        for k, v in nested.items():
            if k in signals:
                raise ValueError(f"duplicate reputation platform: {k}")
            signals[k] = v
    normalized = {}
    for key, value in signals.items():
        norm_key = (_fold(str(key).strip()).replace("-", "_")
                    .replace(" ", "_").replace(".", "_"))
        canon = REPUTATION_ALIASES.get(norm_key, norm_key)
        if canon not in REPUTATION_PLATFORMS:
            raise ValueError(f"unknown reputation signals: {[key]} "
                             f"(known: {sorted(REPUTATION_PLATFORMS)})")
        if canon in normalized:
            raise ValueError(f"duplicate reputation platform: {canon}")
        normalized[canon] = value
    if "review_platforms" in normalized and any(
            k not in REPUTATION_WEIGHTS for k in normalized):
        raise ValueError("legacy review_platforms bucket cannot be combined "
                         "with named platforms (same reviews counted twice); "
                         "name each platform instead")
    applicable = reputation_platforms_for(country, sector)
    assessed_all = {k: _reputation_value(v, platform=k) for k, v in normalized.items()}
    assessed_all = {k: v for k, v in assessed_all.items() if v is not None}
    # Employer sentiment (Glassdoor) is never silently mixed into customer
    # reputation: it only counts when sector="employer" is declared.
    excluded = [k for k in assessed_all
                if (REPUTATION_PLATFORMS[k]["category"] == "employer_reviews") != (sector == "employer")]
    assessed = {k: v for k, v in assessed_all.items() if k not in excluded}
    # denominator: applicable set UNION assessed outside it (foreign evidence
    # counts, but cannot manufacture confidence 1.0 on its own)
    denom_keys = list(dict.fromkeys(applicable + list(assessed)))
    denom = sum(REPUTATION_PLATFORMS[k]["weight"] for k in denom_keys)
    assessed_weight = sum(REPUTATION_PLATFORMS[k]["weight"] for k in assessed)
    weighted = sum(REPUTATION_PLATFORMS[k]["weight"] * v for k, v in assessed.items())
    score = round(100 * weighted / assessed_weight, 1) if assessed_weight else None
    detail = {}
    for name in denom_keys:
        meta = REPUTATION_PLATFORMS[name]
        raw = normalized.get(name)
        detail[name] = {"weight": meta["weight"], "value": assessed.get(name),
                        "name": meta["name"], "category": meta["category"],
                        "applicable": name in applicable,
                        "evidence": _signal_evidence(raw) if isinstance(raw, dict) else None,
                        "evidence_url": _sanitize_evidence_url(raw.get("evidence_url")) if isinstance(raw, dict) else None,
                        "assessed_at": _signal_date(raw),
                        "review_count": raw.get("review_count") if isinstance(raw, dict) else None}
    return {
        "score": score,
        "confidence": round(assessed_weight / denom, 3) if denom else 0.0,
        "band": reputation_band(score),
        "country": country,
        "sector": sector,
        "applicable_platforms": applicable,
        "assessed_platforms": sorted(assessed),
        "excluded_platforms": sorted(excluded),
        "signals": detail,
        "note": "External Reputation is review-platform sentiment, reported "
                "separately; it does not enter the Veracity Weight. Absence "
                "from a platform, or a platform not operating in the "
                "entity's country, is unknown/not-applicable (excluded), "
                "never a penalty.",
    }


def forgery_band(score):
    if score is None:
        return "insufficient_evidence"
    if score < 25:
        return "low"
    if score < 50:
        return "mixed"
    if score < 75:
        return "elevated"
    return "high"


def assess(evidence, as_of=None):
    if not isinstance(evidence, dict):
        raise ValueError("evidence must be a JSON object")
    unknown = set(evidence) - {"entity", "claim_topic", "site", "author",
        "forgery", "reputation", "country", "sector", "_extraction", "assessed_at"}
    if unknown:
        raise ValueError(f"unknown evidence keys: {sorted(unknown)}")
    entity = _clean_text(evidence.get("entity"), "entity")
    if entity and " " not in entity and ("?" in entity or "#" in entity):
        entity = entity.split("?")[0].split("#")[0] or None
    if entity and "://" in entity:
        # An entity pasted as a URL must not echo credentials/query tokens.
        entity = _sanitize_url(entity) if entity.lower().startswith(
            ("http://", "https://")) else entity.split("://", 1)[0].lower() + "://" + \
            entity.split("://", 1)[1].split("@")[-1].split("?")[0].split("#")[0]
    claim_topic = _clean_text(evidence.get("claim_topic"), "claim_topic")
    assessed_at = evidence.get("assessed_at")
    if assessed_at is not None:
        assessed_at = _parse_date(assessed_at, "assessed_at")
    if evidence.get("_extraction") is not None and not isinstance(evidence["_extraction"], str):
        raise ValueError("_extraction must be a string")
    site = score_stage(evidence.get("site"), SITE_WEIGHTS)
    author = score_stage(evidence.get("author"), AUTHOR_WEIGHTS)
    forgery = score_stage(evidence.get("forgery"), FORGERY_WEIGHTS)
    enough = (
        site["score"] is not None
        and author["score"] is not None
        and site["confidence"] >= 0.5
        and author["confidence"] >= 0.5
    )
    veracity = round(math.sqrt(site["score"] * author["score"]), 1) if enough else None
    veracity_range = ([round(math.sqrt(site["score_range"][0] * author["score_range"][0]), 1),
                       round(math.sqrt(site["score_range"][1] * author["score_range"][1]), 1)]
                      if enough else None)
    reputation = score_reputation(evidence.get("reputation"),
        country=evidence.get("country"), sector=evidence.get("sector"))
    warnings = []
    if enough and min(site["confidence"], author["confidence"]) < 0.75:
        warnings.append("Veracity Weight published on partial evidence "
                        f"(site confidence {site['confidence']}, author {author['confidence']}): "
                        "unassessed signals could move it either way.")
    if author["signals"]["topical_experience_match"]["value"] is not None and not claim_topic:
        warnings.append("Topical experience was assessed without a claim_topic: "
                        "topical match is meaningless without the topic.")
    if not entity:
        warnings.append("No entity named: score cannot be attributed or appealed.")
    if reputation["excluded_platforms"]:
        warnings.append("Employer-sentiment platforms excluded from customer "
                        f"reputation: {', '.join(reputation['excluded_platforms'])} "
                        "(declare sector='employer' to assess them).")
    low_volume = [k for k, v in reputation["signals"].items()
                  if v["value"] is not None and v.get("review_count") is not None and v["review_count"] < 10]
    if low_volume:
        warnings.append(f"Reputation from fewer than 10 reviews on: {', '.join(low_volume)}.")
    if assessed_at and as_of:
        as_of_date = datetime.date.fromisoformat(_parse_date(as_of, "as_of"))
        age = (as_of_date - datetime.date.fromisoformat(assessed_at)).days
        if age < 0:
            raise ValueError("assessed_at is after as_of")
        if age > 180:
            warnings.append(f"Evidence is {age} days old: re-verify before publishing.")
    elif assessed_at and datetime.date.fromisoformat(assessed_at) > datetime.date.today():
        warnings.append("assessed_at is in the future: check the evidence date.")
    if enough and not assessed_at:
        warnings.append("No assessed_at date: undated evidence cannot be aged or re-verified on schedule.")
    _ref_date = (datetime.date.fromisoformat(_parse_date(as_of, "as_of")) if as_of
                 else datetime.date.today())
    _dated = [(f"{stage}.{name}", sig.get("assessed_at"))
              for stage, res in (("site", site), ("author", author), ("forgery", forgery))
              for name, sig in res["signals"].items()]
    _dated += [(f"reputation.{name}", sig.get("assessed_at"))
               for name, sig in reputation["signals"].items()]
    for _label, _when in _dated:
        if _when:
            _age = (_ref_date - datetime.date.fromisoformat(_when)).days
            if _age < 0:
                warnings.append(f"Signal {_label} assessed_at is in the future: check the evidence date.")
            elif _age > 180:
                warnings.append(f"Signal {_label} evidence is {_age} days old (stale): re-verify before publishing.")
    if assessed_at:
        _late = [label for label, when in _dated
                 if when and when > assessed_at]
        if _late:
            warnings.append("Signal evidence dated after the assessment date: "
                            + ", ".join(_late) + ".")
    corroborated_no_evidence = [
        f"{stage}.{name}" for stage, result_stage in
        (("site", site), ("author", author), ("forgery", forgery))
        for name, sig in result_stage["signals"].items()
        if sig["value"] == 1.0 and not sig.get("evidence") and not sig.get("evidence_url")]
    if corroborated_no_evidence:
        warnings.append("Corroborated signals without an evidence reference "
                        f"(not auditable/appealable): {', '.join(corroborated_no_evidence)}.")
    if reputation["score"] is not None and reputation["confidence"] < 0.5:
        warnings.append("External Reputation published on partial platform coverage "
                        f"(confidence {reputation['confidence']}): provisional sentiment, "
                        "not a settled reputation degree.")
    rep_no_evidence = [k for k in reputation["assessed_platforms"]
                       if not reputation["signals"][k].get("evidence")
                       and not reputation["signals"][k].get("evidence_url")]
    if rep_no_evidence:
        warnings.append("Assessed reputation platforms without an evidence reference "
                        f"(not auditable/appealable): {', '.join(rep_no_evidence)}.")
    if reputation["assessed_platforms"] and not reputation["country"]:
        warnings.append("Reputation assessed without a country: legacy applicable set used; "
                        "declare country for the regional platform set.")
    # Simulated-calibration finding (2026-12-16, docs/CALIBRATION-SIMULATED.md):
    # a declared-everything SEO farm scores VW 50, indistinguishable from a
    # small expert blog on VW alone; only Forgery Risk separates them. So
    # (a) the audit warning fires from the elevated band (>=50), not only
    # high, and (b) a separate risk_adjusted_weight is published for
    # citation weighting. VW itself is unchanged (eeat-weights/v1).
    risk_adjusted = (round(veracity * (1 - forgery["score"] / 100), 1)
                     if enough and forgery["confidence"] >= 0.5
                     and forgery["score"] is not None else None)
    if enough and forgery["confidence"] >= 0.5 and forgery["score"] is not None and forgery["score"] >= 50:
        band_word = "High" if forgery["score"] >= 75 else "Elevated"
        warnings.append(f"{band_word} Forgery Risk beside a published Veracity Weight: "
                        "audit the cluster before trusting this citation; "
                        "use risk_adjusted_weight, not the raw weight, for weighting.")
    return {
        "weights_version": WEIGHTS_VERSION,
        "eeat_weights_version": WEIGHTS_VERSION,
        "entity": entity,
        "claim_topic": claim_topic,
        "assessed_at": assessed_at,
        "warnings": warnings,
        "veracity_confidence": round(min(site["confidence"], author["confidence"]), 3) if enough else None,
        "site_eeat": site,
        "author_eeat": author,
        "veracity_weight": veracity,
        "veracity_weight_range": veracity_range,
        "risk_adjusted_weight": risk_adjusted,
        "external_reputation": reputation,
        "status": "complete" if enough else "insufficient_evidence",
        "verification_status": "complete" if enough else "insufficient_evidence",
        "forgery_risk": {
            "score": forgery["score"],
            "confidence": forgery["confidence"],
            "band": forgery_band(forgery["score"]) if forgery["confidence"] >= 0.5 else "insufficient_evidence",
            "signals": forgery["signals"],
        },
        "note": "Veracity Weight measures verifiability, not truth, ranking or citation guarantees.",
    }


def trust_weighted_share(citations, total_answers):
    """citations: list of veracity weights (0..100 or None)."""
    if isinstance(total_answers, bool) or not isinstance(total_answers, int) or not 0 < total_answers <= 10**9:
        raise ValueError("total_answers must be a positive integer")
    if not isinstance(citations, list) or len(citations) > total_answers:
        raise ValueError("citations must be a list no longer than total_answers")
    for c in citations:
        if c is not None and (isinstance(c, bool) or not isinstance(c, (int, float)) or not 0 <= c <= 100 or not math.isfinite(float(c))):
            raise ValueError("veracity weights must be numbers 0..100 or null")
    # Wilson 95% interval for the raw share (docs/METHODOLOGY.md): a share
    # without n and CI is not publishable evidence.
    _z = 1.959964
    _phat = len(citations) / total_answers
    _denom = 1 + _z * _z / total_answers
    _centre = (_phat + _z * _z / (2 * total_answers)) / _denom
    _half = _z * math.sqrt(_phat * (1 - _phat) / total_answers
                           + _z * _z / (4 * total_answers ** 2)) / _denom
    wilson = [round(max(0.0, _centre - _half), 4), round(min(1.0, _centre + _half), 4)]
    known = [c for c in citations if c is not None]
    unknown_n = len(citations) - len(known)
    # Unknown weight is not zero weight: report the interval, not a point
    # estimate that silently treats unassessed citations as worthless.
    return {
        "raw_citation_share": round(len(citations) / total_answers, 4),
        "raw_citation_share_wilson95": wilson,
        "trust_weighted_citation_share": round(sum(c / 100 for c in known) / total_answers, 4),
        "trust_weighted_citation_share_max": round(
            (sum(c / 100 for c in known) + unknown_n) / total_answers, 4),
        "weight_coverage": round(len(known) / len(citations), 4) if citations else None,
        "citations": len(citations),
        "citations_with_weight": len(known),
        "total_answers": total_answers,
        "note": "trust_weighted_citation_share is the lower bound (unknown "
                "weights counted as 0); _max counts them as 100. Publish both "
                "with weight_coverage until coverage is complete.",
    }


_VOID_TAGS = {"meta", "link", "base", "br", "img", "input", "hr",
              "source", "wbr", "col", "embed", "track", "area"}


_HIDDEN_CLASSES = {"hidden", "sr-only", "visually-hidden", "visuallyhidden",
                   "invisible", "d-none", "screen-reader-only", "a11y-hidden"}


def _is_hidden(attrs):
    style = re.sub(r"\s+", "", (attrs.get("style") or "").lower())
    classes = set((attrs.get("class") or "").lower().split())
    offscreen = bool(re.search(r"(left|top|text-indent):-\d{3,}", style))
    return ("hidden" in attrs or "display:none" in style
            or "content-visibility:hidden" in style
            or "opacity:.0" in style or "transform:scale(0)" in style
            or ("width:0" in style and "height:0" in style)
            or "visibility:hidden" in style or "visibility:collapse" in style
            or "opacity:0" in style or "font-size:0" in style
            or "color:transparent" in style
            or "clip-path:inset(100%)" in style or offscreen
            or bool(classes & _HIDDEN_CLASSES)
            or (attrs.get("aria-hidden") or "").lower() == "true")


class _Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.author_metas = []
        self.article_author_metas = []
        self.rel_author_links = []
        self.rel_me_links = []
        self.base_href = None
        self.jsonld = []
        self._in_jsonld = False
        self._buf = []
        self._template_depth = 0
        self._stack = []  # (tag, hidden) ancestors: a link inside a
        # display:none container is not rendered page evidence either

    def handle_starttag(self, tag, attrs):
        a = {}
        for k, v in attrs:  # browsers keep the FIRST duplicate attribute
            a.setdefault(k, v)
        if tag in ("template", "noscript"):
            self._template_depth += 1
            return
        if self._template_depth:
            return  # template content is not rendered page evidence
        hidden = _is_hidden(a) or any(h for _, h in self._stack)
        if tag not in _VOID_TAGS:
            self._stack.append((tag, hidden))
        if hidden:
            return
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
            if "author" in (a.get("rel") or "").lower().split():
                self.rel_author_links.append(a["href"])
        elif tag == "link" and a.get("href") \
                and "author" in (a.get("rel") or "").lower().split():
            self.rel_author_links.append(a["href"])
            self.links.append(a["href"])
        elif tag == "link" and a.get("href") \
                and "me" in (a.get("rel") or "").lower().split():
            self.rel_me_links.append(a["href"])
            self.links.append(a["href"])
        elif tag == "meta" and (a.get("name") or a.get("property") or "").lower() in (
                "author", "dc.creator", "dcterms.creator", "citation_author"):
            if a.get("content"):
                self.author_metas.append(a["content"])
        elif tag == "meta" and (a.get("property") or a.get("name") or "").lower() == "article:author":
            if a.get("content"):
                self.article_author_metas.append(a["content"])
        elif tag == "base" and a.get("href") and self.base_href is None:
            self.base_href = a["href"]
        elif tag == "script" and (a.get("type") or "").strip().lower().startswith("application/ld+json"):
            self._in_jsonld, self._buf = True, []

    def handle_data(self, data):
        if self._in_jsonld:
            self._buf.append(data)

    def handle_endtag(self, tag):
        if tag in ("template", "noscript") and self._template_depth:
            self._template_depth -= 1
            return
        if self._template_depth:
            return
        # pop to the matching open tag (tolerates malformed nesting)
        for i in range(len(self._stack) - 1, -1, -1):
            if self._stack[i][0] == tag:
                del self._stack[i:]
                break
        if tag == "script" and self._in_jsonld:
            self.jsonld.append("".join(self._buf))
            self._in_jsonld = False


_GENERIC_AUTHORS = {"anonymous", "anonimo", "admin", "administrator",
                    "unknown", "author", "autor", "editor", "staff", "equipe",
                    "redacao", "webmaster", "user", "guest", "team", "time",
                    "writer", "jornalista", "colunista", "contributor",
                    "colaborador", "publisher", "newsroom", "desk", "redaktion", "redaccion",
                    "redazione", "redactie", "equipo", "autorzy", "auteur",
                    "作者", "автор", "著者", "editorial", "news", "board", "conselho",
                    "ai", "assistant", "assistente", "chatgpt", "gpt", "bot",
                    "robo", "inteligencia", "artificial", "dr", "dra", "prof",
                    "profa", "mr", "mrs", "ms", "sr", "sra", "informacoes"}
_SOCIAL_HOSTS = ("facebook.com", "instagram.com", "twitter.com", "x.com",
                 "youtube.com", "tiktok.com", "linkedin.com", "wa.me", "t.me")
# Hosts whose links are infrastructure, not primary sources: trackers, ads,
# CDNs, shorteners (destination unknown), profile registries.
_NON_SOURCE_HOSTS = ("google-analytics.com", "googletagmanager.com",
                     "doubleclick.net", "googlesyndication.com",
                     "googleadservices.com", "facebook.net", "cdn.jsdelivr.net",
                     "unpkg.com", "cdnjs.cloudflare.com", "fonts.googleapis.com",
                     "fonts.gstatic.com", "bit.ly", "tinyurl.com", "t.co",
                     "goo.gl", "ow.ly", "buff.ly", "rebrand.ly", "shorturl.at",
                     "orcid.org", "lattes.cnpq.br", "scholar.google.com",
                     "google.com", "bing.com", "duckduckgo.com", "yahoo.com",
                     "amazon.com", "ebay.com", "wikipedia.org", "wikimedia.org",
                     "archive.org", "webcache.googleusercontent.com")
_SECOND_LEVEL_SUFFIXES = {"co.uk", "org.uk", "gov.uk", "ac.uk", "com.br",
                          "org.br", "gov.br", "com.au", "co.nz", "co.za",
                          "com.mx", "com.ar", "co.jp", "or.jp", "ne.jp",
                          "ac.jp", "co.kr", "com.cn", "com.tw", "com.hk",
                          "com.sg", "com.my", "co.in", "co.id", "com.ph",
                          "com.vn", "com.pk", "com.bd", "com.np", "com.lk",
                          "com.eg", "com.sa", "com.ae", "com.qa", "com.kw",
                          "com.tr", "com.ua", "com.co", "com.pe", "com.cl",
                          "com.uy", "com.py", "com.bo", "com.ec", "com.ve"}
# Private suffixes: each subdomain is a different publisher.
_PRIVATE_SUFFIXES = {"github.io", "gitlab.io", "blogspot.com", "wordpress.com",
                     "medium.com", "substack.com", "s3.amazonaws.com",
                     "netlify.app", "vercel.app", "pages.dev", "workers.dev",
                     "herokuapp.com", "firebaseapp.com", "web.app",
                     "azurewebsites.net", "cloudfront.net", "r2.dev"}


def _norm_host(host):
    return (host or "").lower().rstrip(".").removeprefix("www.")


_CCTLD_CATEGORIES = {"gov", "edu", "ac", "co", "org", "com", "net", "mil",
                     "jus", "leg", "mp", "def", "art", "blog", "etc", "adm",
                     "adv", "arq", "bio", "cim", "cng", "cnt", "ecn", "eng",
                     "esp", "far", "fm", "fot", "fst", "ggf", "ind", "inf",
                     "jor", "lel", "mat", "med", "mus", "not", "nts", "odo",
                     "ppg", "pro", "psc", "psi", "qsl", "rec", "slg", "srv",
                     "tmp", "trd", "tur", "tv", "vet", "zlg"}


def _registrable(host):
    host = _norm_host(host)
    try:
        ipaddress.ip_address(host)
        return host  # an IP is its own registrable identity, not "1.10"
    except ValueError:
        pass
    labels = host.split(".")
    if len(labels) >= 3 and ".".join(labels[-2:]) in (_SECOND_LEVEL_SUFFIXES | _PRIVATE_SUFFIXES):
        return ".".join(labels[-3:])
    if len(labels) >= 3 and len(labels[-1]) == 2 and labels[-2] in _CCTLD_CATEGORIES:
        return ".".join(labels[-3:])  # e.g. court.jus.br, uni.edu.pt
    return ".".join(labels[-2:]) if len(labels) >= 2 else host


def _sanitize_url(url):
    parts = urlparse(url)
    if parts.scheme.lower() not in ("http", "https") or not parts.netloc:
        return None
    try:
        port = parts.port
    except ValueError:
        raise ValueError(f"url has an invalid port: {url!r}")
    clean = urlunparse((parts.scheme.lower(),
                        _netloc(parts.hostname, port), parts.path, "", "", ""))
    return _clean_text(clean, "entity", limit=500)


def _fold(text):
    """Lowercase + strip accents for language-tolerant matching."""
    return "".join(c for c in unicodedata.normalize("NFKD", text.lower())
                   if not unicodedata.combining(c))


def _path_tokens(path):
    return [t for t in re.split(r"[^\w]+", _fold(unquote(path)).replace("_", " "),
                                 flags=re.UNICODE) if t]


def _tokens_match(tokens, needles):
    """Needle = phrase; match as contiguous path tokens, never substring:
    /about-us matches 'about', /aboutxyz and /contactless do not."""
    for needle in needles:
        nt = _path_tokens(needle)
        if nt and any(tokens[i:i + len(nt)] == nt
                      for i in range(len(tokens) - len(nt) + 1)):
            return True
    return False


def _orcid_valid(segment):
    if not re.fullmatch(r"\d{4}-\d{4}-\d{4}-\d{3}[\dXx]", segment):
        return False
    total = 0
    for ch in segment.replace("-", "")[:-1]:
        total = (total + int(ch)) * 2
    check = (12 - (total % 11)) % 11
    expected = "X" if check == 10 else str(check)
    return segment[-1].upper() == expected


def _profile_url(url):
    """True for a public track-record profile URL (LinkedIn/ORCID/Lattes/Scholar)."""
    if not isinstance(url, str):
        return False
    text = url.strip()
    parts = urlparse(text)
    if parts.scheme and parts.scheme.lower() not in ("http", "https"):
        return False
    if not parts.hostname and not text.startswith("/"):
        parts = urlparse("//" + text)  # sameAs values are often scheme-less
    host = _norm_host(parts.hostname)
    segments = [seg for seg in parts.path.split("/") if seg]
    if (host == "linkedin.com" or host.endswith(".linkedin.com")) \
            and len(segments) >= 2 and segments[0].lower() == "in" \
            and len(unquote(segments[1])) >= 3 \
            and any(c.isalnum() for c in unquote(segments[1])):
        return True
    if host == "orcid.org" and segments and _orcid_valid(segments[0]):
        return True
    if (host == "lattes.cnpq.br" or host.endswith(".lattes.cnpq.br")) \
            and segments and re.fullmatch(r"\d{16}", segments[-1]):
        return True
    return bool(re.fullmatch(r"scholar\.google\.(com|com\.[a-z]{2}|co\.[a-z]{2}|[a-z]{2})", host)
                and segments == ["citations"] and parse_qs(parts.query).get("user"))


def extract_html_signals(html, url=""):
    """Conservative extraction: anything found on the page itself is at most
    'declared' (0.5). Corroboration always requires independent evidence.
    Signals match on parsed host + path tokens only -- a query string, a
    javascript: href, a look-alike host, a hidden/template link or a path
    substring (/aboutxyz) cannot manufacture identity or credentials.
    An author-page link proves an authorship system, not credentials:
    credentials need an external public track-record profile."""
    if not isinstance(html, str):
        raise ValueError("html must be a string")
    url = url or ""
    if not isinstance(url, str):
        raise ValueError("url must be a string")
    page = _Page()
    page.feed(html)
    own_host = _norm_host(urlparse(url).hostname)
    own_reg = _registrable(own_host) if own_host else None
    # <base href> re-targets relative links; honour it instead of assuming
    # they belong to the page's own domain.
    base_host = _norm_host(urlparse(page.base_href).hostname) if page.base_href else None

    parsed = []
    for href in page.links:
        href = href.strip().replace("\t", "").replace("\r", "").replace("\n", "")
        if not href or "\\" in href or any(ord(c) < 32 for c in href):
            continue  # backslash/control tricks browsers reinterpret
        parts = urlparse(href)
        if parts.scheme and parts.scheme.lower() not in ("http", "https"):
            continue  # javascript:, data:, mailto:, tel: prove nothing
        if not parts.path and not parts.netloc:
            continue  # fragment-only
        parsed.append(parts)

    def link_reg(parts):
        host = _norm_host(parts.hostname)
        if host:
            return _registrable(host)
        return _registrable(base_host) if base_host else own_reg

    def same_site_path(*needles):
        # Segment equality, not token-anywhere: /sobre (about page) counts,
        # /sobre-o-produto (about the product) and /equipe-de-vendas do not
        # prove identity transparency. A trailing .html/.php is ignored.
        needle_tokens = [_path_tokens(n) for n in needles]
        for parts in parsed:
            reg = link_reg(parts)
            if own_reg and reg != own_reg:
                continue
            if not own_reg and (parts.hostname or base_host):
                continue  # no page URL: absolute/base-retargeted link is
                # not provably the page's own site
            segments = [seg for seg in parts.path.split("/") if seg]
            if len(segments) > 3:
                continue
            if segments and (_fold(unquote(segments[0])) in (
                    "category", "categories", "tag", "tags", "categoria",
                    "categorias", "etiqueta", "topic", "topics", "archive",
                    "arquivo", "search", "busca", "author-archive")
                    or segments[0].isdigit()):
                continue  # /category/about is an archive, not an about page
            for segment in segments[:2]:
                tokens = _path_tokens(segment)
                if tokens and tokens[-1] in ("html", "htm", "php", "aspx", "jsp"):
                    tokens = tokens[:-1]
                if tokens and tokens in needle_tokens:
                    return True
        return False

    def profile_link():
        for parts in parsed:
            host = _norm_host(parts.hostname)
            segments = [seg for seg in parts.path.split("/") if seg]
            if (host == "linkedin.com" or host.endswith(".linkedin.com")) \
                    and len(segments) >= 2 and segments[0].lower() == "in" \
                    and len(unquote(segments[1])) >= 3 \
                    and any(c.isalnum() for c in unquote(segments[1])):
                return True
            if host == "orcid.org" and segments and _orcid_valid(segments[0]):
                return True
            if (host == "lattes.cnpq.br" or host.endswith(".lattes.cnpq.br")) \
                    and segments and re.fullmatch(r"\d{16}", segments[-1]):
                return True
            if re.fullmatch(r"scholar\.google\.(com|com\.[a-z]{2}|co\.[a-z]{2}|[a-z]{2})", host) \
                    and segments == ["citations"] \
                    and parse_qs(parts.query).get("user"):
                return True
        return False

    declared, absent = "declared", "unknown"  # one page cannot prove absence

    def named_author(value):
        if isinstance(value, str):
            name = value.strip()
            if not name or "@" in name or "://" in name or name.lower().startswith("www."):
                return False
            words = re.findall(r"[^\W\d_]+", _fold(name), flags=re.UNICODE)
            while words and words[0] in ("by", "por", "written", "escrito",
                                         "escrita", "texto", "reportagem"):
                words = words[1:]  # "By Staff" / "Por Equipe..." bylines
            if sum(len(w) for w in words) < 2:
                return False  # "X", "12345" are not a named author
            stop = {"de", "da", "do", "das", "dos", "the", "of", "and", "e",
                    "la", "el", "los", "las", "y", "von", "van", "der", "den",
                    "di", "del", "della", "le", "les", "du", "des"}
            if all(w in _GENERIC_AUTHORS or w in stop for w in words):
                return False  # "Anonymous Author", "Equipe de Redação", ...
            meaningful = [w for w in words if len(w) >= 3
                          and w not in _GENERIC_AUTHORS and w not in stop]
            if not meaningful:
                return False  # "Dr", "Equipe do G1", "Redação G1": no named person
            return True
        if isinstance(value, dict):
            if value.get("name"):
                return named_author(value.get("name"))
            ref = value.get("@id")  # Yoast/RankMath: author is a @graph Person
            if isinstance(ref, str) and ref in id_map:
                return named_author(id_map[ref].get("name"))
            return False
        if isinstance(value, list):
            return any(named_author(v) for v in value)
        return False

    jsonld_author = False
    jsonld_profile_urls = []
    id_map = {}
    all_candidates = []
    for raw in page.jsonld:
        try:
            data = json.loads(raw)
        except (ValueError, RecursionError):
            continue
        roots = data if isinstance(data, list) else [data]
        for root in roots:
            if isinstance(root, dict):
                all_candidates.append(root)
                graph = root.get("@graph")
                if isinstance(graph, list):
                    all_candidates.extend(g for g in graph if isinstance(g, dict))
                main = root.get("mainEntity")
                if isinstance(main, dict):
                    all_candidates.append(main)
    for node in all_candidates:
        if isinstance(node.get("@id"), str):
            id_map[node["@id"]] = node
    _NON_ARTICLE = {"comment", "review", "aggregaterating", "rating"}
    _ARTICLE_TYPES = {"article", "newsarticle", "blogposting", "webpage",
                      "creativework", "report", "scholarlyarticle",
                      "techarticle", "socialmediaposting",
                      "discussionforumposting", "liveblogposting",
                      "analysisnewsarticle", "opinionnewsarticle",
                      "reportagenewsarticle", "satiricalarticle",
                      "medicalscholarlyarticle", "book", "chapter",
                      "thesis", "recipe", "howto", "faqpage", "qapage",
                      "dataset", "softwareapplication"}
    def _author_nodes(value):
        if isinstance(value, dict):
            if isinstance(value.get("@id"), str) and value["@id"] in id_map \
                    and not value.get("name"):
                yield id_map[value["@id"]]
            else:
                yield value
        elif isinstance(value, list):
            for v in value:
                yield from _author_nodes(v)
    for node in all_candidates:
        types = node.get("@type")
        types = [types] if isinstance(types, str) else (types or [])
        lowered = {str(t).lower() for t in types}
        if lowered & _NON_ARTICLE:
            continue  # a comment/review author is not the article author
        if lowered and not lowered & _ARTICLE_TYPES:
            continue  # WebSite/Organization/Person author is not article authorship
        if named_author(node.get("author")):
            jsonld_author = True
            for author_node in _author_nodes(node.get("author")):
                for field in ("sameAs", "url"):
                    vals = author_node.get(field)
                    vals = [vals] if isinstance(vals, str) else (vals or [])
                    jsonld_profile_urls.extend(v for v in vals if isinstance(v, str))
    author_named = (any(named_author(m) for m in page.author_metas)
                    or any(named_author(m) for m in page.article_author_metas)
                    or jsonld_author)
    profiles = profile_link() or any(
        _profile_url(u) for u in jsonld_profile_urls + page.rel_me_links)
    author_page = same_site_path(
        "author", "autor", "authors", "autores", "autores convidados",
        "auteurs", "autori", "verfasser", "colunista", "colunistas",
        "columnist", "columnists", "cronistas", "作者", "авторы")
    # article:author / rel=author pointing at an author page proves an
    # authorship system (declared), never identity or credentials by itself.
    og_author_page = any(
        _tokens_match(_path_tokens(urlparse(m).path),
                      ("author", "autor", "authors", "autores"))
        for m in page.article_author_metas if "://" in m or m.startswith("/"))
    rel_author = bool(page.rel_author_links)
    external = set()
    for parts in parsed:
        host = _norm_host(parts.hostname) or (base_host if not parts.hostname else None)
        if not host:
            continue
        reg = _registrable(host)
        if own_reg and reg == own_reg:
            continue
        if any(host == d or host.endswith("." + d)
               for d in _SOCIAL_HOSTS + _NON_SOURCE_HOSTS):
            continue
        external.add(reg)
    site = {
        "identity_transparency": declared if same_site_path(
            "about", "about us", "sobre", "quem somos", "quemsomos",
            "contact", "contact us", "contato",
            "fale conosco", "institucional", "nossa historia", "sobre nos",
            "expediente", "redacao", "masthead", "impressum",
            "mentions legales", "aviso legal", "chi siamo", "over ons",
            "team", "equipe", "acerca de", "sobre nosotros", "contacto",
            "equipo", "quienes somos", "redaccion", "kontakt", "uber uns",
            "ueber uns", "redaktion", "a propos", "qui sommes nous",
            "contatti", "redazione", "redactie", "关于我们", "联系我们",
            "о нас", "контакты") else absent,
        "editorial_policy_corrections": declared if same_site_path(
            "correction", "corrections", "corrections policy",
            "correction policy", "correcao", "correcoes", "errata",
            "correcciones", "korrektur", "korrekturen", "rectifications",
            "rettifiche", "correcties", "editorial policy",
            "politica editorial", "politica de correcoes",
            "code of ethics", "codigo de etica", "codigo deontologico",
            "press code", "更正") else absent,
        "primary_sources": declared if len(external) >= 3 else absent,
        "authorship_system": declared if (author_named or profiles or author_page
                                          or og_author_page or rel_author) else absent,
        "security_compliance_ux": declared if (
            urlparse(url).scheme.lower() == "https"
            and same_site_path("privacy", "privacy policy", "privacidade",
                               "politica de privacidade", "privacidad",
                               "datenschutz", "confidentialite",
                               "protecao de dados", "proteccion de datos",
                               "data protection", "隐私政策",
                               "политика конфиденциальности")) else absent,
        # topical history / external corroboration cannot be judged from one page
    }
    author = {
        "identity_verifiable": declared if author_named else absent,
        "credentials_corroborated": declared if profiles else absent,
    }
    return {"entity": _sanitize_url(url) if url else None, "site": site, "author": author,
            "_extraction": "declared-level only; corroborate independently before publishing a score"}


RECOMMENDATIONS = {
    "identity_transparency": "Publish legal entity, ownership and contact pages.",
    "editorial_policy_corrections": "Publish an editorial policy and a visible corrections process.",
    "primary_sources": "Cite primary sources for factual claims, in context.",
    "topical_consistency_history": "Build a consistent topical archive over time.",
    "authorship_system": "Name authors on articles and link to author pages.",
    "security_compliance_ux": "Serve HTTPS and publish privacy/compliance information.",
    "external_corroboration": "Earn independent corroboration (citations, references, listings).",
    "identity_verifiable": "Use a real, named author (or named responsible editor).",
    "credentials_corroborated": "Link a public study/work track record (e.g. LinkedIn, ORCID, Lattes, institutional page).",
    "topical_experience_match": "Match the author to the topic they demonstrably know.",
    "publication_history": "Keep a public, dated publication history.",
    "external_recognition": "Seek independent recognition in the field.",
    "transparency": "Disclose affiliations, conflicts and methods.",
}


def recommendations(result):
    """Actionable fix list: weakest assessed signals first, then unknowns."""
    fixes = []
    for stage in ("site_eeat", "author_eeat"):
        for name, sig in result[stage]["signals"].items():
            if sig["value"] is None:
                fixes.append((2, -sig["weight"], name, f"Assess (unknown today): {RECOMMENDATIONS[name]}"))
            elif sig["value"] < 1.0:
                fixes.append((sig["value"], -sig["weight"], name, RECOMMENDATIONS[name]))
    # Reputation: only a present-but-poor rating is actionable. Absence from
    # a platform is never a "fix" — not being on Reclame Aqui / Google
    # Business Profile must not read as a defect.
    for name, sig in result.get("external_reputation", {}).get("signals", {}).items():
        if sig["value"] is not None and sig["value"] < 0.6:
            fixes.append((sig["value"], 0, name, f"Reputation (separate from veracity): respond to and "
                                   f"resolve complaints on {name.replace('_', ' ')}."))
    return [text for *_, text in sorted(fixes)]


def format_text(result):
    lines = [f"Open Citation Share — E-E-A-T verification ({result['weights_version']})"]
    if result.get("entity") or result.get("claim_topic"):
        lines.append(f"Entity: {result.get('entity') or '(unnamed)'}"
                     + (f" | topic: {result['claim_topic']}" if result.get("claim_topic") else ""))
    if result.get("assessed_at"):
        lines.append(f"Assessed: {result['assessed_at']}")
    for label, key in (("Site E-E-A-T", "site_eeat"), ("Author E-E-A-T", "author_eeat")):
        st = result[key]
        score = ("insufficient evidence" if st["score"] is None else
                 f"{st['score']}/100" + (" (provisional)" if st["confidence"] < 0.5 else ""))
        lines.append(f"{label}: {score} (confidence {st['confidence']})")
    vw = result["veracity_weight"]
    lines.append(f"Veracity Weight: {'not published (insufficient evidence)' if vw is None else str(vw) + '/100'}")
    vw_range = result.get("veracity_weight_range")
    if vw is not None and vw_range and vw_range[1] - vw_range[0] > 0:
        lines.append(f"Veracity Weight range if unknowns resolve absent..corroborated: "
                     f"{vw_range[0]}–{vw_range[1]}/100")
    fr = result["forgery_risk"]
    show = fr["score"] is not None and fr["band"] != "insufficient_evidence"
    lines.append(f"Forgery Risk: {fr['band']}" + (f" ({fr['score']}/100)" if show else ""))
    raw = result.get("risk_adjusted_weight")
    if raw is not None:
        lines.append(f"Risk-Adjusted Weight (VW discounted by Forgery Risk): {raw}/100")
    rep = result.get("external_reputation") or {}
    if rep.get("score") is None:
        lines.append("External Reputation (separate degree): not assessed "
                     "(absence from review platforms is not a penalty)")
    else:
        where = f", {rep['country']}" if rep.get("country") else ""
        lines.append(f"External Reputation (separate degree): {rep['score']}/100 "
                     f"({rep['band']}{' provisional' if rep['confidence'] < 0.5 else ''}, "
                     f"confidence {rep['confidence']}{where}) — "
                     "sentiment only, not part of Veracity Weight")
    for warning in result.get("warnings") or []:
        lines.append(f"Warning: {warning}")
    fixes = recommendations(result)
    if fixes:
        lines.append("What to fix first:")
        lines += [f"  - {f}" for f in fixes[:6]]
    lines.append(result["note"])
    return "\n".join(lines)


_MAX_INPUT_BYTES = 5_000_000


def _load_json(raw):
    raw = raw.lstrip("\ufeff")
    def no_dupes(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj:
                raise ValueError(f"duplicate JSON key: {k!r}")
            obj[k] = v
        return obj
    def no_constants(name):
        raise ValueError(f"non-finite JSON constant not allowed: {name}")
    if len(raw.encode("utf-8", "ignore")) > _MAX_INPUT_BYTES:
        raise ValueError("input too large (5 MB cap)")
    return json.loads(raw, object_pairs_hook=no_dupes, parse_constant=no_constants)


def _read_input(path):
    # Read at most cap+1 bytes: checking size after reading a huge file
    # whole would defeat the cap.
    if path == "-":
        data = sys.stdin.buffer.read(_MAX_INPUT_BYTES + 1)
    else:
        with open(path, "rb") as fh:
            data = fh.read(_MAX_INPUT_BYTES + 1)
    if len(data) > _MAX_INPUT_BYTES:
        raise ValueError("input too large (5 MB cap)")
    return data.decode("utf-8-sig")


def main(argv=None):
    p = argparse.ArgumentParser(description="Two-stage E-E-A-T verification (site + author)")
    src = p.add_mutually_exclusive_group()
    src.add_argument("--evidence", help="JSON file with site/author/forgery evidence")
    src.add_argument("--html", help="local HTML file to extract declared signals from")
    p.add_argument("--url", default="", help="page URL (for HTTPS signal / entity label)")
    src.add_argument("--citations", help="JSON file: {'total_answers': N, 'veracity_weights': [...]}")
    p.add_argument("--format", choices=("json", "text"), default="json", help="output format (default json)")
    p.add_argument("--as-of", default=None, help="ISO date to judge evidence staleness against")
    p.add_argument("--version", action="version", version=f"eeat_checker {WEIGHTS_VERSION}")
    args = p.parse_args(argv)

    if args.url and not args.html:
        p.error("--url only applies with --html")
    if args.as_of and args.citations:
        p.error("--as-of only applies with --evidence/--html")
    try:
        if args.citations:
            data = _load_json(_read_input(args.citations))
            if not isinstance(data, dict):
                raise ValueError("citations file must be a JSON object")
            unknown = set(data) - {"total_answers", "veracity_weights"}
            if unknown:
                raise ValueError(f"unknown citations keys: {sorted(unknown)}")
            if "total_answers" not in data or "veracity_weights" not in data:
                raise ValueError("citations file needs total_answers and veracity_weights")
            out = trust_weighted_share(data["veracity_weights"], data["total_answers"])
            if args.format == "text":
                print(f"Raw Citation Share: {out['raw_citation_share']:.4f} "
                      f"(Wilson 95% CI {out['raw_citation_share_wilson95'][0]:.4f}"
                      f"–{out['raw_citation_share_wilson95'][1]:.4f}; "
                      f"{out['citations']}/{out['total_answers']} answers)")
                print(f"Trust-Weighted Citation Share: {out['trust_weighted_citation_share']:.4f}"
                      f"–{out['trust_weighted_citation_share_max']:.4f} "
                      f"(weight coverage {out['weight_coverage'] if out['weight_coverage'] is not None else 'n/a'})")
            else:
                print(json.dumps(out, indent=2))
            return 0
        if args.html:
            evidence = extract_html_signals(_read_input(args.html), args.url)
        elif args.evidence:
            evidence = _load_json(_read_input(args.evidence))
        else:
            p.error("give --evidence, --html or --citations")
        result = assess(evidence, as_of=args.as_of)
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
        msg = str(exc).encode("utf-8", "replace").decode("utf-8", "replace")
        print(f"error: {msg}", file=sys.stderr)
        return 2
    result["recommendations"] = recommendations(result)
    if "_extraction" in evidence:
        result["extraction"] = evidence["_extraction"]
    print(format_text(result) if args.format == "text" else json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
