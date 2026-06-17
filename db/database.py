from sqlalchemy import create_engine, text

DATABASE_URL = "postgresql://velox:velox_dev@localhost:5434/velox"

engine = create_engine(DATABASE_URL)

def init_schema():
    with open("db/schema.sql") as f:
        schema_sql = f.read()
    with engine.connect() as conn:
        conn.execute(text(schema_sql))
        conn.commit()

def insert_snapshot(user_id, clicks_5min, purchase_count_1hr, session_total_spend, label):
    query = text("""
        INSERT INTO feature_snapshots
        (user_id, clicks_5min, purchase_count_1hr, session_total_spend, label)
        VALUES (:user_id, :clicks_5min, :purchase_count_1hr, :session_total_spend, :label)
    """)
    with engine.connect() as conn:
        conn.execute(query, {
            "user_id": user_id,
            "clicks_5min": clicks_5min,
            "purchase_count_1hr": purchase_count_1hr,
            "session_total_spend": session_total_spend,
            "label": label
        })
        conn.commit()