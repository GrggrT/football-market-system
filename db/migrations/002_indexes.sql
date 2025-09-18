
CREATE INDEX IF NOT EXISTS ix_odds_snapshots_fixture ON odds_snapshots (fixture_id, market, ts);
CREATE INDEX IF NOT EXISTS ix_bets_fixture ON bets (fixture_id);
CREATE INDEX IF NOT EXISTS ix_bets_league ON bets (league, season);
