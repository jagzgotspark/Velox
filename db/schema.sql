CREATE TABLE IF NOT EXISTS feature_snapshots (
    id SERIAL PRIMARY KEY,
    user_id VARCHAR(50) NOT NULL,
    clicks_5min INTEGER NOT NULL,
    purchase_count_1hr INTEGER NOT NULL,
    session_total_spend NUMERIC(10, 2) NOT NULL,
    label INTEGER NOT NULL,
    snapshot_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_snapshot_user ON feature_snapshots(user_id);
CREATE INDEX IF NOT EXISTS idx_snapshot_time ON feature_snapshots(snapshot_at);