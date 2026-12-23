"""Idempotent starter habit seeding across all five wellness pillars."""

import logging
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.enums import HabitPillar, TrackingType
from app.models.habit import Habit

logger = logging.getLogger("app.seed")


@dataclass(frozen=True)
class StarterHabitSpec:
    """Immutable specification for a starter habit seeded by stable slug."""

    slug: str
    name: str
    description: str
    pillar: HabitPillar
    tracking_type: TrackingType
    target_value: float | None = None
    unit: str | None = None


STARTER_HABITS: tuple[StarterHabitSpec, ...] = (
    StarterHabitSpec(
        slug="sleep-consistent-bedtime",
        name="Consistent Bedtime",
        description="Record the time you wind down and get into bed.",
        pillar=HabitPillar.SLEEP,
        tracking_type=TrackingType.TIME,
    ),
    StarterHabitSpec(
        slug="sleep-seven-plus-hours",
        name="7+ Hours of Sleep",
        description="Get at least seven hours of restorative sleep.",
        pillar=HabitPillar.SLEEP,
        tracking_type=TrackingType.BOOLEAN,
    ),
    StarterHabitSpec(
        slug="sunlight-morning-outdoor",
        name="Morning Outdoor Sunlight",
        description="Spend time outdoors in natural daylight shortly after waking.",
        pillar=HabitPillar.SUNLIGHT,
        tracking_type=TrackingType.COUNTER,
        target_value=15.0,
        unit="minutes",
    ),
    StarterHabitSpec(
        slug="food-water-intake",
        name="Water Intake",
        description="Stay hydrated throughout the day.",
        pillar=HabitPillar.FOOD,
        tracking_type=TrackingType.COUNTER,
        target_value=8.0,
        unit="glasses",
    ),
    StarterHabitSpec(
        slug="food-whole-food-meals",
        name="Whole-Food Balanced Meals",
        description="Prioritize minimally processed, nutrient-dense meals.",
        pillar=HabitPillar.FOOD,
        tracking_type=TrackingType.BOOLEAN,
    ),
    StarterHabitSpec(
        slug="skin-morning-routine",
        name="Morning Skincare Routine",
        description="Complete morning cleansing, hydration, and SPF protection.",
        pillar=HabitPillar.SKIN,
        tracking_type=TrackingType.BOOLEAN,
    ),
    StarterHabitSpec(
        slug="skin-evening-routine",
        name="Evening Skincare Routine",
        description="Complete evening cleansing and barrier repair routine.",
        pillar=HabitPillar.SKIN,
        tracking_type=TrackingType.BOOLEAN,
    ),
    StarterHabitSpec(
        slug="movement-active-minutes",
        name="Active Movement",
        description="Accumulate intentional walking, cardio, or strength training.",
        pillar=HabitPillar.MOVEMENT,
        tracking_type=TrackingType.COUNTER,
        target_value=30.0,
        unit="minutes",
    ),
    StarterHabitSpec(
        slug="movement-stretching-mobility",
        name="Stretching & Mobility",
        description="Perform daily joint mobility or stretching work.",
        pillar=HabitPillar.MOVEMENT,
        tracking_type=TrackingType.BOOLEAN,
    ),
)


def seed_starter_habits(db: Session) -> int:
    """Insert missing starter habits keyed by stable slug without altering existing rows.

    Returns:
        Number of newly inserted starter habits.
    """
    existing_slugs = set(db.scalars(select(Habit.slug).where(Habit.slug.is_not(None))).all())
    created = 0
    for spec in STARTER_HABITS:
        if spec.slug in existing_slugs:
            continue
        habit = Habit(
            slug=spec.slug,
            name=spec.name,
            description=spec.description,
            pillar=spec.pillar,
            tracking_type=spec.tracking_type,
            target_value=spec.target_value,
            unit=spec.unit,
            is_active=True,
            is_seeded=True,
        )
        try:
            with db.begin_nested():
                db.add(habit)
                db.flush()
            existing_slugs.add(spec.slug)
            created += 1
        except IntegrityError:
            # Concurrent worker inserted the same slug or user already created same pillar+name.
            logger.info("starter_habit_skipped_conflict", extra={"slug": spec.slug})
            continue

    if created > 0:
        db.commit()
    else:
        db.commit()
    logger.info("starter_habit_seed_complete", extra={"created_count": created})
    return created


def main() -> None:
    """CLI entry point for explicit idempotent starter habit seeding."""
    with SessionLocal() as db:
        inserted = seed_starter_habits(db)
        print(f"Seed complete. Inserted {inserted} starter habit(s).")


if __name__ == "__main__":
    main()
