import pickle
import time
import redis
import json
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Velox Model Server")

r = redis.Redis(host="localhost", port=6380, decode_responses=True)

with open("training/model.pkl", "rb") as f:
    model = pickle.load(f)

FEATURE_COLS = ["clicks_5min", "purchase_count_1hr", "session_total_spend"]

class PredictionResponse(BaseModel):
    user_id: str
    will_purchase: bool
    probability: float
    latency_ms: float
    features_used: dict

@app.get("/predict/{user_id}", response_model=PredictionResponse)
def predict(user_id: str):
    start = time.perf_counter()

    feature_key = f"features:{user_id}"
    raw_features = r.get(feature_key)

    if raw_features is None:
        raise HTTPException(
            status_code=404,
            detail=f"No features found for {user_id}. User may be inactive or unknown."
        )

    features = json.loads(raw_features)
    feature_vector = [[features[col] for col in FEATURE_COLS]]

    probability = float(model.predict_proba(feature_vector)[0][1])
    will_purchase = probability >= 0.5

    latency_ms = (time.perf_counter() - start) * 1000

    return PredictionResponse(
        user_id=user_id,
        will_purchase=will_purchase,
        probability=round(probability, 4),
        latency_ms=round(latency_ms, 3),
        features_used={col: features[col] for col in FEATURE_COLS}
    )

@app.get("/health")
def health():
    return {"status": "ok"}
