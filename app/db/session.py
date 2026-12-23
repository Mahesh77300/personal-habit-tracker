"""Database engine, sessionmaker factory, and FastAPI session dependency."""

from collections.abc import Generator

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


def _configure_sqlite_foreign_keys(engine: Engine) -> None:
    """Enable SQLite foreign-key enforcement per connection for Postgres parity."""

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection: object, _connection_record: object) -> None:
        cursor = dbapi_connection.cursor()  # type: ignore[attr-defined]
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


def build_engine_and_sessionmaker(
    database_url: str,
) -> tuple[Engine, sessionmaker[Session]]:
    """Build a portable SQLAlchemy 2.0 engine and session factory."""
    is_sqlite = database_url.startswith("sqlite")
    connect_args: dict[str, object] = {"check_same_thread": False} if is_sqlite else {}
    engine = create_engine(
        database_url,
        connect_args=connect_args,
        future=True,
        pool_pre_ping=True,
    )
    if is_sqlite:
        _configure_sqlite_foreign_keys(engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    return engine, factory


_engine, SessionLocal = build_engine_and_sessionmaker(get_settings().DATABASE_URL)


def get_engine() -> Engine:
    """Return the default application engine."""
    return _engine


def get_db() -> Generator[Session, None, None]:
    """Yield a database session per request and guarantee cleanup."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
