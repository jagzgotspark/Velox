import json
import time
import random
from datetime import datetime, timezone
from faker import Faker
from kafka import KafkaProducer

fake = Faker()

TOPIC = "user_events"

producer = KafkaProducer(
    bootstrap_servers="localhost:9092",
    value_serializer=lambda v: json.dumps(v).encode("utf-8")
)

EVENT_TYPES = ["page_view", "item_click", "add_to_cart", "purchase"]
EVENT_WEIGHTS = [0.55, 0.25, 0.15, 0.05]

def generate_event():
    return {
        "user_id": f"user_{random.randint(1, 50)}",
        "item_id": f"item_{random.randint(1, 200)}",
        "event_type": random.choices(EVENT_TYPES, weights=EVENT_WEIGHTS)[0],
        "price": round(random.uniform(50, 5000), 2),
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

print("Producer started. Sending events to Kafka...")

while True:
    event = generate_event()
    producer.send(TOPIC, value=event)
    print(f"Sent: {event}")
    time.sleep(0.1)