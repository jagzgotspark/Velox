import json
import psycopg2
from kafka import KafkaConsumer

consumer = KafkaConsumer(
    "user_events",
    bootstrap_servers="localhost:9092",
    auto_offset_reset="earliest",
    group_id="velox-consumer-group",
    value_deserializer=lambda v: json.loads(v.decode("utf-8"))
)

print("Consumer started. Waiting for events...")

for message in consumer:
    event = message.value
    print(f"Received [{message.partition}:{message.offset}] → {event['user_id']} | {event['event_type']}")