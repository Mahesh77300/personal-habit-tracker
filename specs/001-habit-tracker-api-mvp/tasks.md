---

description: "Actionable, dependency-ordered task list for 2027 Personal Habit Tracker API MVP"
---

# Tasks: 2027 Personal Habit Tracker API MVP

**Input**: Design documents from `specs/001-habit-tracker-api-mvp/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/api-contracts.md](./contracts/api-contracts.md), [quickstart.md](./quickstart.md)

**Tests**: Required by `spec.md` (`FR-019`) and [constitution.md](../../.specify/memory/constitution.md) Principle IV. All unit and integration tests run against an isolated temporary SQLite database upgraded via Alembic `upgrade head`.

**Organization**: Tasks are grouped by user story (`US1`â€“`US5`) in priority order so each slice can be built, tested, and verified independently. The Angular "Today" frontend UI is deferred out of scope.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story label (`[US1]`â€“`[US5]`) â€” omitted for Setup, Foundational, and Polish phases
- Every task includes exact repository-relative file path(s)

## Path Conventions

- Single-project layered layout per `plan.md` and `constitution.md`:
  - `app/core/`, `app/db/`, `app/models/`, `app/schemas/`, `app/services/`, `app/api/routes/`
  - `alembic/`, `tests/unit/`, `tests/integration/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project packaging, dev/test tool installation, environment template, and directory scaffolding

- [X] T001 Create package directory scaffolding (`__init__.py` files) for `app/`, `app/core/`, `app/db/`, `app/models/`, `app/schemas/`, `app/services/`, `app/api/`, `app/api/routes/`, `tests/`, `tests/unit/`, and `tests/integration/`
- [X] T002 Create `pyproject.toml` defining project metadata (Python `>=3.11`), runtime dependencies matching already-installed packages (`fastapi`, `pydantic`, `pydantic-settings`, `SQLAlchemy`, `alembic`, `uvicorn`, `httpx`, `tzdata`), optional `[project.optional-dependencies].dev` (`pytest`, `ruff`, `mypy`), and tool configs for `ruff` (line length `100`, target `py311`, rules `E,F,I,UP,B,SIM,RUF`), `mypy` (`python_version = "3.11"`, `strict = true`, `plugins = ["pydantic.mypy"]`), and `pytest` (`testpaths = ["tests"]`)
- [X] T003 [P] Create `.env.example` documenting `DATABASE_URL`, `TIMEZONE`, `SEED_ON_STARTUP`, and `LOG_LEVEL` with safe local SQLite defaults (never hardcoding credentials or user-specific paths)
- [X] T004 [P] Update `.gitignore` (preserving existing entries) to ignore `.env`, `*.db`, `__pycache__/`, `.pytest_cache/`, `.mypy_cache/`, and `.ruff_cache/`
- [X] T005 Install approved constitution-mandated dev/test tools (`pytest`, `ruff`, `mypy`) and confirm versions via `pytest --version`, `ruff --version`, and `mypy --version` (depends on T002)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core configuration, timezone clock, structured logging, `X-Request-ID` middleware, centralized error handling, database base/session, Alembic setup, and shared schemas/test fixture required before any user story

**âš ï¸ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 Implement `app/core/config.py` using `pydantic-settings` (`BaseSettings`, reading `.env`) exposing `DATABASE_URL`, `TIMEZONE` (optional IANA string), `SEED_ON_STARTUP` (default `True`), `LOG_LEVEL`, and cached `get_settings()` helper
- [X] T007 [P] Implement `app/core/clock.py` with `resolve_timezone(tz_name)` using stdlib `zoneinfo.ZoneInfo` and host system local timezone fallback (`datetime.now().astimezone().tzinfo`), raising a clear config error on invalid IANA identifier, plus `today_local(settings=None, now_utc=None) -> date` returning strict local calendar `YYYY-MM-DD` date
- [X] T008 [P] Implement `app/core/logging.py` with stdlib structured JSON log formatter injecting `request_id` from a `contextvars.ContextVar` and `configure_logging(level)`
- [X] T009 [P] Implement `app/core/middleware.py` with `RequestIDMiddleware` validating inbound `X-Request-ID` (ASCII alphanumeric/`-`/`_`, length 1â€“64) or generating a UUID4 hex string, storing it in the request `ContextVar`, logging request completion metadata, and echoing `X-Request-ID` on every response (including errors)
- [X] T010 [P] Implement `app/core/exceptions.py` defining `AppError`, `BadRequestError` (`400`), `NotFoundError` (`404`), and `DomainValidationError` (`422`), plus `register_exception_handlers(app)` normalizing `AppError`, `StarletteHTTPException`, `RequestValidationError` (flattened human-readable field errors), and catch-all `Exception` (`500` generic message logged internally with `request_id`, zero stack trace leakage) into `{"detail": "..."}` JSON responses
- [X] T011 [P] Implement `app/db/base.py` defining SQLAlchemy 2.0 `Base(DeclarativeBase)` with deterministic `NAMING_CONVENTION` from `data-model.md` and `TimestampMixin` (`created_at`, `updated_at` UTC `DateTime(timezone=True)`)
- [X] T012 Implement `app/db/session.py` creating the SQLAlchemy 2.0 engine (with SQLite `check_same_thread=False` only when dialect is `sqlite`), `SessionLocal` sessionmaker factory, `build_engine_and_sessionmaker(database_url)`, and `get_db()` FastAPI dependency (depends on T006, T011)
- [X] T013 [P] Create `app/models/enums.py` defining portable `str` enums `HabitPillar` (`sleep`, `sunlight`, `food`, `skin`, `movement`) and `TrackingType` (`boolean`, `counter`, `time`) matching `data-model.md`
- [X] T014 [P] Create `app/schemas/common.py` defining `TimeStr` (`HH:MM` 24-hour validator and serializer converting to/from `datetime.time`), `ErrorResponse` (`detail: str`), and `HealthResponse` (`status`, `timezone`, `today_local`) per `contracts/api-contracts.md`
- [X] T015 [P] Implement `app/models/habit.py` defining the `Habit` ORM model with portable types, relationships, and constraints citing `data-model.md`: `Habit.id`, `Habit.slug`, `Habit.name`, `Habit.description`, `Habit.pillar`, `Habit.tracking_type`, `Habit.target_value`, `Habit.unit`, `Habit.is_active`, `Habit.is_seeded`, `Habit.created_at`, `Habit.updated_at`, unique index `ix_habits_pillar_lower_name`, and composite index `ix_habits_pillar_is_active` (depends on T011, T013)
- [X] T016 [P] Implement `app/models/habit_log.py` defining the `HabitLog` ORM model with portable types and constraints citing `data-model.md`: `HabitLog.id`, `HabitLog.habit_id` (`ON DELETE CASCADE`), `HabitLog.log_date`, `HabitLog.is_completed`, `HabitLog.value_numeric`, `HabitLog.value_time`, `HabitLog.note`, `HabitLog.created_at`, `HabitLog.updated_at`, `uq_habit_logs_habit_id_log_date`, index `ix_habit_logs_log_date`, and `ck_habit_logs_value_numeric_non_negative` (depends on T011, T015)
- [X] T017 [P] Implement `app/models/daily_check_in.py` defining the `DailyCheckIn` ORM model with portable types and constraints citing `data-model.md`: `DailyCheckIn.id`, `DailyCheckIn.log_date`, `DailyCheckIn.wake_time`, `DailyCheckIn.sleep_time`, `DailyCheckIn.energy_score`, `DailyCheckIn.skin_score`, `DailyCheckIn.note`, `DailyCheckIn.created_at`, `DailyCheckIn.updated_at`, `uq_daily_check_ins_log_date`, `ck_daily_check_ins_energy_score_range`, and `ck_daily_check_ins_skin_score_range` (depends on T011)
- [X] T018 Export `Base`, `HabitPillar`, `TrackingType`, `Habit`, `HabitLog`, and `DailyCheckIn` from `app/models/__init__.py` for Alembic metadata discovery (depends on T013, T015, T016, T017)
- [X] T019 Configure `alembic.ini`, `alembic/script.py.mako`, and `alembic/env.py` reading `DATABASE_URL` dynamically from `app.core.config.get_settings()`, importing `app.models`, and enabling `render_as_batch=True` when running on SQLite (depends on T006, T018)
- [X] T020 Create initial Alembic migration `alembic/versions/0001_initial_schema.py` creating `habits`, `habit_logs`, and `daily_check_ins` with all named PK/FK/UQ/CHECK constraints and indexes from `data-model.md` (including `ix_habits_pillar_lower_name`) and a clean reverse-order `downgrade()` (depends on T019)
- [X] T021 [P] Create `app/api/routes/health.py` exposing `GET /health` returning `HealthResponse` (`status`, resolved `timezone`, `today_local`) with OpenAPI `summary`, `description`, `response_model`, and `tags=["Health"]` (depends on T007, T014)
- [X] T022 Create `app/api/router.py` mounting `/api/v1` sub-routers and create initial `app/main.py` FastAPI app factory wiring logging, `RequestIDMiddleware`, centralized exception handlers, `/health`, and `/api/v1` router (depends on T008, T009, T010, T021)
- [X] T023 [P] Create `tests/conftest.py` providing isolated temporary SQLite DB fixture upgraded via Alembic `upgrade head`, `db_session`, `test_settings` (fixed IANA `TIMEZONE` and `SEED_ON_STARTUP=False`), and FastAPI `TestClient` fixture overriding `get_db` and `get_settings` (depends on T005, T020, T022)
- [X] T024 [P] Create `tests/unit/test_clock.py` verifying explicit IANA timezone resolution, host system fallback when `TIMEZONE` is unset, invalid timezone error handling, and UTC-vs-local midnight boundary dates (depends on T007, T023)
- [X] T025 [P] Create `tests/integration/test_migrations.py` verifying Alembic `upgrade head â†’ downgrade base â†’ upgrade head` round-trip and verifying DB-level unique and CHECK constraints (`uq_habits_slug`, `uq_habit_logs_habit_id_log_date`, `uq_daily_check_ins_log_date`, `ck_daily_check_ins_energy_score_range`, `ck_daily_check_ins_skin_score_range`) (depends on T020, T023)

**Checkpoint**: Foundation ready â€” database schema, migrations, error envelope, request IDs, clock, and isolated test harness are verified before starting user stories.

---

## Phase 3: User Story 1 - Automatic Starter Habit Seeding & Catalog Management (Priority: P1) ðŸŽ¯ MVP

**Goal**: Idempotently seed 9 starter habits across all 5 pillars (`sleep`, `sunlight`, `food`, `skin`, `movement`) and all 3 tracking types (`boolean`, `counter`, `time`) on first run, and provide full habit catalog creation, listing (with `pillar`/`active` filters), single-item retrieval, and partial updates.

**Independent Test**: Run seeding on a fresh DB, confirm all 9 starter habits across 5 pillars and 3 types exist, re-run seeding after editing/deactivating a starter habit to confirm 0 duplicates and preserved user changes; create a custom habit (`201`), test duplicate same-pillar name (`400`), filter via `?pillar=` and `?active=`, update via `PATCH` (`200`), and verify missing ID returns `404` and invalid input returns `422`.

### Tests for User Story 1

- [X] T026 [P] [US1] Write unit tests in `tests/unit/test_seed_service.py` covering first-run seeding of all 9 starter habits across `sleep`, `sunlight`, `food`, `skin`, `movement` and `boolean`, `counter`, `time`, repeated idempotent re-seeding (3+ runs = 0 duplicates), and preservation of renamed/deactivated starter habits
- [X] T027 [P] [US1] Write integration tests in `tests/integration/test_habits_api.py` covering startup lifespan seeding (`SEED_ON_STARTUP=True`), `GET /api/v1/habits` (unfiltered, `?pillar=`, `?active=`, combined, deterministic ordering), `POST /api/v1/habits` (`201`, duplicate case-insensitive name in same pillar â†’ `400`, same name in different pillar allowed, invalid fields/extra keys â†’ `422`), `GET /api/v1/habits/{habit_id}` (`200`/`404`), and `PATCH /api/v1/habits/{habit_id}` (`200` partial update + soft deactivation, rename collision â†’ `400`, missing ID â†’ `404`, blank name/negative target â†’ `422`)

### Implementation for User Story 1

- [X] T028 [P] [US1] Implement Pydantic v2 schemas in `app/schemas/habit.py` (`HabitCreate`, `HabitUpdate`, `HabitRead`) with `extra="forbid"` on inputs and `from_attributes=True` on `HabitRead`, citing `data-model.md` for `Habit.slug`, `Habit.name` (trimmed non-empty), `Habit.description`, `Habit.pillar`, `Habit.tracking_type`, `Habit.target_value`, `Habit.unit`, `Habit.is_active`, `Habit.is_seeded`, `Habit.created_at`, and `Habit.updated_at`
- [X] T029 [P] [US1] Implement `app/services/seed_service.py` with the immutable 9-item `STARTER_HABITS` catalog from `data-model.md`, `seed_starter_habits(db)` (checking existing `Habit.slug`, race-safe `IntegrityError` handling, never overwriting user edits/deactivations), and `python -m app.services.seed_service` CLI entry point
- [X] T030 [US1] Implement `app/services/habit_service.py` (`list_habits` filtered by `pillar`/`active` ordered by `pillar ASC, id ASC`, `get_habit`, `create_habit`, `update_habit`) enforcing case-insensitive uniqueness on `(pillar, lower(name))` raising `BadRequestError` (`400`) on collisions and `NotFoundError` (`404`) on missing IDs (depends on T028)
- [X] T031 [US1] Implement `app/api/routes/habits.py` (`GET /api/v1/habits`, `POST /api/v1/habits` returning `201`, `GET /api/v1/habits/{habit_id}`, `PATCH /api/v1/habits/{habit_id}`) with complete OpenAPI `summary`, `description`, `response_model`, and `tags=["Habits"]`, and register it in `app/api/router.py` (depends on T028, T030)
- [X] T032 [US1] Wire FastAPI `lifespan` handler in `app/main.py` to execute `seed_starter_habits` on startup when `settings.SEED_ON_STARTUP` is `True` (depends on T029, T031)

**Checkpoint**: User Story 1 is fully functional and independently testable (MVP catalog + idempotent seeding).

---

## Phase 4: User Story 2 - Idempotent Daily Habit Logging (Priority: P1)

**Goal**: Record, update, and list daily habit logs keyed uniquely on `(habit_id, log_date)` with strict tracking-type validation (`boolean`, `counter`, `time`) and default local calendar date resolution.

**Independent Test**: Log `boolean`, `counter`, and `time` habits with omitted and explicit `log_date`, repeat submissions to confirm in-place updates leave exactly 1 row per `(habit_id, log_date)`, verify `counter` auto-completion against `target_value`, verify UTC-midnight local date defaulting, and verify `404` (unknown habit) and `422` (mismatched field types, negative counter, invalid `HH:MM`/`YYYY-MM-DD`, inverted date range).

### Tests for User Story 2

- [X] T033 [P] [US2] Write integration tests in `tests/integration/test_habit_logs_api.py` covering `PUT /api/v1/habits/{habit_id}/logs` (default local date + explicit `log_date`) and `PUT /api/v1/habits/{habit_id}/logs/{log_date}` for `boolean`, `counter` (including auto-completion below/at/above target), and `time` habits, idempotent upsert preserving single row & `created_at`, `GET /api/v1/habits/{habit_id}/logs` date range filtering & ordering, unknown habit `404`, and `422` cases (negative counter, wrong tracking-type fields, malformed time/date, extra fields, `start_date > end_date`)

### Implementation for User Story 2

- [X] T034 [P] [US2] Implement Pydantic v2 schemas in `app/schemas/habit_log.py` (`HabitLogUpsert`, `HabitLogDateUpsert`, `HabitLogRead`) with `extra="forbid"` on inputs, `from_attributes=True` on `HabitLogRead`, and `TimeStr` for `value_time`, citing `data-model.md` for `HabitLog.habit_id`, `HabitLog.log_date`, `HabitLog.is_completed`, `HabitLog.value_numeric`, `HabitLog.value_time`, and `HabitLog.note`
- [X] T035 [US2] Implement `app/services/log_service.py` with tracking-type validation (`boolean`/`counter`/`time` rules and auto-completion derivation from `data-model.md`), race-safe idempotent upsert keyed on `(habit_id, log_date)` defaulting `log_date` via `today_local()`, `IntegrityError` retry-on-conflict, and `list_habit_logs` rejecting `start_date > end_date` with `DomainValidationError` (`422`) and missing `habit_id` with `NotFoundError` (`404`) (depends on T030, T034)
- [X] T036 [US2] Implement `app/api/routes/habit_logs.py` (`PUT /api/v1/habits/{habit_id}/logs`, `PUT /api/v1/habits/{habit_id}/logs/{log_date}`, `GET /api/v1/habits/{habit_id}/logs`) with OpenAPI metadata and `tags=["Habit Logs"]`, and register it in `app/api/router.py` (depends on T034, T035)

**Checkpoint**: User Stories 1 and 2 work independently with full idempotent logging and strict type validation.

---

## Phase 5: User Story 3 - Idempotent Daily Check-Ins (Priority: P2)

**Goal**: Create, update, retrieve, and list subjective daily check-ins keyed uniquely on `log_date` with `wake_time`, `sleep_time`, `energy_score` (1â€“5), `skin_score` (1â€“5), and optional `note`.

**Independent Test**: Submit a check-in omitting `log_date` (resolves to local today), re-submit for the same date with updated scores/note to confirm 1 row updated in place, fetch via `/today`, `/{log_date}`, and range list, and confirm `404` when absent and `422` for out-of-range scores (`0`, `6`) or malformed times (`25:00`, `7am`).

### Tests for User Story 3

- [X] T037 [P] [US3] Write integration tests in `tests/integration/test_check_ins_api.py` covering `PUT /api/v1/check-ins` (default local date + explicit `log_date`), `PUT /api/v1/check-ins/{log_date}`, idempotent in-place update preserving 1 record, `GET /api/v1/check-ins/today` (`200`/`404`), `GET /api/v1/check-ins/{log_date}` (`200`/`404`/`422`), `GET /api/v1/check-ins` (`start_date`/`end_date` filtering, `log_date DESC`, inverted range `422`), and validation errors (`energy_score`/`skin_score` outside `1..5`, malformed `wake_time`/`sleep_time`, extra fields)

### Implementation for User Story 3

- [X] T038 [P] [US3] Implement Pydantic v2 schemas in `app/schemas/daily_check_in.py` (`DailyCheckInUpsert`, `DailyCheckInDateUpsert`, `DailyCheckInRead`) with `extra="forbid"` on inputs, `from_attributes=True` on `DailyCheckInRead`, and `TimeStr` for `wake_time`/`sleep_time`, citing `data-model.md` for `DailyCheckIn.log_date`, `DailyCheckIn.wake_time`, `DailyCheckIn.sleep_time`, `DailyCheckIn.energy_score`, `DailyCheckIn.skin_score`, and `DailyCheckIn.note`
- [X] T039 [US3] Implement `app/services/checkin_service.py` with race-safe idempotent upsert keyed on `log_date` (defaulting via `today_local()`), `get_check_in(db, log_date)` raising `NotFoundError` (`404`) when absent, and `list_check_ins(db, start_date, end_date)` rejecting `start_date > end_date` with `DomainValidationError` (`422`) (depends on T038)
- [X] T040 [US3] Implement `app/api/routes/check_ins.py` (`PUT /api/v1/check-ins`, `PUT /api/v1/check-ins/{log_date}`, `GET /api/v1/check-ins/today`, `GET /api/v1/check-ins/{log_date}`, `GET /api/v1/check-ins`) â€” defining `/today` before `/{log_date}` to avoid path-param collision â€” with OpenAPI metadata and `tags=["Check-Ins"]`, and register it in `app/api/router.py` (depends on T038, T039)

**Checkpoint**: User Stories 1, 2, and 3 are independently functional and tested.

---

## Phase 6: User Story 4 - Daily Dashboard Summary, Streaks & Wake-Time Trend (Priority: P2)

**Goal**: Provide a single `GET /api/v1/dashboard` endpoint returning active habits with log status (`completed`/`partial`/`unlogged`), daily check-in, per-habit and overall current streaks (with today-unlogged grace period), inclusive rolling 7-day completion percentages, and chronological 7-day wake-time trend with circular `atan2` averaging.

**Independent Test**: Unit-test streak, rolling 7-day percentage, and circular wake-time average helpers (including missed days, today-unlogged grace period, year/leap-day rollover, 0 active habits, midnight-boundary wake times `23:55`/`00:05`, and canceling opposites `00:00`/`12:00`); then verify `GET /api/v1/dashboard` end-to-end with multi-day data, sparse check-ins, and omitted vs. explicit `?date=`.

### Tests for User Story 4

- [X] T041 [P] [US4] Write unit tests in `tests/unit/test_dashboard_service.py` covering per-habit and overall streaks (consecutive days, today-unlogged grace period, missed yesterday resets to `0`, year rollover `2026-12-28`â€“`2027-01-03`, leap day `2028-02-29`), inclusive rolling 7-day `[date - 6 days, date]` completion % (rounding to 1 decimal, `0` active habits â†’ `0.0`), and circular `atan2` wake-time averaging (normal morning cluster, midnight boundary `23:55` + `00:05` â†’ `00:00`, empty entries â†’ `None`, exact opposite `00:00` + `12:00` â†’ `None`)
- [X] T042 [P] [US4] Write integration tests in `tests/integration/test_dashboard_api.py` covering `GET /api/v1/dashboard` (default local date + explicit `?date=`), habit status classification (`completed`, `partial`, `unlogged`), exclusion of deactivated habits, null check-in when absent, multi-day streak/7-day completion accuracy, sparse/empty wake-time trend, zero active habits scenario, and invalid date `422`

### Implementation for User Story 4

- [X] T043 [P] [US4] Implement Pydantic v2 schemas in `app/schemas/dashboard.py` (`HabitDashboardItem`, `WakeTimePoint`, `WakeTimeTrend`, `DashboardSummary`) matching `contracts/api-contracts.md` (`completed | partial | unlogged` status literal, `TimeStr` wake/sleep serialization, `average_wake_time` nullable)
- [X] T044 [US4] Implement `app/services/dashboard_service.py` with pure analytics helpers (`compute_habit_streak`, `compute_overall_streak`, `compute_rolling_7d_pct`, `compute_circular_average_wake_time` using stdlib `math.atan2`/`sin`/`cos`/`hypot`) and bounded batch-query `get_dashboard_summary(db, target_date)` (no N+1 queries; inclusive `[date - 6 days, date]` window; `0.0` and `0` when zero active habits) (depends on T043)
- [X] T045 [US4] Implement `app/api/routes/dashboard.py` exposing `GET /api/v1/dashboard` (optional `?date=YYYY-MM-DD`, defaulting via `today_local()`) with OpenAPI metadata and `tags=["Dashboard"]`, and register it in `app/api/router.py` (depends on T043, T044)

**Checkpoint**: User Stories 1â€“4 are complete, delivering the full API-first MVP backend surface.

---

## Phase 7: User Story 5 - Self-Documenting Contract, Validation & Reliable Error Handling (Priority: P3)

**Goal**: Verify every endpoint exposes complete OpenAPI metadata (`/openapi.json` and `/docs`), every response includes `X-Request-ID`, and every error (`400`, `404`, `422`, `500`) conforms to `{"detail": "..."}` with zero leaked stack traces.

**Independent Test**: Inspect `/openapi.json` programmatically to confirm every route has `summary`, `description`, `tags`, and explicit response schemas; verify `X-Request-ID` generation and echo on success and error responses; verify forced internal exception returns generic `500` `{"detail": "..."}` with no traceback text.

### Tests for User Story 5

- [X] T046 [P] [US5] Write integration tests in `tests/integration/test_health_and_errors.py` covering `GET /health`, `X-Request-ID` auto-generation + valid client echo + invalid inbound header replacement, `/openapi.json` completeness (every route defines `summary`, `description`, `tags`, and response schema), `GET /docs` availability (`200`), consistent `{"detail": "..."}` envelope on `400`/`404`/`422`, and unhandled exception `500` masking (no stack trace or internal message leakage)

---

## Phase 8: Polish & CI Gate Validation

**Purpose**: Final static checks, full isolated test run, and end-to-end quickstart verification before handing off to the Angular "Today" UI milestone

- [X] T047 Run full quality gate: `pytest -v`, `ruff check app tests`, `ruff format --check app tests`, and `mypy app tests`; resolve any failures in scope until all 4 pass with 0 errors (depends on T024â€“T046)
- [X] T048 Validate end-to-end workflow from `specs/001-habit-tracker-api-mvp/quickstart.md` (`.env.example` check, `alembic upgrade head`, idempotent `python -m app.services.seed_service` re-run, and smoke-check confirming zero leftover scratch DB files) and ensure repository `git status` contains only intended files (depends on T047)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies â€” starts immediately.
- **Foundational (Phase 2)**: Depends on Setup â€” **BLOCKS all user stories** (`US1`â€“`US5`).
- **User Story 1 (Phase 3, P1)**: Depends on Foundational. Delivers MVP catalog + idempotent seeding.
- **User Story 2 (Phase 4, P1)**: Depends on Foundational + `HabitService.get_habit` from US1 (T030).
- **User Story 3 (Phase 5, P2)**: Depends on Foundational only (can run in parallel with US1/US2 after Phase 2).
- **User Story 4 (Phase 6, P2)**: Depends on US1, US2, and US3 models/data (unit tests T041 + schema T043 can run in parallel once Phase 2 finishes).
- **User Story 5 (Phase 7, P3)**: Integration verification across all registered routes (best run after US1â€“US4 routes are mounted).
- **Polish & CI Gate (Phase 8)**: Depends on all desired user stories being complete.

### Within Each User Story

- Tests marked `[P]` can be authored in parallel before or alongside implementation, and MUST pass against the finished implementation.
- Schemas (`app/schemas/`) before services (`app/services/`).
- Services before routes (`app/api/routes/`).
- Routes registered in `app/api/router.py` before running integration tests.

### Parallel Opportunities

- **Phase 1**: `T003` (`.env.example`) and `T004` (`.gitignore`) run in parallel with `T002` (`pyproject.toml`).
- **Phase 2**: `T007` (`clock.py`), `T008` (`logging.py`), `T009` (`middleware.py`), `T010` (`exceptions.py`), `T011` (`base.py`), `T013` (`enums.py`), and `T014` (`common.py`) are completely independent files. Models `T016` and `T017` can run in parallel after `T015`/`T011`. Tests `T024` and `T025` run in parallel once `T023` is ready.
- **Phase 3 (US1)**: `T026`, `T027`, `T028`, and `T029` operate on distinct files and can be authored in parallel.
- **Phase 4 (US2)** & **Phase 5 (US3)**: After Phase 2 (and `T030` for US2), US3 (`T037`â€“`T040`) can execute fully in parallel with US2 (`T033`â€“`T036`).
- **Phase 6 (US4)**: `T041`, `T042`, and `T043` can be authored in parallel.

---

## Parallel Example: Foundational Core & User Story 1

```text
# Parallel Foundational batch (independent files):
T007: app/core/clock.py
T008: app/core/logging.py
T009: app/core/middleware.py
T010: app/core/exceptions.py
T011: app/db/base.py
T013: app/models/enums.py
T014: app/schemas/common.py

# Parallel User Story 1 batch:
T026: tests/unit/test_seed_service.py
T027: tests/integration/test_habits_api.py
T028: app/schemas/habit.py
T029: app/services/seed_service.py
```

---

## Implementation Strategy

### MVP First (User Story 1)
1. Complete Phase 1 (Setup) and Phase 2 (Foundational).
2. Complete Phase 3 (`US1` â€” Starter Seeding + Habits CRUD/Filter).
3. **Checkpoint**: Validate `alembic upgrade head`, idempotent seeding, and Habits API tests.

### Full API-First MVP Delivery
1. Complete Phase 4 (`US2` â€” Idempotent Habit Logs) and Phase 5 (`US3` â€” Idempotent Daily Check-Ins).
2. Complete Phase 6 (`US4` â€” Dashboard Summary, Streaks & Wake-Time Trend).
3. Complete Phase 7 (`US5` â€” OpenAPI, `X-Request-ID`, Error Masking tests).
4. Complete Phase 8 (Polish â€” `pytest`, `ruff check`, `ruff format --check`, `mypy`, `quickstart.md` validation).
5. Hand off completed, tested backend API to the subsequent Angular "Today" frontend UI milestone.

## Notes

- Zero unapproved third-party dependencies: only already-installed runtime packages, Python stdlib, and constitution-mandated `pytest`, `ruff`, and `mypy`.
- Preserve `README.md`, `.specify/`, and `.agents/` untouched.
- Commit cleanly after logical milestones once CI gates pass.
