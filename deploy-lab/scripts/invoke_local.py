"""Check the container through the Lambda runtime emulator that's built into the AWS base image.

    docker run -d -p 9000:8080 churn-api:local
    python scripts/invoke_local.py            # posts Function URL events, like AWS would
"""
import json
import sys
import time
import urllib.request

from events import GOOD, url_event

URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:9000/2015-03-31/functions/function/invocations"


def invoke(event):
    req = urllib.request.Request(URL, data=json.dumps(event).encode(), headers={"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def main():
    for attempt in range(20):                 # the container needs a moment to start
        try:
            health = invoke(url_event("GET", "/health"))
            break
        except OSError:
            time.sleep(1)
    else:
        sys.exit("emulator did not answer")
    start = time.perf_counter()
    pred = invoke(url_event("POST", "/predict", GOOD))
    ms = (time.perf_counter() - start) * 1000
    bad = invoke(url_event("POST", "/predict", {**GOOD, "plan": "gold"}))
    print("health :", health["statusCode"], health["body"])
    print("predict:", pred["statusCode"], pred["body"], f"({ms:.0f} ms)")
    print("invalid:", bad["statusCode"])
    p = json.loads(pred["body"])["churn_probability"]
    ok = health["statusCode"] == 200 and pred["statusCode"] == 200 and 0 <= p <= 1 and bad["statusCode"] == 422
    print("RESULT:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
