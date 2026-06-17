import json
from kafka import KafkaConsumer
from features.features import process_event
from db.database import insert_snapshot

consumer = KafkaConsumer(
    "user_events",
    bootstrap_servers="localhost:9092",
    auto_offset_reset="latest",
    group_id="velox-feature-consumer",
    value_deserializer=lambda v: json.loads(v.decode("utf-8"))
)

print("Feature consumer started...")

for message in consumer:
    event = message.value
    features = process_event(event)

    label = 1 if event["event_type"] == "purchase" else 0

    insert_snapshot(
        user_id=features["user_id"],
        clicks_5min=features["clicks_5min"],
        purchase_count_1hr=features["purchase_count_1hr"],
        session_total_spend=features["session_total_spend"],
        label=label
    )

    print(
        f"{features['user_id']} | "
        f"clicks_5min={features['clicks_5min']} | "
        f"purchases_1hr={features['purchase_count_1hr']} | "
        f"spend=₹{features['session_total_spend']} | "
        f"label={label}"
    )