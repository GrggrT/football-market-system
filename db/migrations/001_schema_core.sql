
CREATE TABLE IF NOT EXISTS odds_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fixture_id INTEGER NOT NULL,
    book TEXT NOT NULL,
    market TEXT NOT NULL,
    selection TEXT NOT NULL,
    ts INTEGER NOT NULL,
    odds REAL NOT NULL,
    price_source TEXT NOT NULL,
    snapshot_type TEXT NOT NULL,
    UNIQUE(fixture_id, market, selection, ts, snapshot_type)
);

CREATE TABLE IF NOT EXISTS bets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fixture_id INTEGER NOT NULL,
    league TEXT NOT NULL,
    season TEXT NOT NULL,
    market TEXT NOT NULL,
    selection TEXT NOT NULL,
    placed_ts INTEGER NOT NULL,
    odds_placed REAL NOT NULL,
    prob_model REAL NOT NULL,
    stake REAL NOT NULL,
    kelly_frac REAL NOT NULL,
    exec_status TEXT NOT NULL,
    result TEXT,
    settled_ts INTEGER,
    odds_close REAL,
    clv_pct REAL,
    clv_prob_delta REAL,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS clv_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    bet_id INTEGER NOT NULL,
    ts INTEGER NOT NULL,
    odds_live REAL NOT NULL,
    FOREIGN KEY (bet_id) REFERENCES bets(id)
);

CREATE TABLE IF NOT EXISTS metrics_daily (
    d TEXT PRIMARY KEY,
    n_bets INTEGER NOT NULL,
    roi REAL NOT NULL,
    clv_mean REAL NOT NULL,
    clv_pos_share REAL NOT NULL,
    logloss REAL NOT NULL,
    brier REAL NOT NULL
);
