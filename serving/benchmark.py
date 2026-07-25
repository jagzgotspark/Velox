import requests
import time
import random
import statistics

URL = "http://localhost:8000/predict/user_{}"
NUM_REQUESTS = 200

latencies = []
errors = 0

print(f"Running {NUM_REQUESTS} requests...")

for i in range(NUM_REQUESTS):
    user_id = random.randint(1, 50)
    try:
        start = time.perf_counter()
        resp = requests.get(URL.format(user_id), timeout=5)
        end = time.perf_counter()

        if resp.status_code == 200:
            latencies.append((end - start) * 1000)
        else:
            errors += 1
    except Exception:
        errors += 1

latencies.sort()
p50 = statistics.median(latencies)
p95 = latencies[int(len(latencies) * 0.95)]
p99 = latencies[int(len(latencies) * 0.99)]

print(f"\n--- Latency Report ({len(latencies)} successful / {errors} errors) ---")
print(f"p50:  {p50:.2f}ms")
print(f"p95:  {p95:.2f}ms")
print(f"p99:  {p99:.2f}ms")
print(f"min:  {min(latencies):.2f}ms")
print(f"max:  {max(latencies):.2f}ms")
