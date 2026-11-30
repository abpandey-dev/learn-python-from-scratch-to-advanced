"""Train the churn model and save it next to the API code.

    python train.py                       # uses data/churn_customers.csv, writes app/model.joblib
"""
import argparse
import json
from pathlib import Path

import joblib
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

HERE = Path(__file__).resolve().parent
CAT = ["plan", "contract", "region"]
NUM = ["tenure_months", "monthly_charge", "usage_hours", "support_tickets", "payment_failures", "last_login_days"]


def build_pipeline():
    prep = ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore"), CAT), ("num", StandardScaler(), NUM)])
    return Pipeline([("prep", prep), ("lr", LogisticRegression(max_iter=1000))])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(HERE / "data" / "churn_customers.csv"))
    ap.add_argument("--out", default=str(HERE / "app" / "model.joblib"))
    args = ap.parse_args()

    df = pd.read_csv(args.data)
    X, y = df[NUM + CAT], df["churned"]
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=0, stratify=y)
    auc = roc_auc_score(y_te, build_pipeline().fit(X_tr, y_tr).predict_proba(X_te)[:, 1])

    model = build_pipeline().fit(X, y)          # final model on all rows
    joblib.dump({"model": model, "features": NUM + CAT, "sklearn": sklearn.__version__, "holdout_auc": round(auc, 4)}, args.out)
    print(json.dumps({"saved": args.out, "rows": len(df), "holdout_auc": round(auc, 4), "sklearn": sklearn.__version__}))


if __name__ == "__main__":
    main()
