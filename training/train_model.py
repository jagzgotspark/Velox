import pandas as pd
import numpy as np
import xgboost as xgb
import pickle
import json
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, roc_auc_score
from sqlalchemy import create_engine

DATABASE_URL = "postgresql://velox:velox_dev@localhost:5434/velox"
engine = create_engine(DATABASE_URL)

print("Loading data from PostgreSQL...")
df = pd.read_sql("SELECT * FROM feature_snapshots WHERE labeled = TRUE", engine)
print(f"Loaded {len(df)} rows")

FEATURE_COLS = ["clicks_5min", "purchase_count_1hr", "session_total_spend"]
X = df[FEATURE_COLS]
y = df["label"]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

print(f"Train size: {len(X_train)} | Test size: {len(X_test)}")
print(f"Train positive rate: {y_train.mean():.2%} | Test positive rate: {y_test.mean():.2%}")

scale_pos_weight = (y_train == 0).sum() / (y_train == 1).sum()

model = xgb.XGBClassifier(
    n_estimators=100,
    max_depth=4,
    learning_rate=0.1,
    eval_metric="logloss",
    scale_pos_weight=scale_pos_weight
)
model.fit(X_train, y_train)

preds = model.predict(X_test)
probs = model.predict_proba(X_test)[:, 1]

print("\n--- Evaluation ---")
print(classification_report(y_test, preds))
print(f"ROC-AUC: {roc_auc_score(y_test, probs):.4f}")

print("\n--- Feature Importance ---")
for feat, imp in zip(FEATURE_COLS, model.feature_importances_):
    print(f"{feat}: {imp:.4f}")

with open("training/model.pkl", "wb") as f:
    pickle.dump(model, f)
print("\nModel saved to training/model.pkl")

baseline = {
    col: {
        "mean": float(X_train[col].mean()),
        "std": float(X_train[col].std()),
        "min": float(X_train[col].min()),
        "max": float(X_train[col].max()),
        "percentiles": [float(p) for p in np.percentile(X_train[col], [10,20,30,40,50,60,70,80,90,100])]
    }
    for col in FEATURE_COLS
}

with open("training/baseline.json", "w") as f:
    json.dump(baseline, f, indent=2)
print("Baseline saved to training/baseline.json")
