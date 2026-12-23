"""Integration tests verifying Alembic migrations and DB-level constraints."""

from datetime import date, time

import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from app.db.session import build_engine_and_sessionmaker
from app.models.daily_check_in import DailyCheckIn
from app.models.enums import HabitPillar, TrackingType
from app.models.habit import Habit
from app.models.habit_log import HabitLog
from tests.conftest import run_alembic_command


def test_alembic_upgrade_downgrade_round_trip(temp_db_url: str) -> None:
    run_alembic_command(temp_db_url, "upgrade", "head")
    engine, _ = build_engine_and_sessionmaker(temp_db_url)
    try:
        tables = set(inspect(engine).get_table_names())
        assert {"habits", "habit_logs", "daily_check_ins"}.issubset(tables)
    finally:
        engine.dispose()

    run_alembic_command(temp_db_url, "downgrade", "base")
    engine, _ = build_engine_and_sessionmaker(temp_db_url)
    try:
        tables = set(inspect(engine).get_table_names())
        assert {"habits", "habit_logs", "daily_check_ins"}.isdisjoint(tables)
    finally:
        engine.dispose()

    run_alembic_command(temp_db_url, "upgrade", "head")
    engine, _ = build_engine_and_sessionmaker(temp_db_url)
    try:
        tables = set(inspect(engine).get_table_names())
        assert {"habits", "habit_logs", "daily_check_ins"}.issubset(tables)
    finally:
        engine.dispose()


def test_database_constraints_enforced(temp_db_url: str) -> None:
    run_alembic_command(temp_db_url, "upgrade", "head")
    engine, factory = build_engine_and_sessionmaker(temp_db_url)
    try:
        with factory() as db:
            h1 = Habit(
                slug="sleep-test-1",
                name="Test Sleep",
                pillar=HabitPillar.SLEEP,
                tracking_type=TrackingType.BOOLEAN,
            )
            db.add(h1)
            db.commit()
            db.refresh(h1)

            # Duplicate slug rejected.
            db.add(
                Habit(
                    slug="sleep-test-1",
                    name="Other Sleep",
                    pillar=HabitPillar.SLEEP,
                    tracking_type=TrackingType.BOOLEAN,
                )
            )
            with pytest.raises(IntegrityError):
                db.commit()
            db.rollback()

            # Duplicate case-insensitive (pillar, name) rejected.
            db.add(
                Habit(
                    slug=None,
                    name="test sleep",
                    pillar=HabitPillar.SLEEP,
                    tracking_type=TrackingType.BOOLEAN,
                )
            )
            with pytest.raises(IntegrityError):
                db.commit()
            db.rollback()

            # Duplicate (habit_id, log_date) rejected.
            db.add(HabitLog(habit_id=h1.id, log_date=date(2026, 12, 23), is_completed=True))
            db.commit()
            db.add(HabitLog(habit_id=h1.id, log_date=date(2026, 12, 23), is_completed=False))
            with pytest.raises(IntegrityError):
                db.commit()
            db.rollback()

            # Duplicate check-in log_date rejected.
            db.add(
                DailyCheckIn(
                    log_date=date(2026, 12, 23),
                    wake_time=time(7, 0),
                    sleep_time=time(23, 0),
                    energy_score=4,
                    skin_score=4,
                )
            )
            db.commit()
            db.add(
                DailyCheckIn(
                    log_date=date(2026, 12, 23),
                    wake_time=time(7, 30),
                    sleep_time=time(23, 30),
                    energy_score=3,
                    skin_score=3,
                )
            )
            with pytest.raises(IntegrityError):
                db.commit()
            db.rollback()

            # Out-of-range check-in score rejected by CHECK constraint.
            db.add(
                DailyCheckIn(
                    log_date=date(2026, 12, 24),
                    wake_time=time(7, 0),
                    sleep_time=time(23, 0),
                    energy_score=6,
                    skin_score=3,
                )
            )
            with pytest.raises(IntegrityError):
                db.commit()
            db.rollback()

            db.add(
                DailyCheckIn(
                    log_date=date(2026, 12, 25),
                    wake_time=time(7, 0),
                    sleep_time=time(23, 0),
                    energy_score=3,
                    skin_score=0,
                )
            )
            with pytest.raises(IntegrityError):
                db.commit()
            db.rollback()
    finally:
        engine.dispose()
