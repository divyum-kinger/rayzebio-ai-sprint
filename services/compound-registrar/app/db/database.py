"""Engine, schema creation and immutability triggers."""

import sqlite3
from typing import Any

from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import IMMUTABLE_TABLES, Base, IdCounterRow

REGISTRATION_COUNTER = "registration"


def make_engine(database_url: str) -> Engine:
    engine = create_engine(database_url, connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _sqlite_pragmas(dbapi_connection: sqlite3.Connection, _record: Any) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")  # SQLite ignores foreign keys unless asked
        cursor.execute("PRAGMA busy_timeout = 5000")  # wait up to 5 s for another writer
        cursor.close()

    return engine


def init_database(engine: Engine) -> None:
    """Create tables, the append-only triggers and the ID counter. Safe to run on every start."""
    Base.metadata.create_all(engine)
    with engine.begin() as conn:
        for table in IMMUTABLE_TABLES:
            # A trigger runs inside the database itself, so the rule holds even for
            # code (or a person with a SQL tool) that bypasses this service.
            for operation in ("UPDATE", "DELETE"):
                conn.execute(
                    text(
                        f"CREATE TRIGGER IF NOT EXISTS {table}_no_{operation.lower()} "
                        f"BEFORE {operation} ON {table} "
                        f"BEGIN SELECT RAISE(ABORT, '{table} records are immutable'); END"
                    )
                )
        conn.execute(
            sqlite_insert(IdCounterRow)
            .values(name=REGISTRATION_COUNTER, last_value=0)
            .on_conflict_do_nothing(index_elements=["name"])
        )


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    # expire_on_commit=False: objects stay readable after the transaction commits.
    return sessionmaker(bind=engine, expire_on_commit=False)
