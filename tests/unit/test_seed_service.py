"""Unit tests for idempotent slug-based starter habit seeding."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import HabitPillar, TrackingType
from app.models.habit import Habit
from app.services.seed_service import STARTER_HABITS, seed_starter_habits


def test_seed_creates_all_five_pillars_and_three_tracking_types(db_session: Session) -> None:
    inserted = seed_starter_habits(db_session)
    assert inserted == len(STARTER_HABITS) == 9

    habits = list(db_session.scalars(select(Habit)).all())
    assert len(habits) == 9
    assert {h.pillar for h in habits} == set(HabitPillar)
    assert {h.tracking_type for h in habits} == set(TrackingType)
    assert all(h.is_seeded for h in habits)
    assert all(h.is_active for h in habits)
    assert len({h.slug for h in habits}) == 9


def test_seed_is_strictly_idempotent_across_multiple_runs(db_session: Session) -> None:
    assert seed_starter_habits(db_session) == 9
    for _ in range(3):
        assert seed_starter_habits(db_session) == 0

    habits = list(db_session.scalars(select(Habit)).all())
    assert len(habits) == 9


def test_seed_preserves_user_edits_and_deactivations(db_session: Session) -> None:
    seed_starter_habits(db_session)
    target = db_session.scalar(select(Habit).where(Habit.slug == "food-water-intake"))
    assert target is not None
    target.name = "Daily Hydration Goal"
    target.target_value = 10.0
    target.is_active = False
    db_session.commit()

    # Re-seeding must not overwrite edits or reactivate or duplicate.
    assert seed_starter_habits(db_session) == 0
    refreshed = db_session.scalar(select(Habit).where(Habit.slug == "food-water-intake"))
    assert refreshed is not None
    assert refreshed.name == "Daily Hydration Goal"
    assert refreshed.target_value == 10.0
    assert refreshed.is_active is False
    assert len(list(db_session.scalars(select(Habit)).all())) == 9
