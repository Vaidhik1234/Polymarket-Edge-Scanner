import os
from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.orm import Session


@lru_cache
def engine():
    # libpq reads PGHOST, PGDATABASE, PGUSER and PGPASSWORD when no URL is set.
    return create_engine(os.getenv("DATABASE_URL", "postgresql+psycopg://"), pool_pre_ping=True)


def get_session():
    with Session(engine()) as session:
        yield session
