import json
import numpy as np
import redis
import warnings

r = redis.Redis(host="localhost", port=6380, decode_responses=True)

with open("training/baseline.json") as f:
    BASELINE = json.load(f)

FEATURE_COLS = ["clicks_5min", "purchase_count_1hr", "session_total_spend"]

PSI_THRESHOLD_WARN = 0.1
PSI_THRESHOLD_ALERT = 0.25

def compute_psi(baseline_percents, live_percents, epsilon=1e-4):
    psi = 0.0
    for b, l in zip(baseline_percents, live_percents):
        b = max(b, epsilon)
        l = max(l, epsilon)
        psi += (l - b) * np.log(l / b)
    return psi

def get_live_features():
    keys = r.keys("features:user_*")
    features = {col: [] for col in FEATURE_COLS}

    for key in keys:
        raw = r.get(key)
        if raw:
            data = json.loads(raw)
            for col in FEATURE_COLS:
                if col in data:
                    features[col].append(float(data[col]))

    return features

def compute_bucket_percents(values, bin_edges):
    counts, _ = np.histogram(values, bins=bin_edges)
    total = sum(counts)
    if total == 0:
        return [1.0 / len(counts)] * len(counts)
    return [c / total for c in counts]

def run_drift_check():
    live = get_live_features()
    total_users = len(live["clicks_5min"])

    if total_users < 10:
        print(f"Not enough live users ({total_users}) for drift check. Need at least 10.")
        return

    print(f"Drift check on {total_users} live users\n")
    print(f"{'Feature':<25} {'PSI':>8}  {'Status'}")
    print("-" * 50)

    for col in FEATURE_COLS:
        baseline = BASELINE[col]
        live_values = live[col]

        bin_edges = baseline["percentiles"].copy()
        bin_edges.insert(0, min(baseline["min"], min(live_values)) - 1)
        bin_edges[-1] = max(bin_edges[-1], max(live_values)) + 1

        baseline_percents = [0.1] * 10
        live_percents = compute_bucket_percents(live_values, bin_edges)

        psi = compute_psi(baseline_percents, live_percents)

        if psi < PSI_THRESHOLD_WARN:
            status = "OK"
        elif psi < PSI_THRESHOLD_ALERT:
            status = "WARN"
        else:
            status = "ALERT - consider retraining"

        print(f"{col:<25} {psi:>8.4f}  {status}")

    print()

if __name__ == "__main__":
    run_drift_check()
