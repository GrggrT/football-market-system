
from __future__ import annotations

from sqlalchemy import Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class OddsSnapshot(Base):
    __tablename__ = 'odds_snapshots'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    fixture_id: Mapped[int] = mapped_column(Integer, index=True)
    book: Mapped[str] = mapped_column(String(64))
    market: Mapped[str] = mapped_column(String(16))
    selection: Mapped[str] = mapped_column(String(32))
    ts: Mapped[int] = mapped_column(Integer)
    odds: Mapped[float] = mapped_column(Float)
    price_source: Mapped[str] = mapped_column(String(32))
    snapshot_type: Mapped[str] = mapped_column(String(16))


class Bet(Base):
    __tablename__ = 'bets'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    fixture_id: Mapped[int] = mapped_column(Integer, index=True)
    league: Mapped[str] = mapped_column(String(32))
    season: Mapped[str] = mapped_column(String(16))
    market: Mapped[str] = mapped_column(String(16))
    selection: Mapped[str] = mapped_column(String(32))
    placed_ts: Mapped[int] = mapped_column(Integer)
    odds_placed: Mapped[float] = mapped_column(Float)
    prob_model: Mapped[float] = mapped_column(Float)
    stake: Mapped[float] = mapped_column(Float)
    kelly_frac: Mapped[float] = mapped_column(Float)
    exec_status: Mapped[str] = mapped_column(String(16))
    result: Mapped[str | None] = mapped_column(String(16), nullable=True)
    settled_ts: Mapped[int | None] = mapped_column(Integer, nullable=True)
    odds_close: Mapped[float | None] = mapped_column(Float, nullable=True)
    clv_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    clv_prob_delta: Mapped[float | None] = mapped_column(Float, nullable=True)
    notes: Mapped[str | None] = mapped_column(String(255), nullable=True)


class CLVLog(Base):
    __tablename__ = 'clv_logs'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bet_id: Mapped[int] = mapped_column(Integer, ForeignKey('bets.id'))
    ts: Mapped[int] = mapped_column(Integer)
    odds_live: Mapped[float] = mapped_column(Float)


class DailyMetric(Base):
    __tablename__ = 'metrics_daily'

    d: Mapped[str] = mapped_column(String(10), primary_key=True)
    n_bets: Mapped[int] = mapped_column(Integer)
    roi: Mapped[float] = mapped_column(Float)
    clv_mean: Mapped[float] = mapped_column(Float)
    clv_pos_share: Mapped[float] = mapped_column(Float)
    logloss: Mapped[float] = mapped_column(Float)
    brier: Mapped[float] = mapped_column(Float)
