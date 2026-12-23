"""Shared pytest fixtures providing an isolated Alembic-migrated SQLite database."""

from collections.abc import Generator
from pathlib import Path

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from alembic import command
from app.core.config import Settings, get_settings
from app.db.session import build_engine_and_sessionmaker, get_db
from app.main import create_app
from app.services.seed_service import seed_starter_habits

REPO_ROOT = Path(__file__).resolve().parent.parent


def run_alembic_command(database_url: str, action: str, revision: str = "head") -> None:
    """Execute an Alembic upgrade or downgrade command against an explicit database URL."""
    cfg = Config(str(REPO_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(REPO_ROOT / "alembic"))
    cfg.set_main_option("sqlalchemy.url", database_url)
    cfg.attributes["skip_logging_config"] = True
    if action == "upgrade":
        command.upgrade(cfg, revision)
    elif action == "downgrade":
        command.downgrade(cfg, revision)
    else:
        raise ValueError(f"Unsupported Alembic action: {action}")


@pytest.fixture()
def temp_db_url(tmp_path: Path) -> str:
    """Return a unique temporary SQLite database URL for a single test."""
    db_path = tmp_path / "test_habit_tracker.db"
    return f"sqlite:///{db_path.as_posix()}"


@pytest.fixture()
def test_settings(temp_db_url: str) -> Settings:
    """Return deterministic test settings with an explicit IANA timezone."""
    return Settings(
        DATABASE_URL=temp_db_url,
        TIMEZONE="America/New_York",
        SEED_ON_STARTUP=False,
        LOG_LEVEL="WARNING",
    )


@pytest.fixture()
def db_engine_and_factory(
    temp_db_url: str,
) -> Generator[tuple[Engine, sessionmaker[Session]], None, None]:
    """Run Alembic upgrade head against a fresh SQLite DB and yield engine + sessionmaker."""
    run_alembic_command(temp_db_url, "upgrade", "head")
    engine, factory = build_engine_and_sessionmaker(temp_db_url)
    try:
        yield engine, factory
    finally:
        engine.dispose()


@pytest.fixture()
def db_session(
    db_engine_and_factory: tuple[Engine, sessionmaker[Session]],
) -> Generator[Session, None, None]:
    """Yield an isolated SQLAlchemy session backed by the migrated test database."""
    _, factory = db_engine_and_factory
    session = factory()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(
    db_engine_and_factory: tuple[Engine, sessionmaker[Session]],
    test_settings: Settings,
) -> Generator[TestClient, None, None]:
    """Yield a FastAPI TestClient wired to the isolated test DB and settings."""
    _, factory = db_engine_and_factory
    app = create_app()

    def _override_get_db() -> Generator[Session, None, None]:
        db = factory()
        try:
            yield db
        finally:
            db.close()

    def _override_get_settings() -> Settings:
        return test_settings

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_settings] = _override_get_settings
    # No lifespan context needed when SEED_ON_STARTUP is False; avoids touching default DB.
    yield TestClient(app, raise_server_exceptions=False)


@pytest.fixture()
def seeded_client(
    client: TestClient,
    db_session: Session,
) -> TestClient:
    """Yield a TestClient whose isolated database is pre-seeded with starter habits."""
    seed_starter_habits(db_session)
    return client
