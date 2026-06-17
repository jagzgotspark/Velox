from sqlalchemy import create_engine, text

DATABASE_URL = "postgresql://velox:velox_dev@localhost:5434/velox"

engine = create_engine(DATABASE_URL)

def init_schema():
    with open("db/schema.sql") as f:
        schema_sql = f.read()
    with engine.connect() as conn:
        conn.execute(text(schema_sql))
        conn.commit()

def insert_snapshot(user_id, clicks_5min, purchase_count_1hr, session_total_spend):
    query = text("""
        INSERT INTO feature_snapshots
        (user_id, clicks_5min, purchase_count_1hr, session_total_spend, label, labeled)
        VALUES (:user_id, :clicks_5min, :purchase_count_1hr, :session_total_spend, 0, FALSE)
    """)
    with engine.connect() as conn:
        conn.execute(query, {
            "user_id": user_id,
            "clicks_5min": clicks_5min,
            "purchase_count_1hr": purchase_count_1hr,
            "session_total_spend": session_total_spend
        })
        conn.commit()

def insert_raw_event(user_id, event_type, price, event_time):
    query = text("""
        INSERT INTO raw_events (user_id, event_type, price, event_time)
        VALUES (:user_id, :event_type, :price, :event_time)
    """)
    with engine.connect() as conn:
        conn.execute(query, {
            "user_id": user_id,
            "event_type": event_type,
            "price": price,
            "event_time": event_time
        })
        conn.commit()
    
