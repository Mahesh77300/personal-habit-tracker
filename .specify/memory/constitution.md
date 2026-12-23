<!--
Sync Impact Report
- Version change: template (unversioned) → 1.0.0
- Rationale: Initial ratification of the 2027 Personal Habit Tracker constitution from user-provided governance principles.
- Modified principles:
  - [PRINCIPLE_1_NAME] → I. Core Stack & Language Standards
  - [PRINCIPLE_2_NAME] → II. Layered Architecture & Code Organization
  - [PRINCIPLE_3_NAME] → III. API Design & Data Integrity
  - [PRINCIPLE_4_NAME] → IV. Testing, Quality & CI Gate
  - [PRINCIPLE_5_NAME] → V. Dependencies & Scope Discipline
- Added sections:
  - Core Purpose
  - Technical & Architectural Constraints
  - Development Workflow & Quality Gates
  - Governance (populated amendment, versioning, and compliance rules)
- Removed sections: None
- Follow-up TODOs: None (all placeholders resolved; no deferred fields)
-->

# 2027 Personal Habit Tracker Constitution

**Status**: Active

## Core Purpose

Build a reliable, production-grade FastAPI backend (and lightweight UI) to track daily habits across five core pillars—**Sleep**, **Sunlight**, **Food/Hydration**, **Skin**, and **Movement**—while serving as a portfolio-quality reference implementation for modern FastAPI engineering.

## Core Principles

### I. Core Stack & Language Standards

- **Python Version**: Code MUST target Python 3.11+ with full static type hints across all functions, methods, parameters, and return types.
- **Framework & Validation**: The API MUST use FastAPI with strict **Pydantic v2** models (`ConfigDict(from_attributes=True)`) for every request body, query contract, and response payload.
- **Database & Migrations**: Persistence MUST use SQLAlchemy 2.0 ORM with **Alembic** for all schema changes. SQLite MUST be used locally via `DATABASE_URL`, and all SQL/column types MUST remain portable to PostgreSQL. Database schemas MUST NEVER be modified by dropping tables manually.
- **Configuration**: All environment-specific settings MUST be loaded via `pydantic-settings` (`BaseSettings`) from `.env`, accompanied by a committed `.env.example`. Secrets, credentials, and environment-specific paths MUST NEVER be hardcoded.

### II. Layered Architecture & Code Organization

Responsibilities MUST be cleanly separated so business logic is testable without HTTP overhead:

- `app/core/`: App configuration, logging setup, custom exceptions, and middleware.
- `app/db/`: Engine/session setup, base model declarations, and `get_db` dependency.
- `app/models/`: SQLAlchemy 2.0 ORM models only.
- `app/schemas/`: Pydantic v2 DTOs (Create, Update, Read, Dashboard/Analytics).
- `app/services/`: Business logic, idempotent upsert rules, streak/rolling 7-day calculations, and wake-time trends.
- `app/api/routes/`: Thin FastAPI route handlers. Handlers MUST validate input, delegate work to services, and return explicit response models with accurate HTTP status codes (`200`, `201`, `204`, `400`, `404`, `422`).
- `tests/`: Automated unit and integration tests mirroring the `app/` structure.

### III. API Design & Data Integrity

- **Idempotency**: Daily habit log endpoints MUST support idempotent upserts per `(habit_id, log_date)` so repeated check-ins update the existing entry rather than creating duplicates.
- **Error Handling**: Centralized exception handlers MUST map domain exceptions to consistent JSON error responses (`{"detail": "..."}`). Raw stack traces MUST NEVER be leaked to API clients.
- **Observability**: The application MUST include structured logging and a request-ID middleware header (`X-Request-ID`) for tracing requests.
- **OpenAPI Quality**: Every route MUST define a clear `summary`, `description`, `response_model`, and `tags` so `/docs` remains clean and self-documenting.

### IV. Testing, Quality & CI Gate

- **Required Tests**: Every new endpoint and service calculation MUST include `pytest` tests using an isolated test database and FastAPI's `TestClient` (or `httpx.AsyncClient`).
- **Coverage Expectations**: Tests MUST cover happy paths, idempotent updates, edge cases (e.g., missed days, boundary wake times), and error cases (`404`, `422`).
- **Code Quality**: Formatting and linting MUST be enforced with `ruff`, and static type checking MUST be enforced with `mypy`. A task or feature is NOT complete until tests, lint, and type checks all pass.

### V. Dependencies & Scope Discipline

- New third-party dependencies MUST NOT be added without explicit approval and justification.
- All code changes MUST remain strictly scoped to the approved specification and `tasks.md`; unrequested refactoring of unrelated modules MUST be avoided.
- Existing working routes, migrations, and tests MUST be preserved whenever adding new features.

## Technical & Architectural Constraints

- **Database Portability**: Local development defaults to SQLite via `DATABASE_URL` while production targets PostgreSQL (consistent with `README.md`). Avoid dialect-specific SQL, column types, or migration operations that break SQLite-to-PostgreSQL compatibility.
- **Layer Boundaries**: Route handlers in `app/api/routes/` MUST NOT contain business logic or direct ORM queries beyond delegating to `app/services/`. Models in `app/models/` MUST NOT depend on Pydantic schemas or FastAPI.
- **Core Domain Pillars**: All habit tracking schemas, services, and analytics MUST align with the five core pillars: Sleep, Sunlight, Food/Hydration, Skin, and Movement.

## Development Workflow & Quality Gates

Before any feature or task is marked complete, the following gates MUST pass:

1. **Migrations**: Schema changes are captured in versioned Alembic migrations with clean upgrade/downgrade paths.
2. **Tests**: `pytest` passes against an isolated test database covering happy paths, idempotency, edge cases, and error responses.
3. **Lint & Format**: `ruff` check/format passes without unaddressed issues.
4. **Type Checking**: `mypy` passes against typed application code.
5. **OpenAPI & Error Contract**: New/updated routes expose complete OpenAPI metadata and conform to the `{"detail": "..."}` error format with `X-Request-ID` tracing.

## Governance

- This constitution supersedes conflicting project practices and guides all specs, plans, tasks, and implementations.
- **Amendment Procedure**: Changes require a documented update to `.specify/memory/constitution.md`, an updated version and `Last Amended` date, explicit rationale in the Sync Impact Report (removed before committing), and review/approval before dependent work proceeds.
- **Versioning Policy**: Semantic versioning (`MAJOR.MINOR.PATCH`) applies to this constitution:
  - **MAJOR**: Backward-incompatible governance changes, principle removals, or redefinitions.
  - **MINOR**: New principles/sections added or materially expanded guidance.
  - **PATCH**: Clarifications, wording improvements, typo fixes, or non-semantic refinements.
- **Compliance Review**: Every specification plan (`/speckit-plan` Constitution Check), task list, and pull request MUST verify compliance with these principles. Any exception or complexity deviation MUST be explicitly justified and approved.

**Version**: 1.0.0 | **Ratified**: 2026-12-23 | **Last Amended**: 2026-12-23
