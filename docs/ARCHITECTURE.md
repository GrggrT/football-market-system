
# Architecture Overview

- **Adapters**: External data connectivity with cache-first HTTP and budget enforcement.
- **Features**: Rolling team/match features including rest, congestion, and xG proxies.
- **Model**: Dixon-Coles scoring, market pricing, and calibration utilities.
- **Market & Value**: No-vig adjustment, value selection, and staking services.
- **Services**: CLV tracking, reporting, orchestration for overnight/T-75/nightly workflows.
- **Interfaces**: Typer CLI and FastAPI web service.

Shared persistence uses SQLite (`./models.db`), alongside `./cache`, `./logs`, and `./reports` directories.
