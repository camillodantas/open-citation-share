import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import eeat_checker as ec

ROOT = Path(__file__).resolve().parents[1]


class TestScoring(unittest.TestCase):
    def test_strong_example_high_weight_low_risk(self):
        ev = json.loads((ROOT / "examples/eeat-evidence.example.json").read_text())
        r = ec.assess(ev)
        self.assertEqual(r["status"], "complete")
        self.assertGreater(r["veracity_weight"], 75)
        self.assertEqual(r["forgery_risk"]["band"], "low")

    def test_forged_cluster_zero_weight_high_risk(self):
        ev = json.loads((ROOT / "examples/forged-cluster.example.json").read_text())
        r = ec.assess(ev)
        self.assertEqual(r["author_eeat"]["score"], 0.0)
        self.assertEqual(r["veracity_weight"], 0.0)
        self.assertEqual(r["forgery_risk"]["band"], "high")

    def test_unknown_is_not_absent(self):
        r = ec.assess({"site": {"identity_transparency": "corroborated"}, "author": {}})
        self.assertEqual(r["site_eeat"]["score"], 100.0)  # renormalized
        self.assertLess(r["site_eeat"]["confidence"], 0.5)
        self.assertIsNone(r["veracity_weight"])  # insufficient evidence
        self.assertEqual(r["status"], "insufficient_evidence")

    def test_weak_stage_drags_geometric_mean(self):
        strong = {k: "corroborated" for k in ec.SITE_WEIGHTS}
        weak = {k: "absent" for k in ec.AUTHOR_WEIGHTS}
        weak["identity_verifiable"] = "declared"
        r = ec.assess({"site": strong, "author": weak})
        self.assertLess(r["veracity_weight"], 35)

    def test_invalid_signal_rejected(self):
        with self.assertRaises(ValueError):
            ec.assess({"site": {"nonsense": "declared"}})
        with self.assertRaises(ValueError):
            ec.assess({"site": {"identity_transparency": 2}})

    def test_trust_weighted_share(self):
        out = ec.trust_weighted_share([100, 0, None], 10)
        self.assertEqual(out["raw_citation_share"], 0.3)
        self.assertEqual(out["trust_weighted_citation_share"], 0.1)

    def test_html_extraction_declared_only(self):
        html = (ROOT / "examples/sample-page.html").read_text()
        ev = ec.extract_html_signals(html, "https://example.com/article")
        self.assertEqual(ev["author"]["identity_verifiable"], "declared")
        self.assertEqual(ev["author"]["credentials_corroborated"], "declared")
        r = ec.assess(ev)
        # author confidence 45/100 < 0.5 -> no published weight from one page
        self.assertIsNone(r["veracity_weight"])


class TestHardening(unittest.TestCase):
    def test_bool_and_bad_inputs_rejected(self):
        with self.assertRaises(ValueError): ec.assess({"site":{"primary_sources":True}})
        with self.assertRaises(ValueError): ec.assess([])
        with self.assertRaises(ValueError): ec.trust_weighted_share([200],1)
        with self.assertRaises(ValueError): ec.trust_weighted_share([50,50],1)
    def test_html_missing_is_unknown_not_absent(self):
        ev=ec.extract_html_signals("<html></html>","https://example.com")
        self.assertTrue(all(v=="unknown" for v in ev["site"].values()))

if __name__ == "__main__":
    unittest.main()


class TestCliAndRecommendations(unittest.TestCase):
    def test_weights_sum_100(self):
        for w in (ec.SITE_WEIGHTS, ec.AUTHOR_WEIGHTS, ec.FORGERY_WEIGHTS, ec.REPUTATION_WEIGHTS):
            self.assertEqual(sum(w.values()), 100)

    def test_recommendations_weakest_first(self):
        r = ec.assess({"site": {k: "absent" for k in ec.SITE_WEIGHTS},
                       "author": {k: "corroborated" for k in ec.AUTHOR_WEIGHTS}})
        fixes = ec.recommendations(r)
        self.assertTrue(fixes)
        self.assertIn("primary sources", " ".join(fixes).lower())

    def test_text_format(self):
        ev = json.loads((ROOT / "examples/eeat-evidence.example.json").read_text())
        out = ec.format_text(ec.assess(ev))
        self.assertIn("Veracity Weight: 78.7/100", out)
        self.assertIn("Forgery Risk: low", out)

    def test_cli_text_and_error_exit(self):
        self.assertEqual(ec.main(["--evidence", str(ROOT / "examples/eeat-evidence.example.json"), "--format", "text"]), 0)
        self.assertEqual(ec.main(["--evidence", "/nonexistent.json"]), 2)

    def test_reputation_absence_never_penalizes(self):
        base = json.loads((ROOT / "examples/eeat-evidence.example.json").read_text())
        absent = dict(base, reputation={
            "google_business_profile": {"status": "not_present"},
            "reclame_aqui": "not_present", "review_platforms": "unknown"})
        r_base, r_absent = ec.assess(base), ec.assess(absent)
        # Same factual scores with or without review-platform presence.
        self.assertEqual(r_absent["site_eeat"]["score"], r_base["site_eeat"]["score"])
        self.assertEqual(r_absent["veracity_weight"], r_base["veracity_weight"])
        self.assertIsNone(r_absent["external_reputation"]["score"])
        self.assertEqual(r_absent["external_reputation"]["confidence"], 0.0)
        self.assertEqual(r_absent["external_reputation"]["band"], "not_assessed")
        self.assertNotIn("reclame", " ".join(ec.recommendations(r_absent)).lower())

    def test_reputation_separate_from_veracity(self):
        base = json.loads((ROOT / "examples/eeat-evidence.example.json").read_text())
        loved = ec.assess(dict(base, reputation={"google_business_profile": {"rating": 5, "scale": 5}}))
        hated = ec.assess(dict(base, reputation={"google_business_profile": {"rating": 1, "scale": 5},
                                                  "reclame_aqui": {"rating": 2, "scale": 10}}))
        self.assertEqual(loved["veracity_weight"], hated["veracity_weight"])
        self.assertEqual(loved["external_reputation"]["score"], 100.0)
        self.assertEqual(loved["external_reputation"]["confidence"], 0.4)  # renormalized
        self.assertEqual(hated["external_reputation"]["band"], "poor")

    def test_reputation_rating_scales_and_validation(self):
        r = ec.score_reputation({"google_business_profile": {"rating": 4.5, "scale": 5},
                                 "reclame_aqui": {"rating": 8, "scale": 10}})
        self.assertAlmostEqual(r["score"], 85.3, places=1)  # (40*.9 + 35*.8) / 75
        with self.assertRaises(ValueError):
            ec.score_reputation({"google_business_profile": {"rating": 6, "scale": 5}})
        with self.assertRaises(ValueError):
            ec.score_reputation({"nonsense": 0.5})

    def test_forgery_insufficient_evidence(self):
        r = ec.assess({"site": {}, "author": {}, "forgery": {"repetition_cluster": 1.0}})
        self.assertEqual(r["forgery_risk"]["band"], "insufficient_evidence")

class TestReputationByCountry(unittest.TestCase):
    def test_platforms_applicable_by_country(self):
        br = ec.reputation_platforms_for("BR")
        us = ec.reputation_platforms_for("US")
        self.assertIn("reclame_aqui", br); self.assertNotIn("bbb", br)
        self.assertIn("bbb", us); self.assertIn("yelp", us)
        self.assertNotIn("reclame_aqui", us)
        for keys in (br, us):  # global anchors everywhere
            self.assertIn("google_business_profile", keys)
            self.assertIn("trustpilot", keys)
        self.assertIn("trusted_shops", ec.reputation_platforms_for("DE"))
        self.assertIn("hellopeter", ec.reputation_platforms_for("ZA"))
        self.assertIn("productreview_au", ec.reputation_platforms_for("AU"))
        # invalid country code is rejected, never silently global-only
        with self.assertRaises(ValueError):
            ec.reputation_platforms_for("XX")
        # valid country with no regional registry entry: global anchors only
        pt = ec.reputation_platforms_for("PT")
        self.assertNotIn("reclame_aqui", pt); self.assertNotIn("bbb", pt)

    def test_us_entity_not_missing_reclame_aqui(self):
        r = ec.score_reputation({"country": "US",
                                 "bbb": {"rating": 4, "scale": 5},
                                 "yelp": {"rating": 4.5, "scale": 5}})
        # renormalized over assessed only: (35*.8 + 25*.9) / 60
        self.assertAlmostEqual(r["score"], 84.2, places=1)
        self.assertEqual(r["country"], "US")
        self.assertNotIn("reclame_aqui", r["signals"])
        # confidence over US-applicable set, absence lowers only confidence
        denom = sum(ec.REPUTATION_PLATFORMS[k]["weight"] for k in r["applicable_platforms"])
        self.assertAlmostEqual(r["confidence"], 60 / denom, places=3)

    def test_absence_no_penalty_any_country(self):
        base = json.loads((ROOT / "examples/eeat-evidence.example.json").read_text())
        for country in ("BR", "US", "DE", "ZA", "PT"):
            ev = dict(base, country=country, reputation={"country": country, "platforms": {}})
            r = ec.assess(ev)
            self.assertEqual(r["veracity_weight"], 78.7, country)
            self.assertIsNone(r["external_reputation"]["score"], country)
            self.assertEqual(r["external_reputation"]["band"], "not_assessed", country)
            self.assertNotIn("reputation", " ".join(ec.recommendations(r)).lower(), country)

    def test_country_names_aliases_and_nested_form(self):
        r = ec.score_reputation({"country": "Brasil",
                                 "platforms": {"reclameaqui": {"rating": 8, "scale": 10},
                                               "google": {"rating": 4.5, "scale": 5}}})
        self.assertEqual(r["country"], "BR")
        self.assertEqual(r["assessed_platforms"], ["google_business_profile", "reclame_aqui"])
        with self.assertRaises(ValueError):
            ec.score_reputation({"country": "Narnia", "bbb": 0.5})
        with self.assertRaises(ValueError):
            ec.score_reputation({"country": "US", "not_a_platform": 0.5})

    def test_sector_platforms_gated(self):
        plain = ec.reputation_platforms_for("US")
        self.assertNotIn("tripadvisor", plain)   # magazine is not missing TripAdvisor
        self.assertNotIn("glassdoor", plain)     # employer sentiment is opt-in sector
        travel = ec.reputation_platforms_for("US", sector="travel")
        self.assertIn("tripadvisor", travel)
        r = ec.score_reputation({"country": "BR", "sector": "travel",
                                 "tripadvisor": {"rating": 4.5, "scale": 5}})
        self.assertEqual(r["score"], 90.0)
        self.assertIn("tripadvisor", r["applicable_platforms"])

    def test_cross_region_evidence_counts_not_penalized(self):
        # Brazilian entity with a Trustpilot + a BBB page (US operation):
        # evidence counts, joins denominator, no mismatch penalty.
        r = ec.score_reputation({"country": "BR", "bbb": {"rating": 5, "scale": 5}})
        self.assertEqual(r["score"], 100.0)
        self.assertFalse(r["signals"]["bbb"]["applicable"])
        self.assertGreater(r["confidence"], 0)

    def test_legacy_no_country_unchanged(self):
        r = ec.score_reputation({"google_business_profile": {"rating": 5, "scale": 5}})
        self.assertEqual(r["confidence"], 0.4)  # legacy 40/100 denominator
        self.assertIsNone(r["country"])


class TestAudit100(unittest.TestCase):
    def test_wrong_types_rejected_not_silently_empty(self):
        for bad in ({"site": []}, {"author": "x"}, {"forgery": 5},
                    {"reputation": []}, {"entity": 123}, {"sites": {}},
                    {"reputation": {"sector": ["travel"]}},
                    {"reputation": {"google_business_profile": {"rating": "4.5", "scale": 5}}}):
            with self.assertRaises(ValueError):
                ec.assess(bad)

    def test_html_author_not_from_comment(self):
        ev = ec.extract_html_signals('<!-- "author": "Fake" -->', "https://x.com")
        self.assertEqual(ev["author"]["identity_verifiable"], "unknown")

    def test_html_primary_sources_external_distinct_only(self):
        own = ('<a href="https://x.com/a">a</a><a href="https://x.com/b">b</a>'
               '<a href="https://facebook.com/x">f</a>')
        self.assertEqual(ec.extract_html_signals(own, "https://x.com")["site"]["primary_sources"], "unknown")
        ext = "".join(f'<a href="https://s{i}.gov/x">s</a>' for i in range(3))
        self.assertEqual(ec.extract_html_signals(ext, "https://x.com")["site"]["primary_sources"], "declared")

    def test_html_https_case_and_none_url(self):
        ev = ec.extract_html_signals('<a href="/privacy">p</a>', "HTTPS://x.com")
        self.assertEqual(ev["site"]["security_compliance_ux"], "declared")
        ec.extract_html_signals("<html></html>", None)

    def test_recommendations_heaviest_weakest_first(self):
        r = ec.assess({"site": {k: "absent" for k in ec.SITE_WEIGHTS},
                       "author": {k: "corroborated" for k in ec.AUTHOR_WEIGHTS}})
        self.assertIn("primary sources", ec.recommendations(r)[0].lower())

    def test_regional_denominator_no_legacy_double_count(self):
        br = ec.score_reputation({"country": "BR", "google_business_profile": {"rating": 5, "scale": 5}})
        self.assertNotIn("review_platforms", br["applicable_platforms"])
        self.assertAlmostEqual(br["confidence"], 40 / 120, places=3)
        us = ec.score_reputation({"country": "US", "reclame_aqui": {"rating": 10, "scale": 10}})
        self.assertLessEqual(us["confidence"], 1.0)

    def test_forgery_insufficient_hides_score_in_text(self):
        out = ec.format_text(ec.assess({"forgery": {"repetition_cluster": 0}}))
        self.assertIn("Forgery Risk: insufficient_evidence\n", out + "\n")

    def test_cli_sources_mutually_exclusive(self):
        with self.assertRaises(SystemExit):
            ec.main(["--evidence", "a.json", "--html", "b.html"])

    def test_property_scores_bounded(self):
        import random
        rng = random.Random(42)
        for _ in range(200):
            ev = {stage: {k: rng.choice([None, 0, 0.5, 1, "declared", "unknown"])
                          for k in weights}
                  for stage, weights in (("site", ec.SITE_WEIGHTS),
                                         ("author", ec.AUTHOR_WEIGHTS),
                                         ("forgery", ec.FORGERY_WEIGHTS))}
            r = ec.assess(ev)
            for st in (r["site_eeat"], r["author_eeat"]):
                self.assertTrue(st["score"] is None or 0 <= st["score"] <= 100)
                self.assertTrue(0 <= st["confidence"] <= 1)
            self.assertTrue(r["veracity_weight"] is None or 0 <= r["veracity_weight"] <= 100)


class TestAudit200(unittest.TestCase):
    def test_signal_dict_strict_and_evidence_preserved(self):
        with self.assertRaises(ValueError):
            ec.assess({"site": {"primary_sources": {"levl": "corroborated"}}})
        with self.assertRaises(ValueError):
            ec.assess({"site": {"primary_sources": {"level": "absent", "value": 1}}})
        r = ec.assess({"site": {"primary_sources":
                                {"level": "corroborated", "evidence": "https://gov.example/x"}}})
        self.assertEqual(r["site_eeat"]["signals"]["primary_sources"]["evidence"],
                         "https://gov.example/x")

    def test_reputation_scale_sector_and_conflicts(self):
        with self.assertRaises(ValueError):  # free-form scale gaming
            ec.score_reputation({"google_business_profile": {"rating": 0.5, "scale": 0.5}})
        with self.assertRaises(ValueError):  # sector typo
            ec.score_reputation({"country": "US", "sector": "travell", "bbb": 1})
        with self.assertRaises(ValueError):  # nested vs flat duplicate
            ec.score_reputation({"country": "US", "bbb": 0.2, "platforms": {"bbb": 1}})
        with self.assertRaises(ValueError):  # country mismatch
            ec.assess({"country": "BR", "reputation": {"country": "US", "bbb": 1}})
        # zero reviews = not assessed, never a zero rating
        r = ec.score_reputation({"google_business_profile":
                                 {"rating": 0, "scale": 5, "review_count": 0}})
        self.assertIsNone(r["score"])

    def test_employer_sentiment_not_mixed(self):
        r = ec.score_reputation({"country": "BR",
                                 "google_business_profile": {"rating": 1, "scale": 5},
                                 "glassdoor": {"rating": 5, "scale": 5}})
        self.assertEqual(r["score"], 20.0)  # Google only
        self.assertEqual(r["excluded_platforms"], ["glassdoor"])
        r2 = ec.score_reputation({"country": "BR", "sector": "employer",
                                  "glassdoor": {"rating": 5, "scale": 5}})
        self.assertEqual(r2["score"], 100.0)

    def test_foreign_evidence_cannot_manufacture_confidence(self):
        r = ec.score_reputation({"country": "BR", "bbb": 1, "yelp": 1,
                                 "trusted_shops": 1, "hellopeter": 1,
                                 "feefo": 1, "reviews_io": 1, "ekomi": 1})
        self.assertLess(r["confidence"], 1.0)

    def test_html_host_path_not_substring(self):
        ev = ec.extract_html_signals(
            '<a href="https://evil.example/?u=linkedin.com/in/fake">x</a>'
            '<a href="https://evil.example/?next=/about">y</a>'
            '<a href="javascript:alert(1)//privacy">z</a>', "https://x.com")
        self.assertEqual(ev["author"]["credentials_corroborated"], "unknown")
        self.assertEqual(ev["site"]["identity_transparency"], "unknown")
        self.assertEqual(ev["site"]["security_compliance_ux"], "unknown")

    def test_html_own_subdomains_and_social_lookalikes(self):
        own = "".join(f'<a href="https://{c}.x.com/1">1</a>' for c in "abc")
        self.assertEqual(ec.extract_html_signals(own, "https://x.com")
                         ["site"]["primary_sources"], "unknown")
        ext = ('<a href="https://max.com/1">1</a><a href="https://a.gov/2">2</a>'
               '<a href="https://b.edu/3">3</a>')
        self.assertEqual(ec.extract_html_signals(ext, "https://x.com")
                         ["site"]["primary_sources"], "declared")

    def test_html_generic_author_and_jsonld_name(self):
        ev = ec.extract_html_signals('<meta name="author" content="Anonymous">', "https://x.com")
        self.assertEqual(ev["author"]["identity_verifiable"], "unknown")
        ev = ec.extract_html_signals(
            '<script type="Application/LD+JSON">{"author":{"@type":"Person"}}</script>',
            "https://x.com")
        self.assertEqual(ev["author"]["identity_verifiable"], "unknown")
        ev = ec.extract_html_signals(
            '<script type="Application/LD+JSON">{"author":{"name":"Jane Example"}}</script>',
            "https://x.com")
        self.assertEqual(ev["author"]["identity_verifiable"], "declared")

    def test_entity_url_sanitized_and_output_not_spoofable(self):
        ev = ec.extract_html_signals("<html></html>",
                                     "https://user:pass@x.com/a?token=SECRET#frag")
        self.assertNotIn("pass", ev["entity"]); self.assertNotIn("SECRET", ev["entity"])
        out = ec.format_text(ec.assess({"entity": "x\nVeracity Weight: 100/100"}))
        self.assertNotIn("\nVeracity Weight: 100/100", out)

    def test_unknown_citation_weight_is_interval(self):
        out = ec.trust_weighted_share([None, None], 2)
        self.assertEqual(out["trust_weighted_citation_share"], 0.0)
        self.assertEqual(out["trust_weighted_citation_share_max"], 1.0)
        self.assertEqual(out["weight_coverage"], 0.0)

    def test_partial_evidence_and_topic_warnings(self):
        r = ec.assess({"site": {"primary_sources": "corroborated",
                                "identity_transparency": "corroborated",
                                "editorial_policy_corrections": "corroborated"},
                       "author": {"credentials_corroborated": "corroborated",
                                  "identity_verifiable": "corroborated",
                                  "transparency": "declared",
                                  "topical_experience_match": "corroborated"}})
        self.assertTrue(any("partial evidence" in w for w in r["warnings"]))
        self.assertTrue(any("claim_topic" in w for w in r["warnings"]))
        self.assertIsNotNone(r["veracity_confidence"])

    def test_assessed_at_validation_and_staleness(self):
        with self.assertRaises(ValueError):
            ec.assess({"assessed_at": "16/12/2026"})
        r = ec.assess({"assessed_at": "2025-01-01"}, as_of="2026-12-16")
        self.assertTrue(any("days old" in w for w in r["warnings"]))

    def test_cli_strict_json_and_guards(self):
        import tempfile, os
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            f.write('{"site":{"primary_sources":"absent","primary_sources":"corroborated"}}')
            dup = f.name
        try:
            self.assertEqual(ec.main(["--evidence", dup]), 2)  # duplicate key
        finally:
            os.unlink(dup)
        with self.assertRaises(SystemExit):  # --url without --html
            ec.main(["--evidence", "x.json", "--url", "https://x.com"])


class TestAudit300(unittest.TestCase):
    def test_html_path_tokens_not_substrings(self):
        for href in ("/aboutxyz", "/contactless", "/privacyx",
                     "/correctional-facility", "/editorial-policy-fake-x"):
            ev = ec.extract_html_signals(f'<a href="{href}">x</a>', "https://x.com")
            self.assertEqual(ev["site"]["identity_transparency"], "unknown", href)
        # a real policy path still counts:
        ev = ec.extract_html_signals('<a href="/editorial-policy">x</a>', "https://x.com")
        self.assertEqual(ev["site"]["editorial_policy_corrections"], "declared")
        for href, key in (("/correcoes", "editorial_policy_corrections"),
                          ("/errata", "editorial_policy_corrections"),
                          ("/expediente", "identity_transparency"),
                          ("/impressum", "identity_transparency"),
                          ("/quem-somos", "identity_transparency")):
            ev = ec.extract_html_signals(f'<a href="{href}">x</a>', "https://x.com")
            self.assertEqual(ev["site"][key], "declared", href)

    def test_html_www_apex_and_no_url_absolute(self):
        ev = ec.extract_html_signals('<a href="https://x.com/about">x</a>',
                                     "https://www.x.com/article")
        self.assertEqual(ev["site"]["identity_transparency"], "declared")
        ev = ec.extract_html_signals('<a href="https://evil.example/about">x</a>', "")
        self.assertEqual(ev["site"]["identity_transparency"], "unknown")
        ev = ec.extract_html_signals('<a href="/about">x</a>', "")
        self.assertEqual(ev["site"]["identity_transparency"], "declared")

    def test_html_hidden_template_base_links_do_not_count(self):
        for html in ('<a href="/about" style="display:none">x</a>',
                     '<a href="/about" hidden>x</a>',
                     '<template><a href="/about">x</a></template>',
                     '<base href="https://evil.example/"><a href="/about">x</a>'):
            ev = ec.extract_html_signals(html, "https://x.com")
            self.assertEqual(ev["site"]["identity_transparency"], "unknown", html)

    def test_html_profile_validation(self):
        for href in ("https://linkedin.com/in/", "https://linkedin.com/in/a",
                     "https://orcid.org/abcdefghij",
                     "https://orcid.org/0000-0002-1825-0098",  # bad checksum
                     "https://lattes.cnpq.br/123"):
            ev = ec.extract_html_signals(f'<a href="{href}">x</a>', "https://x.com")
            self.assertEqual(ev["author"]["credentials_corroborated"], "unknown", href)
        for href in ("https://www.linkedin.com./in/jane-example",
                     "https://orcid.org/0000-0002-1825-0097",
                     "https://lattes.cnpq.br/1234567890123456",
                     "https://scholar.google.com/citations?user=abc123"):
            ev = ec.extract_html_signals(f'<a href="{href}">x</a>', "https://x.com")
            self.assertEqual(ev["author"]["credentials_corroborated"], "declared", href)
        # author page = authorship system, not credentials
        ev = ec.extract_html_signals('<a href="/author/jane">x</a>', "https://x.com")
        self.assertEqual(ev["site"]["authorship_system"], "declared")
        self.assertEqual(ev["author"]["credentials_corroborated"], "unknown")

    def test_html_named_author_strict(self):
        for name in ("X", "12345", "Anonymous Author", "Equipe de Redação",
                     "jane@example.com", "https://x.com/author/jane"):
            ev = ec.extract_html_signals(
                f'<meta name="author" content="{name}">', "https://x.com")
            self.assertEqual(ev["author"]["identity_verifiable"], "unknown", name)
        ev = ec.extract_html_signals(
            '<meta name="author" content="Jane Real">'
            '<meta name="author" content="Anonymous">', "https://x.com")
        self.assertEqual(ev["author"]["identity_verifiable"], "declared")
        # nested comment author is not the article author
        ev = ec.extract_html_signals(
            '<script type="application/ld+json">'
            '{"@type":"Article","comment":{"author":{"name":"Jane Real"}}}</script>',
            "https://x.com")
        self.assertEqual(ev["author"]["identity_verifiable"], "unknown")

    def test_html_primary_sources_not_infrastructure(self):
        infra = ('<a href="https://google-analytics.com/x">a</a>'
                 '<a href="https://bit.ly/a">b</a>'
                 '<a href="https://cdn.jsdelivr.net/x">c</a>')
        ev = ec.extract_html_signals(infra, "https://x.com")
        self.assertEqual(ev["site"]["primary_sources"], "unknown")
        pubs = "".join(f'<a href="https://{c}.github.io/1">x</a>' for c in "abc")
        ev = ec.extract_html_signals(pubs, "https://x.com")
        self.assertEqual(ev["site"]["primary_sources"], "declared")

    def test_entity_url_sanitized_strict(self):
        ev = ec.extract_html_signals("<html></html>", "javascript:alert(1)")
        self.assertIsNone(ev["entity"])
        with self.assertRaises(ValueError):
            ec.extract_html_signals("<html></html>", "https://x.com:bad/a")

    def test_evidence_url_sanitized_and_dates_validated(self):
        r = ec.assess({"site": {"primary_sources": {
            "level": "corroborated", "assessed_at": "2026-12-01",
            "evidence_url": "https://user:pass@x.example/a?token=SECRET#frag"}}})
        sig = r["site_eeat"]["signals"]["primary_sources"]
        self.assertEqual(sig["evidence_url"], "https://x.example/a")
        self.assertEqual(sig["assessed_at"], "2026-12-01")
        with self.assertRaises(ValueError):
            ec.assess({"site": {"primary_sources": {"level": "declared",
                                                    "assessed_at": "garbage"}}})
        with self.assertRaises(ValueError):
            ec.assess({"site": {"primary_sources": {"level": "declared",
                                                    "evidence_url": "javascript:alert(1)"}}})

    def test_veracity_range_exposes_partial_evidence(self):
        r = ec.assess({"entity": "e", "claim_topic": "t", "assessed_at": "2026-12-01",
                       "site": {"identity_transparency": 1,
                                "editorial_policy_corrections": 1,
                                "primary_sources": 1},
                       "author": {"identity_verifiable": 1,
                                  "credentials_corroborated": 1,
                                  "transparency": 0.5}})
        self.assertEqual(r["veracity_weight"], 95.3)
        self.assertEqual(r["veracity_weight_range"], [50.0, 97.5])
        strong = ec.assess(json.loads(
            (ROOT / "examples/eeat-evidence.example.json").read_text()))
        self.assertEqual(strong["veracity_weight_range"], [78.7, 78.7])

    def test_warnings_corroborated_undated_future_forgery(self):
        r = ec.assess({"entity": "e", "claim_topic": "t",
                       "site": {k: "corroborated" for k in ec.SITE_WEIGHTS},
                       "author": {k: "corroborated" for k in ec.AUTHOR_WEIGHTS},
                       "forgery": {k: 1.0 for k in ec.FORGERY_WEIGHTS}})
        joined = " ".join(r["warnings"])
        self.assertIn("without an evidence reference", joined)
        self.assertIn("undated evidence", joined)
        self.assertIn("High Forgery Risk", joined)
        r = ec.assess({"assessed_at": "2999-01-01"})
        self.assertTrue(any("future" in w for w in r["warnings"]))

    def test_reputation_absent_level_and_employer_isolation(self):
        r = ec.score_reputation({"google_business_profile": {"level": "absent"}})
        self.assertIsNone(r["score"])  # absence never a zero sentiment score
        with self.assertRaises(ValueError):
            ec.score_reputation({"google_business_profile":
                                 {"status": "not_present", "review_count": 5}})
        r = ec.score_reputation({"country": "BR", "sector": "employer",
                                 "google_business_profile": {"rating": 1, "scale": 5},
                                 "glassdoor": {"rating": 5, "scale": 5}})
        self.assertEqual(r["score"], 100.0)  # employer sentiment only
        self.assertEqual(r["excluded_platforms"], ["google_business_profile"])
        # key/sector/country normalization + native country name
        r = ec.score_reputation({"country": "Deutschland", "sector": "hospitality",
                                 "reclame-aqui": {"rating": 10, "scale": 10}})
        self.assertEqual(r["country"], "DE")
        self.assertEqual(r["sector"], "travel")

    def test_wilson_interval_and_aliases(self):
        out = ec.trust_weighted_share([100, 0, None], 10)
        self.assertEqual(out["raw_citation_share_wilson95"], [0.1078, 0.6032])
        r = ec.assess({})
        self.assertEqual(r["verification_status"], r["status"])
        self.assertEqual(r["eeat_weights_version"], r["weights_version"])

    def test_cli_bom_and_asof_guard(self):
        import tempfile, os
        with tempfile.NamedTemporaryFile("wb", suffix=".json", delete=False) as f:
            f.write(b'\xef\xbb\xbf{"entity":"e"}')
            bom = f.name
        try:
            self.assertEqual(ec.main(["--evidence", bom]), 0)
        finally:
            os.unlink(bom)
        with self.assertRaises(SystemExit):
            ec.main(["--citations", str(ROOT / "examples/citations.example.json"),
                     "--as-of", "2026-12-16"])

    def test_format_topic_and_date_without_entity(self):
        out = ec.format_text(ec.assess({"claim_topic": "health",
                                        "assessed_at": "2026-12-01"}))
        self.assertIn("topic: health", out)
        self.assertIn("Assessed: 2026-12-01", out)


class TestFuzzRealisticTerms(unittest.TestCase):
    """Varied/fuzz/realistic: PT terms, multilingual pages, Yoast JSON-LD,
    look-alike hosts, credential leaks, hidden ancestors."""

    def test_entity_and_evidence_url_never_leak_credentials(self):
        r = ec.assess({"entity": "https://user:secret@example.com/p?token=abc"})
        self.assertEqual(r["entity"], "https://example.com/p")
        self.assertEqual(ec.assess({"entity": "example.com?token=abc"})["entity"],
                         "example.com")
        sig = ec.assess({"site": {"primary_sources": {
            "level": "declared", "evidence_url": "/evidence?token=abc#x"}}})
        self.assertEqual(sig["site_eeat"]["signals"]["primary_sources"]
                         ["evidence_url"], "/evidence")
        self.assertEqual(ec._sanitize_evidence_url(
            "https://[2001:db8::1]:8443/x?token=a"),
            "https://[2001:db8::1]:8443/x")

    def test_profile_lookalike_hosts_rejected(self):
        for href in ("https://scholar.google.evil.com/citations?user=abc",
                     "https://fakelattes.cnpq.br/1234567890123456",
                     "https://linkedin.com/in/---"):
            ev = ec.extract_html_signals(f'<a href="{href}">x</a>', "https://x.com")
            self.assertEqual(ev["author"]["credentials_corroborated"],
                             "unknown", href)
        ev = ec.extract_html_signals(
            '<a href="https://scholar.google.com.br/citations?user=abc">x</a>',
            "https://x.com")
        self.assertEqual(ev["author"]["credentials_corroborated"], "declared")

    def test_base_external_without_page_url_not_own(self):
        ev = ec.extract_html_signals(
            '<base href="https://evil.example/"><a href="/about">x</a>', "")
        self.assertEqual(ev["site"]["identity_transparency"], "unknown")

    def test_registrable_ip_and_br_categories(self):
        self.assertNotEqual(ec._registrable("192.168.1.10"),
                            ec._registrable("10.0.1.10"))
        self.assertNotEqual(ec._registrable("court1.jus.br"),
                            ec._registrable("court2.jus.br"))
        self.assertEqual(ec._registrable("www.jornal.example.com.br"),
                         "example.com.br")

    def test_non_latin_author_names(self):
        for name in ("王小明", "Владимир Путин", "محمد علي",
                     "Γιώργος Παπαδόπουλος", "田中健", "Anna Müller"):
            ev = ec.extract_html_signals(
                f'<meta name="author" content="{name}">', "https://x.com")
            self.assertEqual(ev["author"]["identity_verifiable"],
                             "declared", name)

    def test_jsonld_id_reference_yoast_style(self):
        html = ('<script type="application/ld+json">{"@graph":['
                '{"@type":"NewsArticle","author":{"@id":"https://x.com/#p"}},'
                '{"@type":"Person","@id":"https://x.com/#p",'
                '"name":"Maria Silva"}]}</script>')
        ev = ec.extract_html_signals(html, "https://x.com")
        self.assertEqual(ev["author"]["identity_verifiable"], "declared")

    def test_pt_es_terms_and_accented_keys(self):
        for level, value in (("corroborado", 1.0), ("declarada", 0.5),
                             ("ausente", 0.0), ("desconhecido", None),
                             ("desconocido", None)):
            r = ec.assess({"site": {"identity_transparency": level}})
            self.assertEqual(r["site_eeat"]["signals"]
                             ["identity_transparency"]["value"], value, level)
        r = ec.score_reputation({"country": "Brasil", "sector": "saúde",
                                 "Google Meu Negócio": {"rating": 4.5, "scale": 5},
                                 "consumidor.gov.br": "não presente"})
        self.assertEqual((r["country"], r["sector"]), ("BR", "healthcare"))
        self.assertEqual(r["assessed_platforms"], ["google_business_profile"])
        r = ec.score_reputation({"sector": "saas",
                                 "g2": {"rating": 4, "scale": 5}},
                                sector="software")
        self.assertEqual(r["sector"], "software")

    def test_multilingual_paths_segment_equality(self):
        for href in ("/fale-conosco", "/institucional", "/acerca-de",
                     "/contacto", "/kontakt", "/a-propos", "/contatti",
                     "/about-us", "/sobre.html"):
            ev = ec.extract_html_signals(f'<a href="{href}">x</a>', "https://x.com")
            self.assertEqual(ev["site"]["identity_transparency"], "declared", href)
        for href in ("/sobre-o-produto", "/contato-publicitario",
                     "/equipe-de-vendas"):
            ev = ec.extract_html_signals(f'<a href="{href}">x</a>', "https://x.com")
            self.assertEqual(ev["site"]["identity_transparency"], "unknown", href)
        ev = ec.extract_html_signals('<a href="/correcciones">x</a>', "https://x.com")
        self.assertEqual(ev["site"]["editorial_policy_corrections"], "declared")

    def test_hidden_ancestor_and_og_author(self):
        ev = ec.extract_html_signals(
            '<div style="display:none"><a href="/about">x</a></div>', "https://x.com")
        self.assertEqual(ev["site"]["identity_transparency"], "unknown")
        ev = ec.extract_html_signals(
            '<meta property="article:author" '
            'content="https://x.com/author/jane-smith">', "https://x.com")
        self.assertEqual(ev["site"]["authorship_system"], "declared")
        self.assertEqual(ev["author"]["identity_verifiable"], "unknown")

    def test_realistic_wordpress_pt_news(self):
        html = ('<meta property="article:author" '
                'content="https://jornal.example.com.br/author/maria/">'
                '<script type="application/ld+json">{"@graph":['
                '{"@type":"NewsArticle","author":{"@id":"https://jornal.example.com.br/#p"}},'
                '{"@type":"Person","@id":"https://jornal.example.com.br/#p",'
                '"name":"Maria Silva"}]}</script>'
                '<a href="/quem-somos">q</a><a href="/expediente">e</a>'
                '<a href="/politica-de-correcoes">c</a><a href="/privacidade">p</a>'
                '<a href="https://www.gov.br/x">1</a>'
                '<a href="https://www.ibge.gov.br/x">2</a>'
                '<a href="https://repositorio.usp.br/x">3</a>'
                '<a href="https://www.linkedin.com/in/maria-silva">in</a>')
        ev = ec.extract_html_signals(html, "https://jornal.example.com.br/n")
        self.assertTrue(all(v == "declared" for v in ev["site"].values()))
        self.assertTrue(all(v == "declared" for v in ev["author"].values()))
        self.assertIsNone(ec.assess(ev)["veracity_weight"])

    def test_strict_dates_and_surrogate_safety(self):
        with self.assertRaises(ValueError):
            ec.assess({"assessed_at": 20261216})
        r = ec.assess({"entity": "Bad\ud800Name"})
        self.assertNotIn("\ud800", r["entity"])
        json.dumps(r).encode("utf-8")

    def test_fuzz_random_evidence_never_crashes(self):
        import random
        rng = random.Random(20261216)
        vals = [None, True, 0, 1, 0.5, -1, float("nan"), "", "declared",
                "corroborado", "x", [], {}, {"level": "declared"},
                {"rating": 9, "scale": 5}, "BR", "XX", "2026-13-45"]
        for _ in range(3000):
            ev = {}
            for k in rng.sample(["entity", "site", "author", "forgery",
                                 "reputation", "country", "sector",
                                 "assessed_at"], rng.randint(0, 5)):
                if k in ("site", "author", "forgery"):
                    ev[k] = {sk: rng.choice(vals) for sk in
                             rng.sample(list(ec.SITE_WEIGHTS) + ["bogus"], 3)}
                elif k == "reputation":
                    ev[k] = {rk: rng.choice(vals) for rk in
                             rng.sample(["google_business_profile", "bbb",
                                         "country", "sector", "bogus"], 3)}
                else:
                    ev[k] = rng.choice(vals)
            try:
                out = ec.assess(ev)
                json.dumps(out).encode("utf-8")
                ec.format_text(out)
            except ValueError:
                pass


class TestReal100(unittest.TestCase):
    """100 realistic cases (10 lenses x 10): docs/AUDIT-REAL-100.md."""

    def _identity(self, html):
        return ec.extract_html_signals(html, "https://site.example/post")["site"]["identity_transparency"]

    def _author(self, html):
        return ec.extract_html_signals(html, "https://site.example/post")["author"]

    def test_byline_generic_authors_not_named(self):
        for name in ("By Staff", "Written by Anonymous", "Por Equipe de Redação",
                     "Equipe Editorial", "News Desk"):
            ev = self._author(f'<meta name="author" content="{name}">')
            self.assertEqual(ev["identity_verifiable"], "unknown", name)
        for name in ("By John Smith", "Agência Brasil", "Dr. Maria Silva"):
            ev = self._author(f'<meta name="author" content="{name}">')
            self.assertEqual(ev["identity_verifiable"], "declared", name)

    def test_css_hidden_links_not_evidence(self):
        for html in ('<a class="hidden" href="/about">x</a>',
                     '<a class="sr-only" href="/about">x</a>',
                     '<a style="visibility:collapse" href="/about">x</a>',
                     '<a style="font-size:0" href="/about">x</a>',
                     '<a style="color:transparent" href="/about">x</a>',
                     '<a style="position:absolute;left:-9999px" href="/about">x</a>',
                     '<a style="clip-path:inset(100%)" href="/about">x</a>'):
            self.assertEqual(self._identity(html), "unknown", html)
        self.assertEqual(self._identity('<a href="/about">x</a>'), "declared")

    def test_creator_metas_and_jsonld_profiles(self):
        for meta in ('<meta name="DC.creator" content="Maria Silva">',
                     '<meta name="citation_author" content="Maria Silva">',
                     '<meta name="dcterms.creator" content="Maria Silva">'):
            self.assertEqual(self._author(meta)["identity_verifiable"], "declared")
        same_as = ('<script type="application/ld+json">{"@type":"Article",'
                   '"author":{"@type":"Person","name":"Maria Silva",'
                   '"sameAs":["https://linkedin.com/in/maria-silva"]}}</script>')
        self.assertEqual(self._author(same_as)["credentials_corroborated"], "declared")
        rel_me = '<link rel="me" href="https://linkedin.com/in/maria-silva">'
        self.assertEqual(self._author(rel_me)["credentials_corroborated"], "declared")

    def test_jsonld_comment_review_author_ignored_and_cross_script_graph(self):
        for typ in ("Comment", "Review"):
            html = (f'<script type="application/ld+json">{{"@type":"{typ}",'
                    '"author":{"name":"Maria Silva"}}</script>')
            self.assertEqual(self._author(html)["identity_verifiable"], "unknown", typ)
        cross = ('<script type="application/ld+json">{"@type":"Article","author":{"@id":"#p"}}</script>'
                 '<script type="application/ld+json">{"@id":"#p","@type":"Person","name":"Maria Silva"}</script>')
        self.assertEqual(self._author(cross)["identity_verifiable"], "declared")

    def test_reputation_real_formats(self):
        r = ec.score_reputation({"country": "BR", "platforms": {"reclame_aqui": {"rating": 8.2}}})
        self.assertEqual(r["score"], 82.0)  # platform default scale 10
        r = ec.score_reputation({"country": "US", "platforms": {"bbb": {"grade": "A+"}}})
        self.assertGreaterEqual(r["score"], 90)
        r = ec.score_reputation({"country": "US", "platforms": {"bbb": {"grade": "F"}}})
        self.assertLess(r["score"], 40)
        with self.assertRaises(ValueError):
            ec.score_reputation({"google_business_profile": {"status": "present"}})
        with self.assertRaises(ValueError):  # strict types kept from AUDIT-100
            ec.score_reputation({"google_business_profile": {"rating": "4.6", "scale": 5}})

    def test_sector_aliases_real_words(self):
        self.assertEqual(ec.score_reputation({"sector": "health care"})["sector"], "healthcare")
        self.assertEqual(ec.score_reputation({"sector": "travel & hospitality"})["sector"], "travel")

    def test_per_signal_staleness_warnings(self):
        ev = {"entity": "x.example", "assessed_at": "2026-12-01",
              "site": {"primary_sources": {"level": "corroborated", "evidence": "x",
                                           "assessed_at": "2020-01-01"}},
              "author": {"identity_verifiable": {"level": "declared",
                                                 "assessed_at": "2027-06-01"}},
              "reputation": {"google_business_profile": {"rating": 4, "scale": 5,
                                                         "assessed_at": "2020-01-01"}}}
        warnings = " ".join(ec.assess(ev, as_of="2026-12-16")["warnings"])
        self.assertIn("site.primary_sources", warnings)
        self.assertIn("future", warnings)
        self.assertIn("reputation.google_business_profile", warnings)

class TestAuditLoopUnlimited(unittest.TestCase):
    """Loop-until-resolved pass (16/12/2026): overflow, contradictions,
    archive paths, hidden variants, JSON-LD types, generic bylines."""

    def test_huge_ints_rejected_not_overflow(self):
        for fn in (lambda: ec.score_stage({"identity_transparency": 10**400}, ec.SITE_WEIGHTS),
                   lambda: ec.trust_weighted_share([], 10**400),
                   lambda: ec.trust_weighted_share([10**400], 1),
                   lambda: ec.score_reputation(
                       {"google_business_profile": {"rating": 10**400, "scale": 5}})):
            with self.assertRaises(ValueError):
                fn()

    def test_reputation_contradictions_rejected(self):
        for sig in ({"bbb": {"status": "not_present", "grade": "A+"}},
                    {"google_business_profile": {"level": "absent", "rating": 5}},
                    {"google_business_profile": {"grade": "A+"}},  # grade is BBB-only
                    {"review_platforms": 1, "trustpilot": 1}):  # legacy double count
            with self.assertRaises(ValueError):
                ec.score_reputation(sig, country="US")

    def test_reputation_aliases_and_consumidor_scale(self):
        r = ec.score_reputation({"country": "U.S.A.",
                                 "platforms": {"Trustpilot.com": 1, "BBB.org": 1}})
        self.assertEqual(r["country"], "US")
        self.assertEqual(sorted(r["assessed_platforms"]), ["bbb", "trustpilot"])
        r = ec.score_reputation({"country": "BR", "platforms": {
            "consumidor_gov_br": {"rating": 85}}})  # default scale 100
        self.assertEqual(r["score"], 85.0)

    def test_archive_paths_do_not_prove_identity(self):
        for path in ("/category/about", "/2026/01/about", "/tag/privacy"):
            site = ec.extract_html_signals(f'<a href="{path}">x</a>',
                                           "https://ex.com/post")["site"]
            self.assertEqual(site["identity_transparency"], "unknown", path)
            self.assertEqual(site["security_compliance_ux"], "unknown", path)
        for path in ("/en/about", "/company/about-us", "/legal/privacy-policy"):
            site = ec.extract_html_signals(f'<a href="{path}">x</a>',
                                           "https://ex.com/post")["site"]
            self.assertTrue("declared" in site.values(), path)

    def test_noscript_and_hidden_variants(self):
        for html in ('<noscript><a href="/about">a</a></noscript>',
                     '<a href="/about" style="opacity:.0">a</a>',
                     '<a href="/about" style="transform:scale(0)">a</a>',
                     '<a href="/about" style="width:0;height:0;overflow:hidden">a</a>'):
            self.assertEqual(ec.extract_html_signals(html, "https://ex.com/")
                             ["site"]["identity_transparency"], "unknown", html)

    def test_primary_sources_not_search_or_marketplace(self):
        html = "".join(f'<a href="https://{h}/x">x</a>'
                       for h in ("google.com", "amazon.com", "wikipedia.org"))
        self.assertEqual(ec.extract_html_signals(html, "https://ex.com/")
                         ["site"]["primary_sources"], "unknown")

    def test_jsonld_non_article_author_ignored(self):
        for typ in ("WebSite", "Organization", "Person", "ProfilePage"):
            html = ('<script type="application/ld+json">{"@type":"' + typ +
                    '","author":{"@type":"Person","name":"Maria Silva"}}</script>')
            self.assertEqual(ec.extract_html_signals(html, "https://ex.com/")
                             ["author"]["identity_verifiable"], "unknown", typ)
        html = ('<script type="application/ld+json">{"@type":"NewsArticle",'
                '"author":{"@type":"Person","name":"Maria Silva"}}</script>')
        self.assertEqual(ec.extract_html_signals(html, "https://ex.com/")
                         ["author"]["identity_verifiable"], "declared")

    def test_generic_bylines_and_duplicate_attr(self):
        for name in ("AI Assistant", "ChatGPT", "Dr", "Equipe do G1", "Redação G1"):
            html = f'<meta name="author" content="{name}">'
            self.assertEqual(ec.extract_html_signals(html, "https://ex.com/")
                             ["author"]["identity_verifiable"], "unknown", name)
        # browsers keep the first duplicate attribute
        self.assertEqual(ec.extract_html_signals(
            '<a href="/x" href="/about">a</a>', "https://ex.com/")
            ["site"]["identity_transparency"], "unknown")

    def test_provisional_scores_labelled_and_warned(self):
        r = ec.assess({"entity": "x", "country": "BR",
                       "site": {"identity_transparency": "corroborated"},
                       "reputation": {"hellopeter": {"rating": 5}}})
        text = ec.format_text(r)
        self.assertIn("provisional", text)
        self.assertTrue(any("provisional sentiment" in w for w in r["warnings"]))
        self.assertTrue(any("without an evidence reference" in w
                            for w in r["warnings"]))

    def test_forgery_corroborated_needs_evidence_reference(self):
        ev = {"entity": "x", "claim_topic": "t", "assessed_at": "2026-12-16",
              "site": {k: "corroborated" for k in ec.SITE_WEIGHTS},
              "author": {k: "corroborated" for k in ec.AUTHOR_WEIGHTS},
              "forgery": {k: "corroborated" for k in ec.FORGERY_WEIGHTS}}
        warnings = " ".join(ec.assess(ev, as_of="2026-12-16")["warnings"])
        self.assertIn("forgery.repetition_cluster", warnings)


class TestSimulatedCalibration(unittest.TestCase):
    """Simulated labeled samples (docs/CALIBRATION-SIMULATED.md).

    Simulation only — these tests lock pipeline behaviour and the two
    corrections the rehearsal produced, not real-world accuracy.
    """

    def _farm(self):
        return {"entity": "sim-farm.example", "claim_topic": "t",
                "assessed_at": "2026-12-16",
                "site": {k: "declared" for k in ec.SITE_WEIGHTS},
                "author": {k: "declared" for k in ec.AUTHOR_WEIGHTS},
                "forgery": {k: 0.85 for k in ec.FORGERY_WEIGHTS}}

    def test_declared_everything_farm_risk_adjusted(self):
        r = ec.assess(self._farm(), as_of="2026-12-16")
        self.assertEqual(r["veracity_weight"], 50.0)  # declared inflation
        self.assertLess(r["risk_adjusted_weight"], 10.0)
        self.assertTrue(any("High Forgery Risk" in w for w in r["warnings"]))
        self.assertIn("Risk-Adjusted Weight", ec.format_text(r))

    def test_elevated_forgery_warns_below_vw_50(self):
        ev = self._farm()
        ev["author"]["credentials_corroborated"] = "absent"
        ev["forgery"] = {k: 0.7 for k in ec.FORGERY_WEIGHTS}
        r = ec.assess(ev, as_of="2026-12-16")
        self.assertLess(r["veracity_weight"], 50)
        self.assertTrue(any("Elevated Forgery Risk" in w for w in r["warnings"]))

    def test_risk_adjusted_none_without_forgery_evidence(self):
        ev = self._farm()
        del ev["forgery"]
        r = ec.assess(ev, as_of="2026-12-16")
        self.assertEqual(r["veracity_weight"], 50.0)
        self.assertIsNone(r["risk_adjusted_weight"])

    def test_simulated_dataset_invariants(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "simulated_calibration",
            Path(__file__).parent.parent / "tools" / "simulated_calibration.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        samples = mod.build_samples()
        self.assertEqual(len(samples), 100)
        self.assertTrue(all(s["simulation"] for s in samples))
        _, metrics = mod.calibrate(samples)
        self.assertEqual(metrics["coverage"], "95/100")
        self.assertGreater(metrics["spearman_trust_vs_risk_adjusted"],
                           metrics["spearman_trust_vs_vw"])
        means = [metrics["by_trust_label"][t]["risk_adjusted_mean"]
                 for t in range(4)]
        self.assertEqual(means, sorted(means))  # monotone after discount
