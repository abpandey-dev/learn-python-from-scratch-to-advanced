import json

from fastapi.testclient import TestClient

from app.main import app
from events import GOOD, url_event
from lambda_handler import handler

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok" and body["holdout_auc"] > 0.7


def test_predict_high_risk_customer():
    r = client.post("/predict", json=GOOD)
    assert r.status_code == 200
    body = r.json()
    assert 0 <= body["churn_probability"] <= 1
    assert body["risk"] in {"low", "medium", "high"}
    assert "x-request-id" in r.headers


def test_loyal_customer_scores_lower_than_risky_one():
    loyal = {**GOOD, "tenure_months": 60, "contract": "annual", "support_tickets": 0, "payment_failures": 0, "last_login_days": 1}
    assert client.post("/predict", json=loyal).json()["churn_probability"] < client.post("/predict", json=GOOD).json()["churn_probability"]


def test_invalid_input_is_rejected_with_422():
    r = client.post("/predict", json={**GOOD, "plan": "gold", "tenure_months": -1})
    assert r.status_code == 422
    fields = {e["loc"][-1] for e in r.json()["detail"]}
    assert fields == {"plan", "tenure_months"}


def test_batch():
    r = client.post("/predict/batch", json={"customers": [GOOD, {**GOOD, "tenure_months": 48}]})
    assert r.status_code == 200 and len(r.json()["predictions"]) == 2
    assert client.post("/predict/batch", json={"customers": [GOOD] * 101}).status_code == 422


def test_lambda_handler_with_a_function_url_event():
    out = handler(url_event("POST", "/predict", GOOD), None)
    assert out["statusCode"] == 200
    assert 0 <= json.loads(out["body"])["churn_probability"] <= 1
    assert handler(url_event("GET", "/health"), None)["statusCode"] == 200
    assert handler(url_event("POST", "/predict", {"plan": "basic"}), None)["statusCode"] == 422
