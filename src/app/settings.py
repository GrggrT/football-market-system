
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any, Dict

import tomllib
from pydantic import Field
from pydantic_settings import BaseSettings


class AppSettings(BaseSettings):
    """Application configuration merging environment and TOML settings."""

    database_url: str = Field(default="sqlite:///models.db", description="SQLAlchemy database URL")
    timezone: str = Field(default="UTC")
    default_risk_profile: str = Field(default="configs/risk_profiles/balanced.yml")
    allowed_leagues: list[str] = Field(default_factory=list)

    requests_per_min: int = Field(default=60)
    rate_limit_burst: int = Field(default=30)

    daily_api_limit: int = Field(default=100)
    hard_fail_on_exceed: bool = Field(default=True)

    cache_dir: str = Field(default="./cache")
    fixtures_ttl_sec: int = Field(default=43200)
    results_ttl_sec: int = Field(default=86400)
    odds_ttl_sec: int = Field(default=1800)
    lineups_ttl_sec: int = Field(default=3600)
    etag_enabled: bool = Field(default=True)

    schedule_overnight: str = Field(default="01:00")
    schedule_nightly_backtest: str = Field(default="02:00")

    retries_max_attempts: int = Field(default=5)
    retries_base_delay_sec: float = Field(default=0.5)

    api_timeout: int = Field(default=30)
    user_agent: str = Field(default="football-market-system/1.0")
    admin_token: str = Field(default="changeme")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"

    @property
    def sqlite_path(self) -> Path:
        """Return the SQLite file path for the configured database URL."""
        if self.database_url.startswith("sqlite:///"):
            return Path(self.database_url.replace("sqlite:///", "", 1))
        return Path("models.db")


def _load_toml_data(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("rb") as handle:
        raw = tomllib.load(handle)

    merged: Dict[str, Any] = {}
    general = raw.get("general", {})
    merged["timezone"] = general.get("timezone")
    merged["default_risk_profile"] = general.get("default_risk_profile")

    leagues = raw.get("leagues", {})
    merged["allowed_leagues"] = leagues.get("allow", [])

    rate_limits = raw.get("rate_limits", {})
    merged["requests_per_min"] = rate_limits.get("requests_per_min")
    merged["rate_limit_burst"] = rate_limits.get("burst")

    budget = raw.get("budget", {})
    merged["daily_api_limit"] = budget.get("daily_limit")
    merged["hard_fail_on_exceed"] = budget.get("hard_fail_on_exceed")

    cache = raw.get("cache", {})
    merged["cache_dir"] = cache.get("dir")
    merged["fixtures_ttl_sec"] = cache.get("fixtures_ttl_sec")
    merged["results_ttl_sec"] = cache.get("results_ttl_sec")
    merged["odds_ttl_sec"] = cache.get("odds_ttl_sec")
    merged["lineups_ttl_sec"] = cache.get("lineups_ttl_sec")
    merged["etag_enabled"] = cache.get("etag_enabled")

    schedule = raw.get("schedule", {})
    merged["schedule_overnight"] = schedule.get("overnight")
    merged["schedule_nightly_backtest"] = schedule.get("nightly_backtest")

    retries = raw.get("retries", {})
    merged["retries_max_attempts"] = retries.get("max_attempts")
    merged["retries_base_delay_sec"] = retries.get("base_delay_sec")

    return {k: v for k, v in merged.items() if v is not None}


def load_settings(config_path: Path | None = None) -> AppSettings:
    """Load settings from optional TOML files merged with environment variables."""

    candidates = []
    if config_path is not None:
        candidates.append(config_path)
    candidates.append(Path("configs/settings.toml"))
    candidates.append(Path("configs/settings.example.toml"))

    merged: Dict[str, Any] = {}
    for candidate in candidates:
        merged.update(_load_toml_data(candidate))

    return AppSettings(**{k: v for k, v in merged.items() if v is not None})


@lru_cache(maxsize=1)
def get_settings() -> AppSettings:
    """Return a cached instance of :class:`AppSettings`."""

    return load_settings()
