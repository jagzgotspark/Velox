from sqlalchemy import create_engine, text
from datetime import datetime, timedelta, timezone

DATABASE_URL = "postgresql://velox:velox_dev@localhost:5434/velox"
engine = create_engine(DATABASE_URL)

LABEL_WINDOW_SECONDS = 30
 
def label_pending_snapshots():
    cutoff_time = datetime.now(timezone.utc) - timedelta(seconds=LABEL_WINDOW_SECONDS)

    with engine.connect() as conn:
        pending = conn.execute(text("""
            SELECT id, user_id, snapshot_at
            FROM feature_snapshots
            WHERE labeled = FALSE
            AND snapshot_at < :cutoff
        """), {"cutoff": cutoff_time}).fetchall()

        print(f"Found {len(pending)} snapshots ready to label")

        for row in pending:
            window_end = row.snapshot_at + timedelta(seconds=LABEL_WINDOW_SECONDS)

            purchase_check = conn.execute(text("""
                SELECT COUNT(*) FROM raw_events
                WHERE user_id = :user_id
                AND event_type = 'purchase'
                AND event_time > :start
                AND event_time <= :end
            """), {
                "user_id": row.user_id,
                "start": row.snapshot_at,
                "end": window_end
            }).scalar()

            label = 1 if purchase_check and purchase_check > 0 else 0

            conn.execute(text("""
                UPDATE feature_snapshots
                SET label = :label, labeled = TRUE
                WHERE id = :id
            """), {"label": label, "id": row.id})

        conn.commit()
        print(f"Labeled {len(pending)} snapshots")

if __name__ == "__main__":
    label_pending_snapshots()
