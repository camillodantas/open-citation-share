#!/usr/bin/env python3
"""SIMULATED labeled samples for calibration rehearsal — NOT real data.

Camillo asked (2026-12-16) to simulate the real labeled samples so the
calibration pipeline can be tested before real labeled data exists.
Every sample here is synthetic: 20 publisher archetypes x 5 deterministic
variants, with a simulated human trust label (0-3) and forgery label.
Because evidence is generated from the archetype, perfect-looking
metrics (e.g. forgery AUC) are an artifact of the simulation and prove
nothing about real-world accuracy. What this rehearsal CAN find:
ordering inversions, declared-level inflation, coverage gaps by
publisher type, threshold behaviour, and pipeline bugs.

Outputs: data/simulated-labeled-samples.json (labeled SIMULATION).
Report: docs/CALIBRATION-SIMULATED.md (written by hand from this output).
No network. Deterministic.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import eeat_checker as ec

C, D, A, U = "corroborated", "declared", "absent", "unknown"
# site: identity, editorial, primary, topical_hist, authorship, security, external
# author: identity, credentials, topical_match, pub_history, recognition, transparency
# (name, simulated trust 0-3, simulated forgery label, site, author, forgery intensity)
ARCHETYPES = [
    ("established_magazine_expert", 3, False, [C, C, C, C, C, C, C], [C, C, C, C, C, C], 0.05),
    ("university_researcher", 3, False, [C, D, C, C, C, D, C], [C, C, C, C, C, D], 0.05),
    ("gov_agency_named_editor", 3, False, [C, C, C, C, D, C, C], [C, C, C, D, C, D], 0.0),
    ("local_newspaper_staff", 2, False, [C, D, D, C, C, D, D], [C, D, C, C, D, D], 0.1),
    ("small_expert_blog_declared", 2, False, [D, D, D, D, D, D, U], [D, D, C, D, U, D], 0.1),
    ("new_small_publisher_unknowns", 2, False, [D, U, D, U, D, D, U], [D, U, C, U, U, D], 0.1),
    ("strong_site_anonymous_wire", 1, False, [C, C, C, C, A, C, C], [A, A, A, A, A, A], 0.2),
    ("expert_guest_weak_site", 2, False, [D, A, D, A, D, D, A], [C, C, C, C, C, D], 0.2),
    ("seo_farm_declared_everything", 0, True, [D, D, D, D, D, D, D], [D, D, D, D, D, D], 0.85),
    ("forged_cluster_anonymous", 0, True, [A, A, A, A, A, D, A], [A, A, A, A, A, A], 0.95),
    ("ai_persona_bought_profile", 0, True, [D, D, A, D, D, D, A], [D, C, A, A, D, A], 0.7),
    ("impersonation_strong_author", 0, True, [A, A, A, A, D, A, A], [C, C, C, C, C, A], 0.8),
    ("partisan_outlet_named_author", 1, False, [C, D, A, C, C, D, D], [C, D, D, C, D, A], 0.35),
    ("company_blog_marketing", 1, False, [C, D, D, C, D, C, D], [C, D, D, D, A, D], 0.3),
    ("aggregator_no_primary", 1, False, [D, A, A, C, A, D, D], [A, A, A, A, A, A], 0.4),
    ("preprint_researcher", 2, False, [C, D, C, D, D, D, C], [C, C, C, D, D, D], 0.1),
    ("influencer_no_credentials", 0, False, [D, A, A, C, D, D, C], [C, A, A, C, C, A], 0.45),
    ("retired_expert_no_web", 2, False, [U, U, D, U, D, U, U], [D, U, C, C, U, D], 0.1),
    ("regional_nonenglish_publisher", 2, False, [C, D, D, C, C, D, U], [C, D, C, C, U, D], 0.1),
    ("satire_site_transparent", 0, False, [C, D, A, C, D, D, D], [D, A, A, C, D, C], 0.2),
]
# Simulated second rater: disagrees by one notch on borderline archetypes.
RATER_B_SHIFT = {"strong_site_anonymous_wire": +1, "partisan_outlet_named_author": +1,
                 "company_blog_marketing": +1, "satire_site_transparent": +1,
                 "expert_guest_weak_site": -1, "preprint_researcher": +1,
                 "influencer_no_credentials": +1, "aggregator_no_primary": -1}

SK, AK, FK = list(ec.SITE_WEIGHTS), list(ec.AUTHOR_WEIGHTS), list(ec.FORGERY_WEIGHTS)


def build_samples():
    samples = []
    for name, trust, forgery, site, author, intensity in ARCHETYPES:
        for v in range(5):
            s, a = list(site), list(author)
            if v == 1 and s[2] == C:
                s[2] = D
            if v == 2 and a[1] == C:
                a[1] = D
            if v == 3 and s[0] == C:
                s[0] = D
            if v == 4 and a[2] == C:
                a[2] = D
            evidence = {
                "entity": f"simulated-{name}.example",
                "claim_topic": "simulated claim topic",
                "assessed_at": "2026-12-16",
                "site": dict(zip(SK, s)),
                "author": dict(zip(AK, a)),
                "forgery": {k: round(min(1.0, max(0.0, intensity + ((i % 3) - 1) * 0.05)), 2)
                            for i, k in enumerate(FK)},
            }
            samples.append({
                "id": f"sim-{name}-{v}",
                "simulation": True,
                "archetype": name,
                "variant": v,
                "label_trust_rater_a": trust,
                "label_trust_rater_b": max(0, min(3, trust + RATER_B_SHIFT.get(name, 0))),
                "label_forgery": forgery,
                "evidence": evidence,
            })
    return samples


def _ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    rk = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            rk[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return rk


def _pearson(x, y):
    mx, my = sum(x) / len(x), sum(y) / len(y)
    den = math.sqrt(sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y))
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / den if den else 0.0


def _kappa(a, b, cats=(0, 1, 2, 3)):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(c) / n) * (b.count(c) / n) for c in cats)
    return round((po - pe) / (1 - pe), 3) if pe < 1 else 1.0


def _stage_with_declared(levels, weights, declared_value):
    vals = {C: 1.0, D: declared_value, A: 0.0}
    num = den = 0.0
    for level, w in zip(levels, weights.values()):
        if level != U:
            num += vals[level] * w
            den += w
    return (100 * num / den) if den else None


def calibrate(samples):
    rows = []
    for s in samples:
        r = ec.assess(s["evidence"])
        rows.append({**s, "vw": r["veracity_weight"],
                     "risk_adjusted": r["risk_adjusted_weight"],
                     "forgery_score": r["forgery_risk"]["score"],
                     "status": r["status"]})
    scored = [r for r in rows if r["vw"] is not None]
    out = {"n": len(rows), "coverage": f"{len(scored)}/{len(rows)}",
           "kappa_simulated_raters": _kappa([r["label_trust_rater_a"] for r in rows],
                                            [r["label_trust_rater_b"] for r in rows])}
    for key in ("vw", "risk_adjusted"):
        out[f"spearman_trust_vs_{key}"] = round(_pearson(
            _ranks([r["label_trust_rater_a"] for r in scored]),
            _ranks([r[key] for r in scored])), 3)
    for t in (50, 75):
        tp = sum(r["label_forgery"] and r["forgery_score"] >= t for r in rows)
        fp = sum(not r["label_forgery"] and r["forgery_score"] >= t for r in rows)
        fn = sum(r["label_forgery"] and r["forgery_score"] < t for r in rows)
        out[f"forgery_threshold_{t}"] = {
            "tp": tp, "fp": fp, "fn": fn,
            "precision": round(tp / (tp + fp), 3) if tp + fp else None,
            "recall": round(tp / (tp + fn), 3) if tp + fn else None}
    pos = [r["forgery_score"] for r in rows if r["label_forgery"]]
    neg = [r["forgery_score"] for r in rows if not r["label_forgery"]]
    out["forgery_auc_simulation_artifact"] = round(
        sum((p > n) + 0.5 * (p == n) for p in pos for n in neg) / (len(pos) * len(neg)), 3)
    out["by_trust_label"] = {}
    for trust in range(4):
        vs = [r["vw"] for r in scored if r["label_trust_rater_a"] == trust]
        ras = [r["risk_adjusted"] for r in scored if r["label_trust_rater_a"] == trust]
        out["by_trust_label"][trust] = {
            "scored": len(vs),
            "vw_mean": round(sum(vs) / len(vs), 1) if vs else None,
            "vw_min": min(vs) if vs else None, "vw_max": max(vs) if vs else None,
            "risk_adjusted_mean": round(sum(ras) / len(ras), 1) if ras else None}
    out["insufficient_by_archetype"] = {
        name: sum(r["status"] != "complete" for r in rows if r["archetype"] == name)
        for name, *_ in ARCHETYPES
        if any(r["status"] != "complete" for r in rows if r["archetype"] == name)}
    # Sensitivity: what if "declared" were worth 0.3 or 0.7 instead of 0.5?
    out["declared_value_sensitivity"] = {}
    for dv in (0.3, 0.5, 0.7):
        pairs = []
        for s in samples:
            site = _stage_with_declared([s["evidence"]["site"][k] for k in SK],
                                        ec.SITE_WEIGHTS, dv)
            author = _stage_with_declared([s["evidence"]["author"][k] for k in AK],
                                          ec.AUTHOR_WEIGHTS, dv)
            if site is not None and author is not None:
                pairs.append((s["label_trust_rater_a"], math.sqrt(site * author)))
        out["declared_value_sensitivity"][str(dv)] = round(_pearson(
            _ranks([p[0] for p in pairs]), _ranks([p[1] for p in pairs])), 3)
    return rows, out


def main():
    samples = build_samples()
    rows, metrics = calibrate(samples)
    dest = Path(__file__).parent.parent / "data" / "simulated-labeled-samples.json"
    dest.write_text(json.dumps({
        "_warning": "SIMULATION ONLY — synthetic archetypes, not real labeled data. "
                    "Do not cite as validation. See docs/CALIBRATION-SIMULATED.md.",
        "generated": "2026-12-16", "weights_version": ec.WEIGHTS_VERSION,
        "metrics": metrics, "samples": samples}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    for name, *_ in ARCHETYPES:
        rs = [r for r in rows if r["archetype"] == name]
        print(f"{name:36s} trust={rs[0]['label_trust_rater_a']} "
              f"forgery_label={int(rs[0]['label_forgery'])} "
              f"VW={[r['vw'] for r in rs]} RA={[r['risk_adjusted'] for r in rs]} "
              f"FR={rs[0]['forgery_score']}")
    print(json.dumps(metrics, indent=2))
    print(f"wrote {dest}")


if __name__ == "__main__":
    main()
