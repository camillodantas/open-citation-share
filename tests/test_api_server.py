import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import api_server as api

ROOT = Path(__file__).resolve().parents[1]


class TestApi(unittest.TestCase):
    def test_health_and_version(self):
        status, payload = api.handle("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(payload["status"], "ok")
        status, payload = api.handle("GET", "/v1/version")
        self.assertEqual(status, 200)
        self.assertIn("weights_version", payload)

    def test_assess_strong_example(self):
        body = (ROOT / "examples/eeat-evidence.example.json").read_bytes()
        status, payload = api.handle("POST", "/v1/assess", body)
        self.assertEqual(status, 200)
        self.assertEqual(payload["veracity_weight"], 78.7)

    def test_citation_share(self):
        body = json.dumps({"total_answers": 100,
                           "veracity_weights": [80, None]}).encode()
        status, payload = api.handle("POST", "/v1/citation-share", body)
        self.assertEqual(status, 200)
        self.assertEqual(payload["raw_citation_share"], 0.02)
        self.assertLess(payload["trust_weighted_citation_share"],
                        payload["trust_weighted_citation_share_max"])

    def test_rejects_bad_input(self):
        self.assertEqual(api.handle("POST", "/v1/assess", b"not json")[0], 400)
        self.assertEqual(api.handle("POST", "/v1/assess", b"[1]")[0], 400)
        self.assertEqual(api.handle("GET", "/nope")[0], 404)
        self.assertEqual(api.handle("POST", "/v1/assess",
                                    b"x" * (api.MAX_BODY_BYTES + 1))[0], 413)
        body = json.dumps({"total_answers": 0, "veracity_weights": []}).encode()
        self.assertEqual(api.handle("POST", "/v1/citation-share", body)[0], 400)

    def test_rate_limit(self):
        limiter = api.RateLimiter(limit=2, window=60)
        self.assertEqual(api.handle("GET", "/health", limiter=limiter)[0], 200)
        self.assertEqual(api.handle("GET", "/health", limiter=limiter)[0], 200)
        self.assertEqual(api.handle("GET", "/health", limiter=limiter)[0], 429)


    def test_strict_json_and_methods(self):
        # duplicate keys / NaN / Infinity: CLI rejects, API must too
        self.assertEqual(api.handle("POST", "/v1/assess",
                                    b'{"entity":"a","entity":"b"}')[0], 400)
        self.assertEqual(api.handle(
            "POST", "/v1/citation-share",
            b'{"total_answers":10,"veracity_weights":[NaN]}')[0], 400)
        self.assertEqual(api.handle("PUT", "/v1/assess", b"{}")[0], 405)
        self.assertEqual(api.handle("HEAD", "/health")[0], 405)
        self.assertEqual(api.handle(
            "POST", "/v1/citation-share",
            b'{"total_answers":10,"veracity_weights":[50],"admin":true}')[0], 400)

    def test_rate_limiter_bounded_memory(self):
        limiter = api.RateLimiter(limit=2, window=60)
        for i in range(api.RateLimiter.MAX_KEYS + 500):
            limiter.allow(f"ip{i}", now=0)
        self.assertLessEqual(len(limiter._hits), api.RateLimiter.MAX_KEYS)
        # after window expires, pruning frees space again
        self.assertTrue(limiter.allow("new-ip", now=10000))


if __name__ == "__main__":
    unittest.main()
