"""FastAPI route handlers for the Habits catalog."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.enums import HabitPillar
from app.schemas.common import ErrorResponse
from app.schemas.habit import HabitCreate, HabitRead, HabitUpdate
from app.services import habit_service

router = APIRouter(prefix="/habits", tags=["Habits"])


@router.get(
    "",
    summary="List habits",
    description=(
        "List habits ordered by pillar and ID, optionally filtered by pillar and active status."
    ),
    response_model=list[HabitRead],
)
def list_habits(
    db: Annotated[Session, Depends(get_db)],
    pillar: Annotated[HabitPillar | None, Query(description="Filter by wellness pillar.")] = None,
    active: Annotated[bool | None, Query(description="Filter by active status.")] = None,
) -> list[HabitRead]:
    """Return habits matching optional pillar and active filters."""
    habits = habit_service.list_habits(db, pillar=pillar, active=active)
    return [HabitRead.model_validate(h) for h in habits]


@router.post(
    "",
    summary="Create a new habit",
    description=(
        "Create a habit under one of the five pillars. "
        "Duplicate names within the same pillar return 400."
    ),
    response_model=HabitRead,
    status_code=status.HTTP_201_CREATED,
    responses={
        400: {"model": ErrorResponse, "description": "Duplicate habit name in pillar."},
        422: {"model": ErrorResponse, "description": "Validation error."},
    },
)
def create_habit(
    payload: HabitCreate,
    db: Annotated[Session, Depends(get_db)],
) -> HabitRead:
    """Create and persist a new habit."""
    habit = habit_service.create_habit(db, payload)
    return HabitRead.model_validate(habit)


@router.get(
    "/{habit_id}",
    summary="Get habit by ID",
    description="Retrieve a single habit record by its unique identifier.",
    response_model=HabitRead,
    responses={
        404: {"model": ErrorResponse, "description": "Habit not found."},
    },
)
def get_habit(
    habit_id: Annotated[int, Path(ge=1, description="Unique habit identifier.")],
    db: Annotated[Session, Depends(get_db)],
) -> HabitRead:
    """Return a single habit or 404."""
    habit = habit_service.get_habit(db, habit_id)
    return HabitRead.model_validate(habit)


@router.patch(
    "/{habit_id}",
    summary="Update an existing habit",
    description=(
        "Partially update a habit's fields, including archiving or reactivating via is_active."
    ),
    response_model=HabitRead,
    responses={
        400: {"model": ErrorResponse, "description": "Conflicting name in pillar or invalid null."},
        404: {"model": ErrorResponse, "description": "Habit not found."},
        422: {"model": ErrorResponse, "description": "Validation error."},
    },
)
def update_habit(
    habit_id: Annotated[int, Path(ge=1, description="Unique habit identifier.")],
    payload: HabitUpdate,
    db: Annotated[Session, Depends(get_db)],
) -> HabitRead:
    """Update an existing habit partially."""
    habit = habit_service.update_habit(db, habit_id, payload)
    return HabitRead.model_validate(habit)
