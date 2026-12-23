"""Business logic for Habit catalog CRUD and uniqueness checks."""

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, NotFoundError
from app.models.enums import HabitPillar
from app.models.habit import Habit
from app.schemas.habit import HabitCreate, HabitUpdate


def _ensure_unique_name_in_pillar(
    db: Session,
    *,
    pillar: HabitPillar,
    name: str,
    exclude_habit_id: int | None = None,
) -> None:
    stmt = select(Habit.id).where(
        Habit.pillar == pillar,
        func.lower(Habit.name) == name.lower(),
    )
    if exclude_habit_id is not None:
        stmt = stmt.where(Habit.id != exclude_habit_id)
    existing_id = db.scalar(stmt)
    if existing_id is not None:
        raise BadRequestError(f"A habit named '{name}' already exists in pillar '{pillar.value}'.")


def list_habits(
    db: Session,
    *,
    pillar: HabitPillar | None = None,
    active: bool | None = None,
) -> list[Habit]:
    """List habits ordered deterministically by pillar ASC, id ASC."""
    stmt = select(Habit)
    if pillar is not None:
        stmt = stmt.where(Habit.pillar == pillar)
    if active is not None:
        stmt = stmt.where(Habit.is_active.is_(active))
    stmt = stmt.order_by(Habit.pillar.asc(), Habit.id.asc())
    return list(db.scalars(stmt).all())


def get_habit(db: Session, habit_id: int) -> Habit:
    """Fetch a single habit by ID or raise NotFoundError."""
    habit = db.get(Habit, habit_id)
    if habit is None:
        raise NotFoundError(f"Habit with id {habit_id} not found.")
    return habit


def create_habit(db: Session, payload: HabitCreate) -> Habit:
    """Create a new user habit while enforcing case-insensitive uniqueness per pillar."""
    _ensure_unique_name_in_pillar(db, pillar=payload.pillar, name=payload.name)

    habit = Habit(
        slug=None,
        name=payload.name,
        description=payload.description,
        pillar=payload.pillar,
        tracking_type=payload.tracking_type,
        target_value=payload.target_value,
        unit=payload.unit,
        is_active=payload.is_active,
        is_seeded=False,
    )
    db.add(habit)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise BadRequestError(
            f"A habit named '{payload.name}' already exists in pillar '{payload.pillar.value}'."
        ) from exc
    db.refresh(habit)
    return habit


def update_habit(db: Session, habit_id: int, payload: HabitUpdate) -> Habit:
    """Partially update an existing habit while preserving uniqueness per pillar."""
    habit = get_habit(db, habit_id)
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        return habit

    if "name" in updates and updates["name"] is None:
        raise BadRequestError("Habit name cannot be null.")
    if "pillar" in updates and updates["pillar"] is None:
        raise BadRequestError("Habit pillar cannot be null.")
    if "tracking_type" in updates and updates["tracking_type"] is None:
        raise BadRequestError("Habit tracking_type cannot be null.")
    if "is_active" in updates and updates["is_active"] is None:
        raise BadRequestError("Habit is_active cannot be null.")

    target_pillar = updates.get("pillar", habit.pillar)
    target_name = updates.get("name", habit.name)
    if target_pillar != habit.pillar or target_name.lower() != habit.name.lower():
        _ensure_unique_name_in_pillar(
            db,
            pillar=target_pillar,
            name=target_name,
            exclude_habit_id=habit.id,
        )

    for field, value in updates.items():
        setattr(habit, field, value)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise BadRequestError(
            f"A habit named '{target_name}' already exists in pillar '{target_pillar.value}'."
        ) from exc
    db.refresh(habit)
    return habit
