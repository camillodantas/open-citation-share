#!/usr/bin/env python3
"""Open Citation Share public API prototype (stdlib only, no dependencies).

Scientific/open tier: read-only scoring of caller-supplied evidence.
It never fetches URLs, never scrapes, and stores nothing. The hosted
deployment adds caching, per-key quotas and abuse controls (docs/API.md);
this prototype binds to localhost by default.

Endpoints:
  GET  /health              -> {"status": "ok", ...}
  GET  /v1/version          -> weights + api version
  POST /v1/assess           -> two-stage E-E-A-T assessment of evidence JSON
  POST /v1/citation-share   -> raw + trust-weighted share with Wilson interval
"""
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import eeat_checker as ec  # noqa: E402

API_VERSION = "v1"
MAX_BODY_BYTES = 256 * 1024
RATE_LIMIT_PER_MINUTE = 60


class RateLimiter:
    """Simple fixed-window limiter; hosted tier uses edge quotas instead."""

    MAX_KEYS = 10000  # bounded memory: key-spraying cannot grow this forever

    def __init__(self, limit=RATE_LIMIT_PER_MINUTE, window=60.0):
        self.limit = limit
        self.window = window
        self._hits = {}
        self._lock = threading.Lock()

    def allow(self, key, now=None):
        now = time.monotonic() if now is None else now
        with self._lock:
            if len(self._hits) >= self.MAX_KEYS and key not in self._hits:
                # prune expired buckets first; still full -> fail closed
                self._hits = {k: [t for t in v if now - t < self.window]
                              for k, v in self._hits.items()}
                self._hits = {k: v for k, v in self._hits.items() if v}
                if len(self._hits) >= self.MAX_KEYS:
                    return False
            bucket = [t for t in self._hits.get(key, []) if now - t < self.window]
            if len(bucket) >= self.limit:
                self._hits[key] = bucket
                return False
            bucket.append(now)
            self._hits[key] = bucket
            return True


def handle(method, path, body=b"", limiter=None, client="local"):
    """Pure request handler: returns (status, payload_dict). Testable offline."""
    if limiter is not None and not limiter.allow(client):
        return 429, {"error": "rate_limited", "detail": "too many requests; retry later"}
    route = path.split("?", 1)[0].rstrip("/") or "/"
    if method == "GET" and route in ("/health", "/"):
        return 200, {"status": "ok", "api_version": API_VERSION,
                     "weights_version": ec.WEIGHTS_VERSION}
    if route in ("/health", "/", "/v1/version") and method != "GET":
        return 405, {"error": "method_not_allowed", "detail": "use GET",
                     "allow": ["GET"]}
    if method == "GET" and route == "/v1/version":
        return 200, {"api_version": API_VERSION, "weights_version": ec.WEIGHTS_VERSION,
                     "measures": "verifiability, not truth, ranking or citation guarantees"}
    if route not in ("/v1/assess", "/v1/citation-share"):
        return 404, {"error": "not_found", "detail": "unknown route"}
    if method != "POST":
        return 405, {"error": "method_not_allowed", "detail": "use POST",
                     "allow": ["POST"]}
    if len(body) > MAX_BODY_BYTES:
        return 413, {"error": "payload_too_large", "detail": f"max {MAX_BODY_BYTES} bytes"}
    def _no_dupes(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj:
                raise ValueError(f"duplicate key: {k}")
            obj[k] = v
        return obj

    def _no_constants(name):
        raise ValueError(f"invalid constant: {name}")

    try:
        data = (json.loads(body.decode("utf-8"), object_pairs_hook=_no_dupes,
                           parse_constant=_no_constants) if body else None)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError, RecursionError):
        return 400, {"error": "invalid_json", "detail": "body must be UTF-8 JSON"}
    if not isinstance(data, dict):
        return 400, {"error": "invalid_body", "detail": "body must be a JSON object"}
    try:
        if route == "/v1/assess":
            # Evidence only: the API never fetches the entity's pages.
            return 200, ec.assess(data)
        extra = set(data) - {"total_answers", "veracity_weights"}
        if extra:
            return 400, {"error": "invalid_body",
                         "detail": f"unknown keys: {sorted(extra)}"}
        total = data.get("total_answers")
        weights = data.get("veracity_weights")
        if not isinstance(weights, list):
            return 400, {"error": "invalid_body",
                         "detail": "veracity_weights must be a list (null = unknown)"}
        return 200, ec.trust_weighted_share(weights, total)
    except (ValueError, TypeError) as exc:
        return 400, {"error": "invalid_evidence", "detail": str(exc)[:300]}


def make_handler(limiter):
    class Handler(BaseHTTPRequestHandler):
        timeout = 10  # slow-loris guard
        def _reply(self, method):
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = -1
            if length < 0:
                raw = b'{"error": "invalid_content_length"}'
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return
            body = self.rfile.read(min(length, MAX_BODY_BYTES + 1)) if length else b""
            status, payload = handle(method, self.path, body, limiter,
                                     client=self.client_address[0])
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            self._reply("GET")

        def do_POST(self):
            self._reply("POST")

        def do_PUT(self):
            self._reply("PUT")

        def do_DELETE(self):
            self._reply("DELETE")

        def do_PATCH(self):
            self._reply("PATCH")

        def log_message(self, *args):  # no request logging of evidence
            pass

    return Handler


def main(argv=None):
    import argparse
    p = argparse.ArgumentParser(description="Open Citation Share API prototype")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8765)
    args = p.parse_args(argv)
    server = ThreadingHTTPServer((args.host, args.port), make_handler(RateLimiter()))
    print(f"Open Citation Share API {API_VERSION} on http://{args.host}:{args.port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
