# Phase 0 Research & Technical Decisions

**Feature**: `001-habit-tracker-api-mvp`
**Date**: 2026-12-23
**Inputs**: [spec.md](./spec.md), [constitution.md](../../.specify/memory/constitution.md)

## Decisions

### 1. Synchronous SQLAlchemy 2.0 Session Architecture
- **Decision**: Use synchronous SQLAlchemy 2.0 (`create_engine`, `Session`, `sessionmaker`, `DeclarativeBase`, `Mapped[]`, `mapped_column()`) with FastAPI's standard threadpool-executed routes (`def`) and `get_db() -> Generator[Session, None, None]`.
- **Rationale**: Keeps database code simple, portable between SQLite and PostgreSQL (`psycopg2`), compatible with standard Alembic migrations without async runner glue, and easy to isolate in `pytest` using an in-memory or temporary SQLite database. The existing environment already includes `SQLAlchemy==2.0.44`, `alembic==1.17.2`, and `psycopg2==2.9.11`.
- **Alternatives considered**: Async SQLAlchemy (`aiosqlite` + `asyncpg`). Rejected for MVP because it adds event-loop/migration complexity without meaningful benefit for a single-user local habit tracker and requires installing an additional Postgres driver (`asyncpg`).

### 2. SQLite-to-PostgreSQL Portable Column Types
- **Decision**: Use strictly portable SQLAlchemy types:
  - Primary keys: `Integer` with autoincrement (portable integer PK) — no SQLite-only pragmas in model DDL.
  - Enums (`HabitPillar`, `TrackingType`): `Enum(..., native_enum=False, length=32, validate_strings=True)` so values are stored as constrained `VARCHAR` columns rather than Postgres-only `CREATE TYPE` enums (which complicate Alembic downgrades and migrations).
  - Dates: `Date` (stores `YYYY-MM-DD` local calendar dates cleanly in both SQLite and PostgreSQL).
  - Times: `Time` (stores clock times `HH:MM:SS` natively in SQLite and PostgreSQL; serialized strictly as `"HH:MM"` via Pydantic v2).
  - Timestamps: `DateTime(timezone=True)` storing UTC `datetime.now(timezone.utc)` for `created_at` / `updated_at` audit columns (distinct from local `log_date` calendar columns!).
  - Numeric counter values: `Float` or `Integer` — choose `Numeric(10, 2)`? No: `Float` is simplest, JSON-friendly, handles fractional counts if needed (e.g., `1.5` liters) while staying cleanly portable; store as `Float` with Pydantic validating finite, non-negative values (`>= 0`).
  - Unique constraints & check constraints explicitly named via SQLAlchemy `MetaData(naming_convention=...)` so Alembic generates deterministic constraint names across both SQLite and PostgreSQL.
- **Rationale**: Guarantees migrations created and tested locally on SQLite apply identically on PostgreSQL.
- **Alternatives considered**: Storing `log_date` or `wake_time` as raw `String`. Rejected because `Date`/`Time` provide proper range ordering, indexing, and native Postgres typing while SQLAlchemy handles SQLite serialization transparently.

### 3. Alembic Configuration & SQLite Batch Mode
- **Decision**: Configure Alembic under `alembic/` reading `DATABASE_URL` dynamically from `app.core.config.get_settings()` inside `alembic/env.py` (never hardcoded in `alembic.ini`). Enable `render_as_batch=True` when the dialect is `sqlite` so future `ALTER TABLE` migrations remain safe on SQLite without dropping tables manually.
- **Rationale**: Satisfies Constitution Principle I (no hardcoded env paths, Alembic for all schema changes, never drop tables manually, portable SQL).
- **Alternatives considered**: `Base.metadata.create_all()` on startup. Rejected for production/app startup because it violates the constitution's Alembic-only schema management rule. Note: In isolated `pytest` fixtures, tests MAY run Alembic `upgrade head` against a fresh temporary SQLite file (best for proving migrations work!) so migration drift is caught immediately.

### 4. Local Calendar Date & IANA Time Zone Resolution
- **Decision**: Add `TIMEZONE: str | None = None` to `Settings` (`app/core/config.py`). Implement `app/core/clock.py` with:
  - `resolve_timezone(tz_name: str | None) -> tzinfo`: If `tz_name` is set, validate and return `zoneinfo.ZoneInfo(tz_name)` (raising a clear configuration error on invalid IANA identifier). If unset/blank, fall back to the host system's local timezone via `datetime.now().astimezone().tzinfo` (or `tzlocal`? No extra runtime dep needed — Python stdlib `datetime.now().astimezone().tzinfo` works everywhere!).
  - `today_local(settings: Settings | None = None, now_utc: datetime | None = None) -> date`: Converts `now_utc` (defaulting to `datetime.now(timezone.utc)`) into the resolved local timezone and returns `.date()`.
  - `tzdata==2025.2` is already installed in this Windows Python 3.13 environment so `ZoneInfo("America/New_York")` works out of the box.
- **Rationale**: Injectable `now_utc` and `TIMEZONE` make timezone boundary tests (UTC midnight vs. local date, DST transitions, year/leap-day rollovers) 100% deterministic with zero monkeypatching hacks.
- **Alternatives considered**: Using `date.today()` directly in routes/services. Rejected because it ignores configurable `TIMEZONE` and cannot test UTC-vs-local midnight boundaries reliably.

### 5. Idempotent Starter Habit Seeding Strategy
- **Decision**: Put the starter habit definitions in `app/services/seed_service.py` as a typed immutable sequence of `StarterHabitSpec` dataclasses across all 5 pillars (`sleep`, `sunlight`, `food`, `skin`, `movement`), each with a unique, stable `slug` (e.g., `sleep-consistent-bedtime`). On app startup (inside FastAPI `lifespan` handler, gated by `SEED_ON_STARTUP: bool = True` in `Settings` so tests can control it explicitly), execute `seed_starter_habits(db)`:
  - Query existing `Habit.slug` values in a single `SELECT slug FROM habits WHERE slug IS NOT NULL`.
  - Insert only starter habits whose `slug` is not already present; never overwrite or reactivate an existing starter habit (preserving user edits/deactivations per FR-003).
  - Flush/commit inside a transaction, catching `IntegrityError` if two workers race at startup (rollback and re-verify).
  - Also provide a small CLI entry point (`python -m app.services.seed_service`) for explicit idempotent re-seeding without restarting the server.
- **Rationale**: Stable `slug` uniqueness guarantees idempotency across restarts, edits, renames, and deactivations.
- **Alternatives considered**: Checking by `(pillar, name)`. Rejected because if a user renames a starter habit, re-seeding by name would re-create a duplicate!

### 6. Idempotent Upsert Semantics for Logs & Check-Ins
- **Decision**: Use `PUT` for both habit logs and daily check-ins, returning `200 OK` on both insert and update (consistent idempotent upsert contract). In the service layer (`app/services/log_service.py`, `app/services/checkin_service.py`):
  - Select existing row by unique key (`(habit_id, log_date)` or `log_date`).
  - If present, update submitted fields in place (`updated_at` auto-refreshes via UTC timestamp).
  - If absent, insert a new row and commit; on a concurrent `IntegrityError` for the unique constraint, rollback, re-fetch the winning row, and apply the update once.
  - Database-level `UniqueConstraint` enforces integrity even under concurrent requests, while keeping the code 100% dialect-portable (no SQLite-only `INSERT OR REPLACE` or Postgres-only `ON CONFLICT` differences in SQL strings).
- **Rationale**: Dialect-portable, race-safe, cleanly testable with SQLAlchemy 2.0 on both SQLite and PostgreSQL.
- **Alternatives considered**: `postgresql.insert().on_conflict_do_update()` / `sqlite.insert().on_conflict_do_update()`. Rejected because it branches dialect-specific code unnecessarily for single-row personal-app writes.

### 7. Duplicate Habit Name Enforcement
- **Decision**: Store `name_normalized`? Or enforce case-insensitive uniqueness on `(pillar, lower(name))` in the service layer AND add a functional unique index `Index("ix_habits_pillar_lower_name", "pillar", func.lower(name), unique=True)` — wait: check SQLite vs PostgreSQL Alembic portability for expression indexes. Both SQLite 3.9+ and PostgreSQL support unique expression indexes on `lower(name)`, AND we also check case-insensitively in `habit_service.py` to return a clean domain `ConflictError` mapped to HTTP **`400`** (keeping strictly within the constitution's/spec's listed status codes: `200`, `201`, `204`, `400`, `404`, `422`).
- **Rationale**: Guarantees case-insensitive uniqueness across both service calls and concurrent DB writes while emitting clean `{"detail": "..."}` error responses.
- **Alternatives considered**: HTTP `409 Conflict`. Wait: HTTP `409` is also idiomatic REST, though the constitution explicitly enumerates `200`, `201`, `204`, `400`, `404`, `422`. Using `400` adheres strictly to the constitution.

### 8. Completion Rules, Streaks & Rolling 7-Day Window
- **Decision**: Put all analytics logic in pure, DB-light helpers inside `app/services/dashboard_service.py`:
  - **Per-log completion evaluation**:
    - `boolean`: `is_completed` must be `True`.
    - `counter`: `is_completed` is `True` if explicitly set; when omitted on submit and `target_value` is set, auto-compute `is_completed = value_numeric >= target_value`; when omitted and `target_value` is `None`, auto-compute `is_completed = value_numeric > 0`.
    - `time`: `is_completed` is `True` if explicitly set; when omitted on submit, auto-compute `is_completed = value_time is not None`.
  - **Per-habit current streak** (as of target `date`):
    - If completed on `date`, start counting backward from `date`.
    - Else if completed on `date - 1 day` (today-unlogged grace period), start counting backward from `date - 1 day`.
    - Else streak is `0`.
    - Count consecutive local calendar days with `is_completed == True` (`timedelta(days=1)` handles month/year/leap-day boundaries natively).
  - **Overall current streak** (as of target `date`):
    - If there are `0` active habits, return `0`.
    - Define a day as "complete overall" when every currently active habit has a completed log for that local calendar date.
    - Apply the same grace period rule: start from `date` if all active habits are complete on `date`; else start from `date - 1 day` if all active habits are complete on `date - 1 day`; else `0`.
  - **Rolling 7-day completion percentage** (inclusive window `[date - 6 days, date]`):
    - Per-habit: `round((completed_days_in_window / 7) * 100, 1)`.
    - Overall: if `active_habit_count == 0`, return `0.0`; else `round((sum_completed_active_habit_days_in_window / (7 * active_habit_count)) * 100, 1)`.
- **Rationale**: Matches every requirement and assumption in `spec.md`, avoids division-by-zero, handles leap years/year rollovers natively via `datetime.date` arithmetic, and is trivial to unit test without HTTP overhead.
- **Alternatives considered**: Counting only active habits that existed on each historical day (`created_at <= day`). Rejected for MVP simplicity and determinism (and noted clearly in `data-model.md`); can be enhanced in a later milestone if desired.

### 9. Circular Time-of-Day Wake-Time Averaging
- **Decision**: Compute `average_wake_time` across recorded check-ins in `[date - 6 days, date]` using unit-circle vector averaging (stdlib `math`):
  - For each recorded `wake_time` (`HH:MM`), convert to seconds since midnight `s = h * 3600 + m * 60` and angle `θ = 2π * (s / 86400)`.
  - Compute `x = sum(cos(θ))`, `y = sum(sin(θ))`.
  - If vector length `hypot(x, y) < 1e-9` (exact opposite times canceling out, e.g. `00:00` and `12:00` only), return `None` to avoid a misleading arbitrary midpoint.
  - Otherwise `avg_θ = atan2(y, x) mod 2π`, convert back to rounded whole minutes modulo `1440`, and format as `"HH:MM"`.
- **Rationale**: Correctly averages midnight-boundary wake times (e.g., `23:55` and `00:05` → `00:00`, never `12:00`!), uses only Python stdlib `math`, and handles empty/sparse windows cleanly (`None`).
- **Alternatives considered**: Linear arithmetic mean of minutes since midnight. Rejected because it produces wildly wrong results (`12:00`) for wake times straddling midnight (`23:50`, `00:10`).

### 10. Centralized Error Handling, Structured Logging & `X-Request-ID`
- **Decision**:
  - Define domain exception hierarchy in `app/core/exceptions.py`: `AppError` (base with `status_code`, `detail`), `NotFoundError` (`404`), `BadRequestError` (`400`), `ValidationError` (`422`).
  - Register handlers in `app/core/exceptions.py` for:
    - `AppError` → `JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})`
    - `StarletteHTTPException` → normalize `detail` to string inside `{"detail": "..."}`
    - `RequestValidationError` → format Pydantic errors into concise, deterministic string inside `{"detail": "field: message; ..."}` with status `422`
    - `Exception` → log full exception internally with `request_id`, return generic `500` `{"detail": "An unexpected internal error occurred."}` with **zero** stack trace leakage.
  - `RequestIDMiddleware` in `app/core/middleware.py`: accept a validated inbound `X-Request-ID` header (alphanumeric/`-`/`_`, max 64 chars) or generate a UUID4 hex string, store it in a `contextvars.ContextVar`, attach it to every structured JSON log record, and emit `X-Request-ID` on every response (including errors).
  - Structured JSON logger in `app/core/logging.py` using Python stdlib `logging` + `json` formatter (zero extra logging dependency!).
- **Rationale**: Satisfies Constitution Principles III & V cleanly with zero unapproved dependencies.

### 11. Dependencies & Dev Tooling Check
- **Already installed in current Python 3.13 environment**: `fastapi==0.118.3`, `pydantic==2.12.3`, `pydantic-settings==2.12.0`, `SQLAlchemy==2.0.44`, `alembic==1.17.2`, `uvicorn==0.38.0`, `httpx==0.28.1`, `tzdata==2025.2`, `psycopg2==2.9.11`.
- **Required by Constitution Principle IV (not yet installed in global Python)**: `pytest`, `ruff`, `mypy`.
- **Decision**: Declare runtime deps and optional `[project.optional-dependencies] dev = ["pytest", "ruff", "mypy"]` in `pyproject.toml`. Do NOT introduce any unapproved third-party packages (e.g., no `structlog`, no `loguru`, no `pytest-asyncio`, no `factory-boy`, no `pendulum`). Before installing `pytest`, `ruff`, and `mypy` during implementation, confirm installation if needed or install into a project virtual environment as part of the constitution's approved CI gate.
