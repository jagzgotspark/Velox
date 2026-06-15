import redis
import json
from datetime import datetime, timezone

r = redis.Redis(host="localhost", port=6379, decode_responses=True)

WINDOW_5MIN = 300
WINDOW_1HR = 3600

def process_event(event):
    user_id = event["user_id"]
    event_type = event["event_type"]
    price = float(event["price"])
    now = datetime.now(timezone.utc).timestamp()

    _record_event(user_id, now, event_type, price)

    features = {
        "user_id": user_id,
        "clicks_5min": _count_events_in_window(user_id, now, WINDOW_5MIN),
        "purchase_count_1hr": _count_purchases_in_window(user_id, now, WINDOW_1HR),
        "session_total_spend": _get_session_spend(user_id),
        "computed_at": datetime.now(timezone.utc).isoformat()
    }

    feature_key = f"features:{user_id}"
    r.setex(feature_key, WINDOW_1HR, json.dumps(features))

    return features

def _record_event(user_id, timestamp, event_type, price):
    events_key = f"events:{user_id}"
    event_data = json.dumps({
        "ts": timestamp,
        "type": event_type,
        "price": price
    })
    r.rpush(events_key, event_data)
    r.expire(events_key, WINDOW_1HR)

def _count_events_in_window(user_id, now, window_seconds):
    events_key = f"events:{user_id}"
    all_events = r.lrange(events_key, 0, -1)
    cutoff = now - window_seconds
    return sum(
        1 for e in all_events
        if json.loads(e)["ts"] >= cutoff
    )

def _count_purchases_in_window(user_id, now, window_seconds):
    events_key = f"events:{user_id}"
    all_events = r.lrange(events_key, 0, -1)
    cutoff = now - window_seconds
    return sum(
        1 for e in all_events
        if json.loads(e)["ts"] >= cutoff
        and json.loads(e)["type"] == "purchase"
    )

def _get_session_spend(user_id):
    events_key = f"events:{user_id}"
    all_events = r.lrange(events_key, 0, -1)
    return round(sum(
        json.loads(e)["price"]
        for e in all_events
        if json.loads(e)["type"] == "purchase"
    ), 2)