
"""External data adapters (HTTP and file-based)."""

from .budget import BudgetManager
from .cache_store import FileCache, fetch_json
from .apifootball import ApiFootballClient
from .footballdata import FootballDataLoader

__all__ = [
    "BudgetManager",
    "FileCache",
    "fetch_json",
    "ApiFootballClient",
    "FootballDataLoader",
]
