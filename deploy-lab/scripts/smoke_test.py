"""Smoke-test the deployed API.   python scripts/smoke_test.py https://<id>.lambda-url.<region>.on.aws/"""
import json
import sys
import urllib.error
import urllib.request

from events import GOOD

base = sys.argv[1].rstrip("/")


def call(method, path, body=None):
    req = urllib.request.Request(base + path, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={"content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:200]


checks = [("GET /health", call("GET", "/health"), 200), ("POST /predict", call("POST", "/predict", GOOD), 200),
          ("POST /predict (bad input)", call("POST", "/predict", {**GOOD, "plan": "gold"}), 422)]
for name, (status, body), want in checks:
    print(f"{'PASS' if status == want else 'FAIL'}  {name}: {status} {body if status != 422 else ''}")
sys.exit(0 if all(s == w for _, (s, _), w in checks) else 1)
