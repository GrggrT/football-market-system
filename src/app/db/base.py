
from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from ..settings import get_settings


class Base(DeclarativeBase):
    """Declarative base class for ORM models."""


def get_engine(database_url: str | None = None):
    settings = get_settings()
    url = database_url or settings.database_url
    Path(settings.sqlite_path).parent.mkdir(parents=True, exist_ok=True)
    return create_engine(url, echo=False, future=True)


SessionLocal = sessionmaker(bind=get_engine(), expire_on_commit=False, class_=Session)


@contextmanager
def session_scope() -> Iterator[Session]:
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
