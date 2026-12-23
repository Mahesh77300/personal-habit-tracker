# Data Model & Migration Plan

**Feature**: `001-habit-tracker-api-mvp`
**Date**: 2026-12-23
**Inputs**: [spec.md](./spec.md), [research.md](./research.md)

## Naming Convention & Base Model

All SQLAlchemy 2.0 models inherit from `app.db.base.Base(DeclarativeBase)` configured with deterministic constraint names:

```python
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}
```

Common timestamp mixin (`TimestampMixin`):
- `created_at`: `DateTime(timezone=True)`, `nullable=False`, UTC default (`datetime.now(timezone.utc)`)
- `updated_at`: `DateTime(timezone=True)`, `nullable=False`, UTC default and `onupdate`

All types are portable between SQLite (local default via `DATABASE_URL`) and PostgreSQL.

## Enums (`app/models/enums.py`)

Both enums inherit from `str, enum.Enum` and are stored via `Enum(..., native_enum=False, length=32, validate_strings=True)` for SQLite ↔ PostgreSQL portability:

- **`HabitPillar`**: `sleep`, `sunlight`, `food`, `skin`, `movement`
- **`TrackingType`**: `boolean`, `counter`, `time`

## Entity Relationship Diagram

```mermaid
erDiagram
    HABIT ||--o{ HABIT_LOG : "has daily logs"
    HABIT {
        int id PK
        varchar slug UK "nullable, unique for seeded habits"
        varchar name "not null"
        text description "nullable"
        varchar pillar "sleep|sunlight|food|skin|movement"
        varchar tracking_type "boolean|counter|time"
        float target_value "nullable, >= 0"
        varchar unit "nullable"
        bool is_active "not null, default true"
        bool is_seeded "not null, default false"
        datetime created_at "UTC"
        datetime updated_at "UTC"
    }
    HABIT_LOG {
        int id PK
        int habit_id FK "habits.id ON DELETE CASCADE"
        date log_date "YYYY-MM-DD local date"
        bool is_completed "not null, default false"
        float value_numeric "nullable, >= 0"
        time value_time "nullable, HH:MM"
        text note "nullable"
        datetime created_at "UTC"
        datetime updated_at "UTC"
    }
    DAILY_CHECK_IN {
        int id PK
        date log_date UK "YYYY-MM-DD local date"
        time wake_time "not null, HH:MM"
        time sleep_time "not null, HH:MM"
        int energy_score "not null, 1..5"
        int skin_score "not null, 1..5"
        text note "nullable"
        datetime created_at "UTC"
        datetime updated_at "UTC"
    }
```

## Table Specifications

### 1. `habits` (`app/models/habit.py`)

| Column | SQLAlchemy Type | Constraints | Notes |
|--------|----------------|-------------|-------|
| `id` | `Integer` | PK, autoincrement | Internal identifier |
| `slug` | `String(100)` | `nullable=True`, `unique=True` (`uq_habits_slug`) | Stable key for idempotent starter habit seeding |
| `name` | `String(120)` | `nullable=False` | Trimmed display name (1–120 chars) |
| `description` | `Text` | `nullable=True` | Optional guidance |
| `pillar` | `Enum(HabitPillar, native_enum=False, length=32)` | `nullable=False`, indexed | One of 5 pillars |
| `tracking_type` | `Enum(TrackingType, native_enum=False, length=32)` | `nullable=False` | `boolean`, `counter`, or `time` |
| `target_value` | `Float` | `nullable=True`, `CHECK (target_value IS NULL OR target_value >= 0)` | Optional numeric target (counter habits) |
| `unit` | `String(40)` | `nullable=True` | Optional label (e.g., `minutes`, `glasses`) |
| `is_active` | `Boolean` | `nullable=False`, default `True`, indexed | Soft-archive toggle |
| `is_seeded` | `Boolean` | `nullable=False`, default `False` | True for starter habits |
| `created_at` | `DateTime(timezone=True)` | `nullable=False` | UTC audit timestamp |
| `updated_at` | `DateTime(timezone=True)` | `nullable=False` | UTC audit timestamp |

**Indexes & Constraints**:
- `uq_habits_slug` — Unique constraint on `slug` (allows multiple `NULL` values in both SQLite and PostgreSQL for user-created habits).
- `ix_habits_pillar_lower_name` — Unique functional index on `(pillar, lower(name))` enforcing case-insensitive uniqueness per pillar (FR-008).
- `ix_habits_pillar_is_active` — Composite index supporting filtered catalog queries (`GET /api/v1/habits?pillar=...&active=...`).
- `ck_habits_target_value_non_negative` — `target_value IS NULL OR target_value >= 0`.

**Relationship**:
- `logs: Mapped[list["HabitLog"]] = relationship(back_populates="habit", cascade="all, delete-orphan")`

### 2. `habit_logs` (`app/models/habit_log.py`)

| Column | SQLAlchemy Type | Constraints | Notes |
|--------|----------------|-------------|-------|
| `id` | `Integer` | PK, autoincrement | Internal identifier |
| `habit_id` | `Integer` | FK → `habits.id` (`ON DELETE CASCADE`), `nullable=False`, indexed | Parent habit |
| `log_date` | `Date` | `nullable=False`, indexed | Local calendar date `YYYY-MM-DD` |
| `is_completed` | `Boolean` | `nullable=False`, default `False` | Resolved completion status |
| `value_numeric` | `Float` | `nullable=True`, `CHECK (value_numeric IS NULL OR value_numeric >= 0)` | Counter value (`counter` habits) |
| `value_time` | `Time` | `nullable=True` | Recorded clock time (`time` habits) |
| `note` | `Text` | `nullable=True` | Optional daily note |
| `created_at` | `DateTime(timezone=True)` | `nullable=False` | UTC audit timestamp |
| `updated_at` | `DateTime(timezone=True)` | `nullable=False` | UTC audit timestamp |

**Indexes & Constraints**:
- `uq_habit_logs_habit_id_log_date` — **UniqueConstraint** on `(habit_id, log_date)` (FR-009, FR-010).
- `ix_habit_logs_log_date` — Index supporting dashboard and rolling 7-day range queries.
- `ck_habit_logs_value_numeric_non_negative` — `value_numeric IS NULL OR value_numeric >= 0`.

**Validation Rules (Service + Schema)**:
- `boolean` habit: `value_numeric` and `value_time` MUST be `None`; `is_completed` MUST be provided (or defaults to `True` only? Better: require `is_completed` explicitly for `boolean` habits to prevent accidental logging!).
- `counter` habit: `value_numeric` MUST be provided and `>= 0` (finite); `value_time` MUST be `None`; if `is_completed` is omitted, auto-derive `value_numeric >= target_value` (when `target_value` is set) or `value_numeric > 0` (when `target_value` is `None`).
- `time` habit: `value_time` MUST be provided (valid 24-hour `HH:MM`) unless `is_completed` is explicitly `False`; `value_numeric` MUST be `None`; if `is_completed` is omitted, auto-derive `value_time is not None`.
- Reject logs referencing a non-existent `habit_id` with `404 NotFoundError`.

### 3. `daily_check_ins` (`app/models/daily_check_in.py`)

| Column | SQLAlchemy Type | Constraints | Notes |
|--------|----------------|-------------|-------|
| `id` | `Integer` | PK, autoincrement | Internal identifier |
| `log_date` | `Date` | `nullable=False`, `unique=True` (`uq_daily_check_ins_log_date`), indexed | Local calendar date `YYYY-MM-DD` |
| `wake_time` | `Time` | `nullable=False` | Local wake time (`HH:MM`) |
| `sleep_time` | `Time` | `nullable=False` | Local sleep/bedtime (`HH:MM`) |
| `energy_score` | `Integer` | `nullable=False`, `CHECK (energy_score BETWEEN 1 AND 5)` | Subjective energy 1–5 |
| `skin_score` | `Integer` | `nullable=False`, `CHECK (skin_score BETWEEN 1 AND 5)` | Subjective skin 1–5 |
| `note` | `Text` | `nullable=True` | Optional reflection note |
| `created_at` | `DateTime(timezone=True)` | `nullable=False` | UTC audit timestamp |
| `updated_at` | `DateTime(timezone=True)` | `nullable=False` | UTC audit timestamp |

**Indexes & Constraints**:
- `uq_daily_check_ins_log_date` — **UniqueConstraint** on `log_date` (FR-012, FR-013).
- `ck_daily_check_ins_energy_score_range` — `energy_score >= 1 AND energy_score <= 5`.
- `ck_daily_check_ins_skin_score_range` — `skin_score >= 1 AND skin_score <= 5`.

## Starter Habit Seed Catalog (`app/services/seed_service.py`)

Covers all **5 pillars** and all **3 tracking types** with stable `slug` keys (never modified or duplicated on re-seed):

| `slug` | `name` | `pillar` | `tracking_type` | `target_value` | `unit` |
|--------|--------|----------|-----------------|----------------|--------|
| `sleep-consistent-bedtime` | Consistent Bedtime | `sleep` | `time` | `null` | `null` |
| `sleep-seven-plus-hours` | 7+ Hours of Sleep | `sleep` | `boolean` | `null` | `null` |
| `sunlight-morning-outdoor` | Morning Outdoor Sunlight | `sunlight` | `counter` | `15` | `minutes` |
| `food-water-intake` | Water Intake | `food` | `counter` | `8` | `glasses` |
| `food-whole-food-meals` | Whole-Food Balanced Meals | `food` | `boolean` | `null` | `null` |
| `skin-morning-routine` | Morning Skincare Routine | `skin` | `boolean` | `null` | `null` |
| `skin-evening-routine` | Evening Skincare Routine | `skin` | `boolean` | `null` | `null` |
| `movement-active-minutes` | Active Movement | `movement` | `counter` | `30` | `minutes` |
| `movement-stretching-mobility` | Stretching & Mobility | `movement` | `boolean` | `null` | `null` |

*(Total: 9 starter habits — 5 pillars covered: `sleep` (2), `sunlight` (1), `food` (2), `skin` (2), `movement` (2); 3 tracking types covered: `boolean` (5), `counter` (3), `time` (1).)*

## State & Lifecycle Rules

- **Habit activation**: Created active (`is_active=True`). Can be deactivated (`is_active=False`) or reactivated (`is_active=True`) via `PATCH /api/v1/habits/{habit_id}`. Deactivation excludes the habit from default dashboard views without deleting historical `HabitLog` rows.
- **Changing `tracking_type`**: Permitted via `PATCH` when the habit is updated; existing historical logs remain untouched (new logs validate against the updated `tracking_type`).
- **HabitLog & DailyCheckIn idempotency**: Re-submitting the same `(habit_id, log_date)` or `log_date` updates the existing record in place (`updated_at` updated, `created_at` preserved).

## Alembic Migration Plan

- **Layout**:
  - `alembic.ini` (references `script_location = alembic`; `sqlalchemy.url` left empty/placeholder and overridden from `Settings.DATABASE_URL` in `alembic/env.py`)
  - `alembic/env.py` (imports `Base.metadata` and all models from `app.models`, reads `DATABASE_URL` from `app.core.config.get_settings()`, enables `render_as_batch=True` when URL dialect is SQLite)
  - `alembic/script.py.mako`
  - `alembic/versions/0001_initial_schema.py` — creates `habits`, `habit_logs`, and `daily_check_ins` with all named PK/FK/UQ/CHECK constraints and indexes, plus a clean `downgrade()` dropping tables in reverse dependency order (`daily_check_ins`, `habit_logs`, `habits`).
- **Migration policy**: Schema changes only via versioned Alembic revisions. Seeding runs in app lifespan (and optional CLI), **not** inside schema migrations, so migrations stay pure DDL and test suites can control seeding independently.
