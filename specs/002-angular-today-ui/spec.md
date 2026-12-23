# Feature Specification: Angular "Today" Screen Frontend (Milestone 2)

**Feature Branch**: `002-angular-today-ui`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "Build Milestone 2: the Angular \"Today\" Screen frontend for the 2027 Personal Habit Tracker, consuming our existing FastAPI API MVP (`GET /api/v1/dashboard`, habit log upsert, and daily check-in upsert endpoints). Requirements: Keep the UI focused on a single fast, mobile-friendly \"Today\" screen where daily logging takes under 10 seconds. Default to the current local calendar date (`YYYY-MM-DD`) and allow stepping backward/forward between dates to view or edit past days. Header summary displaying today's completion progress and the rolling 7-day average wake-up time trend. Habits grouped by the 5 pillars (`sleep`, `sunlight`, `food`, `skin`, `movement`), rendering type-appropriate controls: `boolean`: one-tap toggle checkbox; `counter`: `-` / `+1` buttons with current value readout; `time`: inline `HH:MM` time input. Display each habit's current streak and rolling 7-day completion percentage beside it. Daily check-in form for `wake_time`, `sleep_time`, `energy_score` (1–5 selector), `skin_score` (1–5 selector), and optional `note`, saving idempotently per `log_date`. Handle loading states, empty habit lists, and API error responses (`{\"detail\": \"...\"}`) cleanly without breaking the UI; avoid CORS issues in local dev (e.g., Angular dev proxy or explicit local CORS allowlist). Include automated component/service unit tests and keep backend contracts unchanged."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - View Daily Progress Header & Navigate Local Dates (Priority: P1)

As a habit tracker user opening the app on my phone or desktop, I want to land directly on a single "Today" screen defaulted to the current local calendar date (`YYYY-MM-DD`) showing my overall completion progress and rolling 7-day average wake-up time trend, and I want to step backward or forward across dates to inspect or edit past days.

**Why this priority**: Landing on today's summary with effortless date navigation is the entry point and anchor for every other interaction on the screen.

**Independent Test**: Can be tested independently by opening the screen with representative dashboard responses (including populated days, unlogged days, and days with zero wake-time records), verifying today's completion ratio/percentage and 7-day average wake-up time display correctly, stepping to the previous/next day, and jumping back to today.

**Acceptance Scenarios**:

1. **Given** the user opens the "Today" screen with no preselected date, **When** initial data finishes loading, **Then** the screen displays the current local calendar date (`YYYY-MM-DD`), overall completion progress (completed count out of total active habits and percentage), overall current streak, rolling 7-day completion rate, and the 7-day average wake-up time (or a friendly placeholder when no wake-up records exist).
2. **Given** the user is viewing any date, **When** they tap the previous-day control, **Then** the screen loads and displays habits, log statuses, check-in values, streaks, and wake-time trend for `date - 1 day` in local calendar format (`YYYY-MM-DD`).
3. **Given** the user is viewing a past date, **When** they tap the next-day control or the "Today" quick-return control, **Then** the screen advances by one day or jumps directly back to the current local calendar date.
4. **Given** the backend is queried across a month, year, or leap-day boundary, **When** stepping dates backward or forward, **Then** date arithmetic uses local calendar days (`YYYY-MM-DD`) with zero off-by-one UTC shift errors.

---

### User Story 2 - Fast Pillar-Grouped Habit Logging Under 10 Seconds (Priority: P1)

As a daily user checking off my routine, I want my active habits neatly grouped under the five wellness pillars (**sleep**, **sunlight**, **food**, **skin**, and **movement**) with instant, type-appropriate controls and my streak plus rolling 7-day completion percentage visible right beside each habit so I can complete my entire daily log in under 10 seconds.

**Why this priority**: Fast, frictionless daily logging is the core purpose of the "Today" screen.

**Independent Test**: Can be tested independently by rendering habits across all five pillars covering `boolean`, `counter`, and `time` tracking types, toggling a boolean checkbox, incrementing/decrementing a counter (verifying `-` clamps at `0`), entering/updating a valid `HH:MM` time, verifying each habit saves idempotently for the selected date and refreshes its streak/7-day completion percentage, and confirming invalid times show inline feedback without breaking the UI.

**Acceptance Scenarios**:

1. **Given** active habits exist across the five pillars, **When** the screen renders, **Then** habits are grouped under clear headings for `sleep`, `sunlight`, `food`, `skin`, and `movement` (omitting empty pillar groups when no active habits belong to them), and each habit row displays its name, tracking control, current streak, and rolling 7-day completion percentage.
2. **Given** a `boolean` habit row, **When** the user taps its checkbox once, **Then** the completion state is saved immediately for the selected `log_date` and the habit's status, header completion progress, streak, and rolling 7-day completion percentage update smoothly.
3. **Given** a `counter` habit row showing its current count (defaulting to `0` when unlogged) and optional target/unit, **When** the user taps `+1` or `-`, **Then** the updated non-negative value is saved immediately for the selected `log_date` (clamped at `0` so `-` is disabled or does not go below `0`), and completion status reflects the updated count automatically.
4. **Given** a `time` habit row, **When** the user enters or updates a valid 24-hour `HH:MM` time and commits it (on change/blur or explicit save action), **Then** the time is saved idempotently for the selected `log_date` and the row displays the recorded `HH:MM` value alongside updated metrics.
5. **Given** the user is viewing a past date (e.g., yesterday), **When** they toggle a boolean habit, tap `+1`/`-`, or update a time habit, **Then** the update applies strictly to that selected `log_date` (never silently overwriting today).

---

### User Story 3 - Idempotent Daily Check-In Form (Priority: P2)

As a user reflecting on my sleep and how I feel, I want a compact daily check-in form on the same "Today" screen to enter or edit my `wake_time`, `sleep_time`, `energy_score` (1–5), `skin_score` (1–5), and optional `note`, saving idempotently for the currently viewed `log_date`.

**Why this priority**: Daily check-ins capture subjective outcomes and feed the 7-day wake-up trend shown in the header.

**Independent Test**: Can be tested independently by loading a date with no check-in (blank/default form), filling valid `wake_time`, `sleep_time`, `energy_score` (1–5), `skin_score` (1–5), and optional `note`, submitting to verify creation and header wake-time trend update, modifying and re-saving the same date to verify idempotency and confirmation state, and testing missing/invalid inputs.

**Acceptance Scenarios**:

1. **Given** a check-in already exists for the selected `log_date`, **When** the date loads, **Then** the form is pre-populated with `wake_time`, `sleep_time`, `energy_score`, `skin_score`, and `note`.
2. **Given** no check-in exists for the selected `log_date`, **When** the date loads, **Then** the form renders cleanly with empty/unselected fields ready for input without displaying an error.
3. **Given** the user fills valid `wake_time` (`HH:MM`), `sleep_time` (`HH:MM`), `energy_score` (1–5 via one-tap selector), `skin_score` (1–5 via one-tap selector), and an optional `note`, **When** they save the check-in, **Then** it persists idempotently for the selected `log_date`, displays a clear saved confirmation, and updates the header's rolling 7-day average wake-up time trend.
4. **Given** the user attempts to save the check-in with a missing required field or invalid time format, **When** they submit, **Then** clear inline validation feedback explains what needs fixing and no broken request is sent.

---

### User Story 4 - Resilient Loading, Empty, Error & Local Dev Experience (Priority: P3)

As a user or developer running the frontend locally, I want clear loading feedback, helpful empty states, clean error messages derived from the backend's `{"detail": "..."}` responses, zero browser CORS errors during local development, and automated tests covering core component and service behaviors.

**Why this priority**: Graceful state handling and reliable local integration keep the UI trustworthy and maintainable as the project evolves.

**Independent Test**: Can be tested independently by simulating slow responses (loading indicator), zero active habits (friendly empty state while check-in form remains usable), failed save/fetch requests returning `{"detail": "..."}` (clean non-blocking error banner + retry action + reverted/preserved input state), and verifying local API requests work without CORS errors while backend contracts stay untouched.

**Acceptance Scenarios**:

1. **Given** a dashboard fetch is in progress, **When** the user opens the screen or switches dates, **Then** a clear loading state is shown and duplicate conflicting actions are guarded until the view stabilizes.
2. **Given** the backend returns zero active habits, **When** the dashboard finishes loading, **Then** a helpful empty state explains there are no active habits to log yet (without crashing or showing `NaN%` progress), while the header and daily check-in form remain functional.
3. **Given** a dashboard load or habit/check-in save fails with a structured error (`{"detail": "..."}`) or network failure, **When** the error is received, **Then** the UI displays the readable error message without breaking the layout, preserves user work or reverts optimistic toggle/counter changes, and allows retrying.
4. **Given** a developer runs the frontend and backend locally on their respective dev ports, **When** the browser performs dashboard, habit log, and check-in requests, **Then** requests succeed with zero CORS failures and existing backend API contracts remain unchanged.

---

### Edge Cases

- **Unlogged `counter` habit decremented at `0`**: The `-` button MUST be disabled or clamped at `0` so negative counter values are never submitted.
- **Rapid repeated taps on `+1` / checkbox**: Repeated rapid interactions on a habit row MUST stay consistent (avoiding lost updates or stale counts) and keep saving idempotently for `(habit_id, log_date)`.
- **Switching dates while a save or fetch is in flight**: Earlier in-flight dashboard responses MUST NOT overwrite data for a newly selected date (stale-response protection).
- **Zero active habits**: Completion progress displays `0 / 0 (0%)` with no `NaN` or division-by-zero error; the empty-state message guides the user clearly.
- **No check-ins in the trailing 7 days**: The header wake-up time trend displays a clear placeholder (e.g., `"No wake data yet"`) rather than `"null"` or an error.
- **Midnight-boundary wake-up trend**: Wake times returned as `"00:00"` or `"23:55"` MUST render verbatim as `"HH:MM"` without timezone reinterpretation by the browser.
- **Long habit names, descriptions, or notes on narrow mobile viewports (360px+)**: Layout MUST wrap gracefully with zero horizontal overflow and maintain comfortable tap targets (44px+ touch areas recommended).
- **Partial backend failure**: If a habit log or check-in save fails, previously loaded dashboard data remains visible on screen alongside the readable `{"detail": "..."}` message and a retry option.
- **Preserving untouched optional `note` on habit log updates**: When toggling a boolean, incrementing a counter, or editing a time, the UI MUST preserve any existing note on that day's log rather than silently wiping it out (or keep the existing note value in the upsert payload).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The application MUST present a single, mobile-friendly primary "Today" screen focused exclusively on daily habit tracking, progress summary, and daily check-ins (no extra navigation bloat or multi-page admin panels required for this milestone).
- **FR-002**: On load, the screen MUST default to the current local calendar date (`YYYY-MM-DD`) in the user's local/configured calendar context (consistent with the backend's local date resolution).
- **FR-003**: Users MUST be able to navigate backward (`date - 1 day`) and forward (`date + 1 day`) between local calendar dates, plus return directly to the current local date via a "Today" action when viewing another date.
- **FR-004**: The header summary MUST display the selected local date, today's completion progress (completed active habits vs. total active habits and percentage), overall current streak, rolling 7-day completion percentage, and the rolling 7-day average wake-up time trend (with a compact representation of recorded wake times or a clear empty placeholder when absent).
- **FR-005**: Active habits returned by the dashboard MUST be grouped visually by the five pillars in a consistent order: `sleep`, `sunlight`, `food`, `skin`, and `movement` (hiding empty pillar sections).
- **FR-006**: Each habit row MUST render a tracking control matching its `tracking_type`:
  - `boolean`: one-tap toggle checkbox
  - `counter`: `-` and `+1` buttons with the current numeric value readout (and target/unit when defined; clamped at `0`)
  - `time`: inline 24-hour `HH:MM` time input with clean validation
- **FR-007**: Each habit row MUST display its current streak (in days) and rolling 7-day completion percentage beside the habit name/control.
- **FR-008**: Every habit interaction (toggle, `-`/`+1`, time update) MUST save idempotently for `(habit_id, selected_log_date)` using the existing habit log upsert contract, preserving any existing log `note` when present.
- **FR-009**: The "Today" screen MUST include a daily check-in form capturing `wake_time` (`HH:MM`), `sleep_time` (`HH:MM`), `energy_score` (one-tap `1`–`5` selector), `skin_score` (one-tap `1`–`5` selector), and optional `note`.
- **FR-010**: The daily check-in form MUST pre-populate when a check-in exists for the selected date, clear cleanly when absent, validate required fields and `HH:MM` format client-side before submission, save idempotently for `selected_log_date` using the existing check-in upsert contract, and show clear save confirmation.
- **FR-011**: After any successful habit log or check-in save, the header summary, habit streak, rolling 7-day completion percentage, and wake-up time trend MUST reflect the updated backend values accurately.
- **FR-012**: The UI MUST handle loading states (initial load and date switches), empty active habit lists (no `NaN` or broken layout), network failures, and backend `{"detail": "..."}` error payloads cleanly without breaking the interface.
- **FR-013**: Local development MUST avoid browser CORS failures (preferring dev-server proxying of `/api` and `/health` so the backend requires zero contract changes).
- **FR-014**: Existing backend REST API contracts, database schema, and passing backend tests MUST remain completely unchanged.
- **FR-015**: Automated unit tests MUST cover the frontend API service, date navigation helpers, and core "Today" screen component interactions (loading, empty, pillar grouping, boolean/counter/time controls, check-in form, and `{"detail": "..."}` error handling).

### Key Entities *(UI View Concepts — reusing existing backend contracts)*

- **DashboardView**: Client representation of the existing `GET /api/v1/dashboard` response — `date`, `timezone`, list of active `HabitRow` items, optional `DailyCheckIn`, overall `current_streak`, overall `rolling_7d_completion_pct`, and `WakeTimeTrend` (`window_start`, `window_end`, `average_wake_time`, `entries`).
- **HabitRow**: Pairs a `Habit` (`id`, `name`, `pillar`, `tracking_type`, `target_value`, `unit`) with its current day `HabitLog` (or null), `status` (`completed` | `partial` | `unlogged`), `current_streak`, and `rolling_7d_completion_pct`.
- **DailyCheckInFormState**: Client form state for `wake_time`, `sleep_time`, `energy_score` (`1`–`5`), `skin_score` (`1`–`5`), and optional `note` bound to the currently selected `log_date`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can open the "Today" screen, log a `boolean` habit, increment a `counter` habit, and enter a `time` habit in under 10 seconds with 1–2 taps/inputs per habit on both mobile (360–430px wide) and desktop viewports.
- **SC-002**: Stepping backward or forward across dates (including month, year, and leap-day boundaries) updates all displayed habits, logs, check-ins, streaks, and wake-time trend to the exact local `YYYY-MM-DD` date 100% of the time with zero timezone shift errors.
- **SC-003**: 100% of active habits returned by the backend appear grouped under their matching wellness pillar with the exact type-appropriate control (`boolean` checkbox, `counter` `-`/`+1` readout, `time` `HH:MM` input), current streak, and rolling 7-day completion percentage.
- **SC-004**: Saving a habit log or daily check-in multiple times for the same local date results in exactly one persisted record reflecting the latest values, with updated header progress and wake-time trend immediately visible.
- **SC-005**: 100% of simulated loading, empty-habit, network-failure, and `{"detail": "..."}` error states render cleanly without runtime crashes, `NaN` values, horizontal mobile overflow, or lost error context.
- **SC-006**: 0 backend API contract changes and 0 CORS errors during local development, with both the full frontend unit test suite and existing backend test/lint/type gates passing at 100%.

## Assumptions

- **Existing backend contract reused verbatim**:
  - `GET /api/v1/dashboard?date=YYYY-MM-DD`
  - `PUT /api/v1/habits/{habit_id}/logs/{log_date}` (or `PUT /api/v1/habits/{habit_id}/logs` with `log_date`)
  - `PUT /api/v1/check-ins/{log_date}` (or `PUT /api/v1/check-ins` with `log_date`)
  - Error envelope: `{"detail": "..."}`
- **Local dev CORS strategy**: Use an Angular dev-server proxy (`proxy.conf.json`) forwarding `/api` and `/health` to `http://127.0.0.1:8000` so the browser stays same-origin and the FastAPI backend remains untouched (preserving FR-014 and Constitution Principle V).
- **Date stepping policy**: Forward date navigation allows moving into future dates as well as returning to today, since the existing dashboard endpoint supports any valid `YYYY-MM-DD` date; the "Today" button appears whenever the selected date differs from the current local date.
- **Initial date source**: Client initializes `selectedDate` from the browser's local calendar date (falling back/syncing to the backend's `date` field returned by `GET /api/v1/dashboard` when loaded without a date query parameter so configured backend `TIMEZONE` is respected).
- **Counter step behavior**: `-` decrements by `1` (clamped at `0`) and `+1` increments by `1`, letting the backend auto-compute `is_completed` against `target_value` (omitting `is_completed` on counter upserts).
- **Pillar display order**: `sleep` → `sunlight` → `food` → `skin` → `movement`, displaying friendly labels (`Sleep`, `Sunlight`, `Food & Hydration`, `Skin`, `Movement`).
- **Scope boundary**: Habit creation/editing/archiving UI, multi-page analytics views, dark-mode theming toggles, authentication, and offline sync are out of scope for Milestone 2 and can be added in subsequent milestones if desired.
- **Governance**: Frontend lives cleanly in a dedicated `frontend/` directory alongside the existing backend `app/`, `alembic/`, and `tests/`, leaving all existing backend code, migrations, and passing CI checks untouched.
