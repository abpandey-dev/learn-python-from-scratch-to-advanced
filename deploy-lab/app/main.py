"""Churn scoring API: validated input, a lazily loaded model, structured logs and a health check."""
import json
import logging
import os
import time
import uuid
from functools import lru_cache
from pathlib import Path
from typing import Literal

import joblib
import pandas as pd
from fastapi import FastAPI, Request
from pydantic import BaseModel, Field

MODEL_PATH = Path(os.getenv("MODEL_PATH", Path(__file__).with_name("model.joblib")))
MODEL_VERSION = os.getenv("MODEL_VERSION", "dev")

log = logging.getLogger("churn-api")
log.setLevel(logging.INFO)
if not log.handlers:
    h = logging.StreamHandler()
    h.setFormatter(logging.Formatter("%(message)s"))   # one JSON object per line → easy to query in CloudWatch
    log.addHandler(h)
log.propagate = False

app = FastAPI(title="Churn scoring API", version="1.0.0")


class Customer(BaseModel):
    tenure_months: int = Field(ge=0, le=600)
    plan: Literal["basic", "standard", "premium"]
    contract: Literal["monthly", "annual"]
    region: Literal["North", "South", "East", "West"]
    monthly_charge: float = Field(gt=0, le=100_000)
    usage_hours: float = Field(ge=0, le=1000)
    support_tickets: int = Field(ge=0, le=100)
    payment_failures: int = Field(ge=0, le=100)
    last_login_days: int = Field(ge=0, le=3650)


@lru_cache(maxsize=1)
def get_model():
    """Load once per container. On Lambda this happens on the first request after a cold start."""
    return joblib.load(MODEL_PATH)


def risk(p):
    return "high" if p >= 0.5 else "medium" if p >= 0.2 else "low"


@app.middleware("http")
async def access_log(request: Request, call_next):
    request_id = request.headers.get("x-request-id") or uuid.uuid4().hex[:12]
    start = time.perf_counter()
    response = await call_next(request)
    response.headers["x-request-id"] = request_id
    log.info(json.dumps({"event": "request", "request_id": request_id, "method": request.method, "path": request.url.path,
                         "status": response.status_code, "ms": round((time.perf_counter() - start) * 1000, 1),
                         "model_version": MODEL_VERSION}))
    return response


@app.get("/health")
def health():
    bundle = get_model()
    return {"status": "ok", "model_version": MODEL_VERSION, "holdout_auc": bundle["holdout_auc"]}


@app.post("/predict")
def predict(customer: Customer):
    bundle = get_model()
    row = pd.DataFrame([customer.model_dump()])[bundle["features"]]
    p = float(bundle["model"].predict_proba(row)[0, 1])
    return {"churn_probability": round(p, 4), "risk": risk(p), "model_version": MODEL_VERSION}


class Batch(BaseModel):
    customers: list[Customer] = Field(min_length=1, max_length=100)


@app.post("/predict/batch")
def predict_batch(batch: Batch):
    bundle = get_model()
    rows = pd.DataFrame([c.model_dump() for c in batch.customers])[bundle["features"]]
    ps = bundle["model"].predict_proba(rows)[:, 1]
    return {"predictions": [{"churn_probability": round(float(p), 4), "risk": risk(float(p))} for p in ps], "model_version": MODEL_VERSION}
