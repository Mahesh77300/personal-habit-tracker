# Feature Specification: 2027 Personal Habit Tracker API MVP

**Feature Branch**: `001-habit-tracker-api-mvp`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "Build the API-first MVP for the 2027 Personal Habit Tracker using FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, and pytest. Defer the Angular \"Today\" frontend UI to a subsequent milestone after the backend API and test suite are complete. Requirements: Automatically seed starter habits on first run across 5 pillars: sleep, sunlight, food, skin, and movement (supporting boolean, counter, and time tracking types), and ensure seeding is idempotent so re-running never duplicates habits. Use local calendar dates (YYYY-MM-DD) in the local time zone for habit logs, daily check-ins, streaks, rolling 7-day completion rates, and dashboard queries (defaulting to current local date when omitted). Support habit creation, listing (with optional pillar/active filters), and updates; idempotent habit log upserts keyed on (habit_id, log_date); and idempotent daily check-ins (wake_time, sleep_time, energy_score 1-5, skin_score 1-5, optional note) keyed on log_date. Provide a dashboard summary endpoint returning habits, log status, daily check-in, current streak, rolling 7-day completion percentage, and wake-time trend. Enforce strict Pydantic v2 validation, clean HTTP status codes (200, 201, 404, 422), centralized error responses, OpenAPI (/docs) metadata, and isolated pytest tests covering happy paths, idempotency, edge cases, and error cases."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Automatic Starter Habit Seeding & Catalog Management (Priority: P1)

As a personal habit tracker user starting for the first time, I want a curated set of starter habits across all five wellness pillars (**sleep**, **sunlight**, **food**, **skin**, and **movement**) ready immediately without manual setup, and I want to create, browse, filter, and update my habits as my routine evolves.

**Why this priority**: Without a populated, manageable habit catalog, no daily logging, check-ins, or progress tracking can happen. This is the core foundation and delivers immediate standalone value.

**Independent Test**: Can be fully tested by initializing the application on a fresh store, verifying starter habits exist across all five pillars and all three tracking types (`boolean`, `counter`, `time`), re-running initialization to confirm zero duplicates, then creating a custom habit, listing with `pillar` and `active` filters, and updating an existing habit's details or active status.

**Acceptance Scenarios**:

1. **Given** an empty data store on first startup, **When** initialization runs, **Then** starter habits are automatically created covering all five pillars (`sleep`, `sunlight`, `food`, `skin`, `movement`) and demonstrating all three tracking types (`boolean`, `counter`, `time`).
2. **Given** starter habits have already been seeded, **When** startup or seeding runs again (once or multiple times), **Then** the habit count and existing habit records remain unchanged with zero duplicates created.
3. **Given** a user submits a valid new habit with a name, pillar, tracking type, and optional target/unit/description, **When** the habit is created, **Then** it is persisted as active by default and returned with a unique identifier and creation confirmation.
4. **Given** a catalog containing active and inactive habits across multiple pillars, **When** a user lists habits with an optional `pillar` filter, an optional `active` filter, or both, **Then** only matching habits are returned.
5. **Given** an existing habit, **When** a user updates its name, description, target, unit, pillar, tracking type, or active status, **Then** the changes are persisted and returned; requesting an update for an unknown habit returns a clear not-found error.
6. **Given** a user submits a habit with an invalid pillar, invalid tracking type, missing required name, or invalid target value, **When** creation or update is attempted, **Then** the request is rejected with a clear validation error explaining what failed.

---

### User Story 2 - Idempotent Daily Habit Logging (Priority: P1)

As a user tracking my daily routine, I want to record and revise my completion for any habit on a specific local calendar date (`YYYY-MM-DD`, defaulting to today in my local time zone) without ever creating duplicate entries if I check in multiple times.

**Why this priority**: Daily logging is the primary interaction of a habit tracker; idempotent updates ensure reliable retries, edits, and corrections throughout the day.

**Independent Test**: Can be tested independently against seeded or newly created habits by logging a `boolean`, a `counter`, and a `time` habit for a given local date, repeating the submission with updated values to verify the same entry is updated rather than duplicated, and verifying invalid inputs and unknown habits return structured errors.

**Acceptance Scenarios**:

1. **Given** an active `boolean` habit and no existing log for a local date, **When** the user records completion for that date, **Then** a log entry is created keyed to `(habit_id, log_date)` with completion status recorded.
2. **Given** an existing log entry for `(habit_id, log_date)`, **When** the user logs the same habit again for the same date with a revised value or note (e.g., changing a counter from `3` to `6`, toggling completion, or updating a recorded time), **Then** the existing entry is updated in place and only one log exists for that `(habit_id, log_date)` pair.
3. **Given** a user omits `log_date` when submitting a habit log, **When** the request is processed, **Then** the current local calendar date (`YYYY-MM-DD`) in the configured local time zone is used.
4. **Given** a user submits a `counter` habit log with a negative count or a `time` habit log with a malformed time value, or supplies a `log_date` not in `YYYY-MM-DD` format, **When** the log is submitted, **Then** the system rejects the entry with a structured validation error.
5. **Given** a habit identifier that does not exist, **When** a user attempts to record a log for it, **Then** the system returns a clear not-found error.

---

### User Story 3 - Idempotent Daily Check-Ins (Priority: P2)

As a user monitoring how my habits affect how I feel, I want to record one daily check-in per local calendar date capturing my wake time, sleep time, energy score (1–5), skin score (1–5), and an optional reflection note, and update it freely during the day without creating duplicates.

**Why this priority**: Daily check-ins provide the subjective health outcomes (energy, skin, sleep/wake consistency) that connect directly to habit adherence and power wake-time trends.

**Independent Test**: Can be tested independently by recording a daily check-in for a local calendar date, verifying default date behavior when omitted, updating the same date's check-in to confirm idempotency, retrieving check-ins by date, and testing out-of-range scores (e.g., `0` or `6`) and malformed times.

**Acceptance Scenarios**:

1. **Given** no daily check-in exists for a local calendar date, **When** a user submits `wake_time`, `sleep_time`, `energy_score` (1–5), `skin_score` (1–5), and an optional `note`, **Then** the check-in is saved keyed to `log_date`.
2. **Given** a daily check-in already exists for `log_date`, **When** the user submits another check-in for the same `log_date`, **Then** the existing check-in is updated in place and no duplicate record is created.
3. **Given** a user omits `log_date`, **When** submitting or retrieving a daily check-in, **Then** the current local calendar date (`YYYY-MM-DD`) in the configured local time zone is used.
4. **Given** a user supplies `energy_score` or `skin_score` outside the inclusive range `1..5`, or provides an invalid `wake_time` / `sleep_time` format, **When** the check-in is submitted, **Then** the system rejects it with a clear validation error.
5. **Given** a user requests a daily check-in for a date where none has been recorded, **When** the lookup runs, **Then** the system returns a clear not-found response.

---

### User Story 4 - Daily Dashboard Summary, Streaks & Wake-Time Trend (Priority: P2)

As a user reviewing my daily progress, I want a single dashboard summary for a chosen local calendar date (defaulting to today) showing all active habits with their log status for that day, that day's check-in, my current streak, my rolling 7-day completion percentage, and my recent wake-time trend.

**Why this priority**: The dashboard turns raw daily logs and check-ins into actionable consistency feedback and prepares the exact summary contract needed by the future "Today" UI milestone.

**Independent Test**: Can be tested independently by seeding multi-day habit logs and check-ins (including consecutive days, missed days, partial completions, and boundary wake times near midnight), then querying the dashboard for specific dates and verifying streak lengths, rolling 7-day percentages, and wake-time trend entries.

**Acceptance Scenarios**:

1. **Given** active habits, logs, and a daily check-in exist for a local date, **When** the user requests the dashboard summary for that date, **Then** the response includes the target `date`, active habits paired with their log status for that date (unlogged habits clearly indicated), the daily check-in (or null when absent), the current streak, the rolling 7-day completion percentage, and the wake-time trend.
2. **Given** the user omits the `date` parameter when requesting the dashboard summary, **When** the request is processed, **Then** the current local calendar date (`YYYY-MM-DD`) in the configured local time zone is used.
3. **Given** a habit or overall schedule has consecutive completed days ending on the queried date (or ending the day prior when the queried date has not yet been completed), **When** the dashboard calculates the current streak, **Then** it reflects the exact count of consecutive completed local calendar days and resets to `0` when a full day is missed.
4. **Given** logs spanning a 7-day rolling window ending on the queried date (inclusive), **When** the rolling 7-day completion percentage is computed, **Then** it accurately represents completed habit-days divided by expected active habit-days expressed as a percentage rounded consistently (and returns `0.0` with no division error when there are no active habits).
5. **Given** daily check-ins with wake times across the trailing 7 local calendar days, **When** the wake-time trend is returned, **Then** entries are ordered chronologically by `log_date` with missing days omitted or explicitly represented without failing, and any summary average handles midnight-boundary wake times sensibly.

---

### User Story 5 - Self-Documenting Contract, Validation & Reliable Error Handling (Priority: P3)

As a developer or future frontend consumer integrating with the service, I want clear self-documenting interface metadata, predictable success/error response semantics, and trace identifiers on every request so I can discover, validate, and debug interactions cleanly.

**Why this priority**: Portfolio-grade reliability and clean contracts ensure the deferred Angular "Today" UI can integrate later without guesswork or fragile error parsing.

**Independent Test**: Can be tested independently by inspecting the generated contract documentation metadata, triggering validation errors and not-found errors, verifying every error returns a consistent message payload with no internal trace details, and confirming every response carries a request trace identifier.

**Acceptance Scenarios**:

1. **Given** a user triggers a validation error or requests a missing resource, **When** the error response is returned, **Then** it follows a single consistent structured message format with no raw stack trace or internal details exposed.
2. **Given** a consumer inspects the interactive documentation metadata, **When** viewing available operations, **Then** every operation includes a clear summary, description, category grouping tag, and explicit input/output schema definition.
3. **Given** any incoming request, **When** the response is returned (success or error), **Then** a unique request trace identifier is present on the response to correlate logs and client requests.

---

### Edge Cases

- **Re-running seeding on an already populated store**: Running startup/seeding repeatedly MUST leave existing habits (including user-modified or deactivated starter habits) intact with zero duplicates.
- **Midnight / timezone boundary**: Requests submitted late at night UTC when the configured local time zone is still on the previous calendar day (or early morning local time when UTC is still on the prior day) MUST resolve default dates using the configured local time zone, never UTC.
- **Streak when today is still in progress**: If a user completed a habit for the previous 3 days and has not yet logged today, their current streak reflects `3` rather than prematurely dropping to `0`; if they also missed yesterday, their current streak is `0`.
- **Leap years & month/year rollovers**: Rolling 7-day windows and streak calculations crossing month boundaries, year boundaries (e.g., `2026-12-28` to `2027-01-03`), or leap day (`2028-02-29`) MUST compute consecutive local calendar days accurately.
- **Zero active habits**: If all habits are deactivated, the dashboard MUST return an empty habits list, a current streak of `0`, and a rolling 7-day completion percentage of `0.0` without division-by-zero errors.
- **Inactive habits in logs & dashboard**: Deactivated habits are excluded from default active dashboard views (unless explicitly requested via filter on catalog listing), while historical logs remain preserved.
- **Boundary wake times & overnight sleep**: `wake_time` at `00:00`, `23:59`, or spanning late-night `sleep_time` (e.g., `23:45` sleep, `07:15` wake) MUST be accepted and trended accurately without failing numeric comparisons.
- **Counter and time type validation**: Negative counter values, non-numeric values for counter habits, malformed time strings (e.g., `25:00` or `7am`), or scores outside `1..5` MUST be rejected cleanly with actionable validation messages.
- **Empty optional fields**: Omitting `note`, `description`, `unit`, or `target_value` where optional MUST succeed cleanly; blank or whitespace-only habit names MUST be rejected.
- **Future dates / sparse check-ins**: Querying the dashboard for a date with no check-ins or zero wake-time entries MUST return gracefully with empty/null trend summary rather than failing.
- **No duplicate records under repeated submissions**: Submitting identical or updated `(habit_id, log_date)` habit logs or `log_date` check-ins multiple times MUST always leave exactly one stored record per key.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST automatically seed starter habits on first run covering all five core pillars: `sleep`, `sunlight`, `food`, `skin`, and `movement`.
- **FR-002**: Starter habits MUST collectively exercise all three supported tracking types: `boolean` (completed/not completed), `counter` (non-negative numeric count against an optional target/unit), and `time` (recorded clock time `HH:MM`).
- **FR-003**: Starter habit seeding MUST be idempotent: re-running seeding any number of times MUST NOT create duplicate habits or overwrite user edits/deactivations of existing starter habits.
- **FR-004**: System MUST represent and evaluate all daily dates as local calendar dates in `YYYY-MM-DD` format using the configured local time zone. Whenever `date` or `log_date` is omitted from a request or query, the system MUST default to the current local calendar date in that time zone.
- **FR-005**: System MUST allow users to create new habits specifying at minimum `name`, `pillar` (one of `sleep`, `sunlight`, `food`, `skin`, `movement`), and `tracking_type` (one of `boolean`, `counter`, `time`), plus optional `description`, `target_value`, `unit`, and `is_active` (defaulting to active).
- **FR-006**: System MUST allow users to list habits with optional filtering by `pillar` and `active` status (individually or combined), returning deterministic ordering.
- **FR-007**: System MUST allow users to update existing habit attributes (including `name`, `description`, `pillar`, `tracking_type`, `target_value`, `unit`, and `is_active` for archiving/reactivation), returning a clear not-found error if the habit does not exist.
- **FR-008**: System MUST enforce unique habit names within the same pillar (case-insensitive), rejecting conflicting creates or updates with a clear structured error, and starter habits MUST carry stable unique keys so seeding remains strictly idempotent.
- **FR-009**: System MUST allow users to record a daily habit log keyed uniquely by `(habit_id, log_date)` with values appropriate to the habit's tracking type (`boolean` completion flag, non-negative `counter` value, or valid `HH:MM` `time` value) plus optional `note`.
- **FR-010**: Habit logging MUST be idempotent (upsert semantics): submitting a log for an existing `(habit_id, log_date)` pair MUST update the existing entry rather than creating a duplicate, and MUST reject logs referencing a non-existent habit with a not-found error.
- **FR-011**: System MUST validate habit log payloads strictly against the habit's tracking type and value bounds (e.g., valid `YYYY-MM-DD` date, non-negative counter, valid `HH:MM` 24-hour time) and return structured validation errors on invalid inputs.
- **FR-012**: System MUST support creating, updating, and retrieving daily check-ins keyed uniquely by `log_date`, capturing `wake_time` (`HH:MM`), `sleep_time` (`HH:MM`), `energy_score` (integer `1` through `5` inclusive), `skin_score` (integer `1` through `5` inclusive), and optional `note`.
- **FR-013**: Daily check-in submission MUST be idempotent (upsert semantics): submitting a check-in for an existing `log_date` MUST update the existing entry rather than creating a duplicate.
- **FR-014**: System MUST provide a dashboard summary view for a given local calendar `date` (defaulting to current local date) containing:
  - the resolved local `date`
  - active habits with each habit's log status/value for that date (clearly distinguishing completed, partial/logged, and unlogged)
  - the daily check-in for that date (or null if none exists)
  - per-habit and overall current streak (consecutive completed local calendar days)
  - per-habit and overall rolling 7-day completion percentage (inclusive window `[date - 6 days, date]`)
  - wake-time trend across the trailing 7 local calendar days ending on `date` (chronological points plus average wake time when data is present)
- **FR-015**: System MUST enforce strict input validation, distinct success semantics (distinguishing resource creation from retrieval/update), and clear not-found and validation error semantics (aligned with `200`, `201`, `404`, and `422` HTTP status codes for the backend interface).
- **FR-016**: System MUST return consistent centralized error responses (`{"detail": "..."}`) without exposing raw stack traces or internal exception internals to clients.
- **FR-017**: Every exposed operation MUST provide clear self-documenting metadata (summary, description, category tag, and explicit request/response definitions) and every response MUST include a request trace identifier (`X-Request-ID`).
- **FR-018**: System MUST expose a lightweight health status operation confirming the service is reachable and responsive.
- **FR-019**: Automated verification MUST run in an isolated test environment covering happy paths, idempotent seeding/logging/check-ins, date/timezone/streak/wake-time edge cases, and error cases (`404`, `422`).
- **FR-020**: Scope boundary — the Angular "Today" frontend UI is explicitly **out of scope** for this feature and deferred to a subsequent milestone after the backend service and test suite are complete.

### Key Entities *(include if feature involves data)*

- **Habit**: Represents a tracked daily practice belonging to one of the five pillars (`sleep`, `sunlight`, `food`, `skin`, `movement`). Attributes: unique identifier, `slug`/key (for idempotent starter seeding), `name`, optional `description`, `pillar`, `tracking_type` (`boolean` | `counter` | `time`), optional `target_value` (numeric target for counter habits or target time reference), optional `unit` (e.g., `glasses`, `minutes`), `is_active` flag, `is_seeded` indicator, creation timestamp, last-updated timestamp.
- **HabitLog**: Represents one day's record for a specific habit, uniquely keyed by `(habit_id, log_date)`. Attributes: unique identifier, reference to `Habit`, `log_date` (`YYYY-MM-DD` local calendar date), `is_completed` boolean status, optional `value_numeric` (for `counter` habits), optional `value_time` (`HH:MM` for `time` habits), optional `note`, creation timestamp, last-updated timestamp.
- **DailyCheckIn**: Represents subjective wellness and sleep timing data for one local calendar day, uniquely keyed by `log_date`. Attributes: unique identifier, `log_date` (`YYYY-MM-DD` local calendar date), `wake_time` (`HH:MM`), `sleep_time` (`HH:MM`), `energy_score` (integer `1..5`), `skin_score` (integer `1..5`), optional `note`, creation timestamp, last-updated timestamp.
- **DashboardSummary** *(computed view, not stored)*: Aggregates for a requested local `date`: active habits with that day's `HabitLog` status, that day's `DailyCheckIn`, per-habit and overall current streaks, per-habit and overall rolling 7-day completion percentages, and the 7-day wake-time trend (ordered daily points and circular/linear summary average).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Starting from an empty store, 100% of the five core pillars (`sleep`, `sunlight`, `food`, `skin`, `movement`) and all three tracking types (`boolean`, `counter`, `time`) are represented immediately after first-run seeding, and re-running seeding 3+ times results in 0 duplicate habits.
- **SC-002**: Repeated submissions of a habit log for the same `(habit_id, log_date)` or a daily check-in for the same `log_date` leave exactly 1 stored record per key in 100% of cases while reflecting the most recent submitted values.
- **SC-003**: Across all date-defaulting operations (habit logs, daily check-ins, streaks, rolling 7-day completion percentages, and dashboard queries), 100% of dates resolve to the local calendar date (`YYYY-MM-DD`) in the configured local time zone, including across UTC midnight boundaries and year/leap-day rollovers.
- **SC-004**: Dashboard streak and rolling 7-day completion calculations match hand-verified expected values across 100% of tested scenarios (consecutive days, missed days, today-unlogged grace period, zero active habits, partial weeks, and boundary wake times).
- **SC-005**: 100% of invalid input cases (out-of-range scores, invalid pillars/tracking types, negative counters, malformed times/dates, missing required fields) and missing-resource requests return consistent, structured error messages with 0 leaked stack traces.
- **SC-006**: 100% of documented operations expose complete self-describing metadata (summary, description, category tag, input/output schemas) and return a request trace identifier on every response.
- **SC-007**: The full isolated automated test suite, linter, and static type checker pass with 0 failures and 0 errors, validating every requirement before handoff to the frontend UI milestone.

## Assumptions

- **Single-user personal scope**: Consistent with the project's purpose and the `(habit_id, log_date)` and `log_date` uniqueness keys, this MVP serves a single personal user without multi-tenant accounts or authentication. Multi-user auth is out of scope for this milestone.
- **Default starter habit catalog**: On first run, seeding populates a sensible default set covering every pillar and tracking type (exact names finalized during planning/implementation), for example:
  - `sleep`: Consistent bedtime (`time`), 7+ hours sleep (`boolean`)
  - `sunlight`: Morning outdoor sunlight (`counter`, target minutes)
  - `food`: Water intake (`counter`, target glasses), Whole-food balanced meals (`boolean`)
  - `skin`: Morning skincare routine (`boolean`), Evening skincare routine (`boolean`)
  - `movement`: Daily steps or active movement (`counter`, target minutes), Stretching/mobility (`boolean`)
  All seeded records use a stable internal key (`slug`) so re-seeding is strictly idempotent and never overwrites user modifications.
- **Completion semantics per tracking type**:
  - `boolean` habits are completed when `is_completed` is `true`.
  - `counter` habits are completed when `is_completed` is `true` OR (if `target_value` is set and `is_completed` is not explicitly set `false`) `value_numeric >= target_value`.
  - `time` habits are completed when `is_completed` is `true` OR a valid `value_time` is recorded (unless explicitly marked `false`).
- **Streak calculation rule**: A streak counts consecutive completed local calendar days ending on the queried `date` when completed on `date`, or ending on `date - 1 day` when `date` is not yet logged (grace period for the active day). An overall daily streak counts consecutive days on which all active habits for that day were completed (with `0` when there are no active habits).
- **Rolling 7-day window**: Covers the 7 inclusive local calendar days `[date - 6 days, date]`. Overall rolling completion percentage = `(total completed active habit-days in window) / (7 * active habit count) * 100`, rounded to 1 decimal place (returning `0.0` if active habit count is `0`).
- **Wake-time trend rule**: Covers the trailing 7 inclusive local calendar days `[date - 6 days, date]` in chronological order, reporting each recorded `log_date` and `wake_time` (plus `sleep_time` if helpful). The summary average wake time uses circular time-of-day averaging (or gracefully handles midnight-boundary values like `23:55` and `00:10`) when at least one check-in exists, and `null` otherwise.
- **Local time zone configuration**: The local time zone is configurable via environment setting (IANA time zone identifier, e.g., `America/New_York`) and defaults to the host system's local time zone when unspecified.
- **Technical governance**: Implementation architecture, stack (Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, SQLite locally portable to PostgreSQL, `pydantic-settings`, `pytest`, `ruff`, `mypy`), layered folder layout (`app/core/`, `app/db/`, `app/models/`, `app/schemas/`, `app/services/`, `app/api/routes/`, `tests/`), HTTP status codes (`200`, `201`, `204`, `400`, `404`, `422`), `{"detail": "..."}` error shape, and `X-Request-ID` tracing are governed by [constitution.md](../../.specify/memory/constitution.md) and will be detailed further during `/speckit-plan`.
- **Deferred milestone**: The Angular "Today" frontend UI will be specified and built in a subsequent feature milestone after this API MVP and its verification suite are complete.
