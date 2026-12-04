import os
from datetime import datetime, timezone
from functools import lru_cache
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

load_dotenv()
LOCAL = ZoneInfo("America/Fortaleza")


def now():
    return datetime.now(timezone.utc)


def database_url(value):
    # Provedores como a Render entregam "postgresql://" ou "postgres://"; o SQLAlchemy precisa do driver psycopg.
    for prefix in ("postgres://", "postgresql://"):
        if value.startswith(prefix):
            return "postgresql+psycopg://" + value[len(prefix):]
    return value


@lru_cache
def engine():
    url = database_url(os.environ.get("DATABASE_URL", ""))
    if not url.startswith("postgresql+psycopg://"):
        raise RuntimeError("Configure DATABASE_URL com postgresql+psycopg://")
    return create_engine(url, pool_pre_ping=True, isolation_level="READ COMMITTED")


def database():
    with Session(engine(), expire_on_commit=False) as session:
        with session.begin():
            yield session


def lock_agenda(db):
    db.execute(text("SELECT pg_advisory_xact_lock(70185421)"))
