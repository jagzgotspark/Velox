import pickle
import time
import redis
import json
import subprocess
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from collections import deque
from threading import Lock

app = FastAPI(title="Velox Model Server")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

r = redis.Redis(host="localhost", port=6380, decode_responses=True)

with open("training/model.pkl", "rb") as f:
    model = pickle.load(f)

FEATURE_COLS = ["clicks_5min", "purchase_count_1hr", "session_total_spend"]

latency_window = deque(maxlen=200)
request_count = 0
lock = Lock()

class PredictionResponse(BaseModel):
    user_id: str
    will_purchase: bool
    probability: float
    latency_ms: float
    features_used: dict

@app.get("/predict/{user_id}", response_model=PredictionResponse)
def predict(user_id: str):
    global request_count
    start = time.perf_counter()

    feature_key = f"features:{user_id}"
    raw_features = r.get(feature_key)

    if raw_features is None:
        raise HTTPException(
            status_code=404,
            detail=f"No features found for {user_id}."
        )

    features = json.loads(raw_features)
    feature_vector = [[features[col] for col in FEATURE_COLS]]

    probability = float(model.predict_proba(feature_vector)[0][1])
    will_purchase = probability >= 0.5

    latency_ms = (time.perf_counter() - start) * 1000

    with lock:
        latency_window.append(latency_ms)
        request_count += 1

    return PredictionResponse(
        user_id=user_id,
        will_purchase=will_purchase,
        probability=round(probability, 4),
        latency_ms=round(latency_ms, 3),
        features_used={col: features[col] for col in FEATURE_COLS}
    )

@app.get("/metrics")
def metrics():
    with lock:
        latencies = sorted(latency_window)
        total = request_count

    if latencies:
        p50 = latencies[int(len(latencies) * 0.50)]
        p95 = latencies[int(len(latencies) * 0.95)]
        p99 = latencies[int(len(latencies) * 0.99)]
    else:
        p50 = p95 = p99 = 0

    drift_scores = get_drift_scores()

    active_users = len(r.keys("features:user_*"))

    return {
        "total_requests": total,
        "active_users": active_users,
        "latency": {
            "p50": round(p50, 2),
            "p95": round(p95, 2),
            "p99": round(p99, 2),
            "samples": latencies[-20:] if latencies else []
        },
        "drift": drift_scores
    }

def get_drift_scores():
    try:
        import json as j
        import numpy as np

        with open("training/baseline.json") as f:
            baseline = j.load(f)

        keys = r.keys("features:user_*")
        live = {col: [] for col in FEATURE_COLS}

        for key in keys:
            raw = r.get(key)
            if raw:
                data = j.loads(raw)
                for col in FEATURE_COLS:
                    if col in data:
                        live[col].append(float(data[col]))

        if len(live["clicks_5min"]) < 5:
            return {col: {"psi": 0, "status": "insufficient_data"} for col in FEATURE_COLS}

        result = {}
        for col in FEATURE_COLS:
            b = baseline[col]
            live_values = live[col]

            bin_edges = b["percentiles"].copy()
            bin_edges.insert(0, min(b["min"], min(live_values)) - 1)
            bin_edges[-1] = max(bin_edges[-1], max(live_values)) + 1

            counts, _ = np.histogram(live_values, bins=bin_edges)
            total = sum(counts)
            live_pcts = [max(c / total, 1e-4) for c in counts]
            base_pcts = [0.1] * 10

            psi = sum((l - b_) * np.log(l / b_) for b_, l in zip(base_pcts, live_pcts))

            if psi < 0.1:
                status = "ok"
            elif psi < 0.25:
                status = "warn"
            else:
                status = "alert"

            result[col] = {"psi": round(float(psi), 4), "status": status}

        return result
    except Exception as e:
        return {col: {"psi": 0, "status": "error"} for col in FEATURE_COLS}

@app.get("/health")
def health():
    return {"status": "ok"}
