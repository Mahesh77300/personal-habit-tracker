# Quickstart & Validation Guide

**Feature**: `001-habit-tracker-api-mvp`
**Date**: 2026-12-23
**Related Docs**: [spec.md](./spec.md) | [plan.md](./plan.md) | [data-model.md](./data-model.md) | [api-contracts.md](./contracts/api-contracts.md)

## Prerequisites

- Python 3.11+ (verified environment: Python 3.13)
- Runtime packages installed: `fastapi`, `pydantic`, `pydantic-settings`, `SQLAlchemy`, `alembic`, `uvicorn`, `httpx`, `tzdata`
- Dev gate tools (for CI validation): `pytest`, `ruff`, `mypy`

## 1. Environment Setup

Copy `.env.example` to `.env` and adjust as needed (defaults run locally on SQLite):

```powershell
Copy-Item .env.example .env
```

Key environment variables:
- `DATABASE_URL=sqlite:///./habit_tracker.db` (portable to `postgresql+psycopg2://...`)
- `TIMEZONE=America/New_York` (optional; falls back to host system local timezone when unset)
- `SEED_ON_STARTUP=true`
- `LOG_LEVEL=INFO`

## 2. Database Migration

Apply versioned Alembic migrations to initialize the schema:

```powershell
alembic upgrade head
```

Expected outcome: Tables `habits`, `habit_logs`, and `daily_check_ins` are created with all unique and check constraints (see [data-model.md](./data-model.md)).

## 3. Start the API Server

```powershell
uvicorn app.main:app --reload
```

On first startup, the lifespan hook idempotently seeds starter habits across `sleep`, `sunlight`, `food`, `skin`, and `movement` covering `boolean`, `counter`, and `time` tracking types.

Interactive OpenAPI docs: `http://127.0.0.1:8000/docs`

## 4. End-to-End Validation Scenarios

Verify each scenario against the contracts in [api-contracts.md](./contracts/api-contracts.md):

1. **Health & Trace Header**:
   - Call `GET /health`. Expect `200 OK` with `status: "ok"`, resolved `timezone`, `today_local`, and an `X-Request-ID` response header.
2. **Idempotent Starter Seeding**:
   - Call `GET /api/v1/habits`. Expect 9 starter habits across all 5 pillars (`sleep`, `sunlight`, `food`, `skin`, `movement`) and all 3 tracking types (`boolean`, `counter`, `time`).
   - Run `python -m app.services.seed_service` (or restart server). Call `GET /api/v1/habits` again; expect identical count (9) with zero duplicates.
3. **Habit CRUD & Filtering**:
   - `GET /api/v1/habits?pillar=sleep&active=true` returns only active sleep habits.
   - `POST /api/v1/habits` creates a custom habit and returns `201 Created`.
   - `POST /api/v1/habits` with the same name & pillar (different case) returns `400` with `{"detail": "..."}`.
   - `PATCH /api/v1/habits/{id}` updates target or sets `is_active: false` (`200 OK`); unknown ID returns `404`.
4. **Idempotent Habit Logging**:
   - `PUT /api/v1/habits/{counter_habit_id}/logs` with `{"value_numeric": 5}` (omitting `log_date`) logs for today in local time (`is_completed: false` if target is 15).
   - Repeat with `{"value_numeric": 15}` → updates the same row in place (`is_completed: true`). `GET /api/v1/habits/{id}/logs` shows exactly **1** record for today.
   - Submitting a negative counter, wrong tracking-type field, or malformed time returns `422` with `{"detail": "..."}`.
5. **Idempotent Daily Check-Ins**:
   - `PUT /api/v1/check-ins` with valid `wake_time`, `sleep_time`, `energy_score` (1–5), `skin_score` (1–5) returns `200 OK`.
   - Repeat for the same date with an updated `note` → updates in place (1 record).
   - `energy_score: 6` or `wake_time: "25:00"` returns `422` with `{"detail": "..."}`.
   - `GET /api/v1/check-ins/1999-01-01` returns `404` with `{"detail": "..."}`.
6. **Dashboard Summary**:
   - `GET /api/v1/dashboard` (or `?date=YYYY-MM-DD`) returns `200 OK` with active habits + log status (`completed`/`partial`/`unlogged`), `daily_check_in`, `current_streak`, `rolling_7d_completion_pct`, and `wake_time_trend` (including `average_wake_time` and ordered `entries`).

## 5. Quality Gate Verification

Run the full CI gate before declaring implementation complete:

```powershell
pytest -v
ruff check app tests
ruff format --check app tests
mypy app tests
```

Expected outcome: All tests pass against an isolated temporary SQLite database (with Alembic `upgrade head`), zero lint/formatting errors, and zero static type errors.
