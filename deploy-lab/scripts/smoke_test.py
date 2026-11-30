"""Smoke-test the deployed API.   python scripts/smoke_test.py https://<id>.lambda-url.<region>.on.aws/"""
import json
import sys
import urllib.error
import urllib.request

from events import GOOD


def call(base, method, path, body=None):
    req = urllib.request.Request(base + path, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={"content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:200]


def main(base):
    base = base.rstrip("/")
    checks = [("GET /health", call(base, "GET", "/health"), 200),
              ("POST /predict", call(base, "POST", "/predict", GOOD), 200),
              ("POST /predict (bad input)", call(base, "POST", "/predict", {**GOOD, "plan": "gold"}), 422)]
    for name, (status, body), want in checks:
        print(f"{'PASS' if status == want else 'FAIL'}  {name}: {status} {body if status != 422 else ''}")
    return all(s == w for _, (s, _), w in checks)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python smoke_test.py <function-url>")
    sys.exit(0 if main(sys.argv[1]) else 1)
