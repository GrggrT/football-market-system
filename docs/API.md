
# API Reference

All endpoints return JSON. Administrative job endpoints require the `X-Admin-Token` header.

## GET /healthz
Returns `{ "status": "ok" }` when the service is healthy.

## GET /markets/{fixture_id}
Retrieve priced markets, including probabilities and fair odds, for the supplied fixture ID.

## GET /bets/daily?date=YYYY-MM-DD
List bets placed on the given UTC date.

## GET /metrics/daily?date=YYYY-MM-DD
Return daily KPIs (ROI, CLV, LogLoss, Brier) for the provided date.

## POST /jobs/{retrain|calibrate|backtest}
Trigger orchestrator jobs. Requires `X-Admin-Token` authentication.
