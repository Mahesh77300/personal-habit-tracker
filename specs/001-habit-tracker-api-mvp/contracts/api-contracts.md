# REST API & Pydantic v2 Contracts

**Feature**: `001-habit-tracker-api-mvp`
**Date**: 2026-12-23
**Base Path**: `/api/v1` (except `GET /health`)
**OpenAPI Docs**: `/docs` (Swagger UI), `/redoc`, `/openapi.json`

## Global Contract Conventions

- **Date format**: Strict local calendar date `YYYY-MM-DD` (resolved via configured `TIMEZONE` IANA identifier with host system local timezone fallback when omitted).
- **Time format**: Strict 24-hour clock time `HH:MM` (regex `^(?:[01]\d|2[0-3]):[0-5]\d$`; rejects `24:00`, `25:00`, `7am`, `7:5`). Serialized identically as `"HH:MM"`.
- **Error response envelope**: Every error (`400`, `404`, `422`, `500`) returns JSON:
  ```json
  { "detail": "Human-readable error description" }
  ```
  Raw stack traces and internal exception details are NEVER exposed.
- **Request tracing header**: Every response (success or error) includes `X-Request-ID`. If the client supplies a valid `X-Request-ID` (ASCII alphanumeric, `-`, or `_`, length 1–64), it is echoed; otherwise a UUID4 hex string is generated.
- **HTTP Status Codes**: `200 OK`, `201 Created`, `400 Bad Request`, `404 Not Found`, `422 Unprocessable Entity` (and `500 Internal Server Error` only as last-resort safety net).
- **OpenAPI Metadata**: Every route defines `summary`, `description`, `response_model`, and `tags` (`Health`, `Habits`, `Habit Logs`, `Check-Ins`, `Dashboard`).
- **Pydantic v2**: All read DTOs set `model_config = ConfigDict(from_attributes=True)`. All create/update DTOs set `model_config = ConfigDict(extra="forbid")` to reject unexpected fields strictly.

---

## Endpoints

### 1. Health

#### `GET /health`
- **Tags**: `Health`
- **Summary**: Service health check
- **Response `200 OK`**:
  ```json
  {
    "status": "ok",
    "timezone": "America/New_York",
    "today_local": "2026-12-23"
  }
  ```

---

### 2. Habits (`tags=["Habits"]`)

#### `GET /api/v1/habits`
- **Summary**: List habits
- **Query Params**:
  - `pillar` (optional): `sleep | sunlight | food | skin | movement`
  - `active` (optional): `bool`
- **Ordering**: Ordered deterministically by `pillar ASC, id ASC`.
- **Response `200 OK`**: `list[HabitRead]`
- **Errors**: `422` if `pillar` or `active` cannot be parsed.

#### `POST /api/v1/habits`
- **Summary**: Create a new habit
- **Request Body (`HabitCreate`)**:
  ```json
  {
    "name": "Evening Walk",
    "description": "20-minute walk after dinner",
    "pillar": "movement",
    "tracking_type": "counter",
    "target_value": 20,
    "unit": "minutes",
    "is_active": true
  }
  ```
  - `name`: required, stripped non-empty string (1–120 chars)
  - `pillar`: required `HabitPillar`
  - `tracking_type`: required `TrackingType`
  - `description`: optional string (max 500 chars)
  - `target_value`: optional finite float `>= 0`
  - `unit`: optional stripped string (max 40 chars)
  - `is_active`: optional bool (default `true`)
- **Response `201 Created`**: `HabitRead`
- **Errors**:
  - `400`: Duplicate habit name within the same pillar (case-insensitive)
  - `422`: Validation failure (blank name, invalid pillar/tracking_type, negative `target_value`, extra unknown fields)

#### `GET /api/v1/habits/{habit_id}`
- **Summary**: Get a single habit by ID
- **Response `200 OK`**: `HabitRead`
- **Errors**: `404` if habit does not exist; `422` if `habit_id` is not a valid positive integer.

#### `PATCH /api/v1/habits/{habit_id}`
- **Summary**: Update an existing habit (partial update)
- **Request Body (`HabitUpdate`)**: Any subset of `name`, `description`, `pillar`, `tracking_type`, `target_value`, `unit`, `is_active` (with explicit `None` allowed for nullable fields `description`, `target_value`, `unit`).
- **Response `200 OK`**: `HabitRead`
- **Errors**:
  - `400`: Renaming/moving collides case-insensitively with another habit in the target pillar
  - `404`: Habit not found
  - `422`: Invalid field values or unknown fields

**`HabitRead` Schema**:
```json
{
  "id": 1,
  "slug": "sunlight-morning-outdoor",
  "name": "Morning Outdoor Sunlight",
  "description": "Get natural outdoor daylight shortly after waking",
  "pillar": "sunlight",
  "tracking_type": "counter",
  "target_value": 15.0,
  "unit": "minutes",
  "is_active": true,
  "is_seeded": true,
  "created_at": "2026-12-23T05:00:00Z",
  "updated_at": "2026-12-23T05:00:00Z"
}
```

---

### 3. Habit Logs (`tags=["Habit Logs"]`)

#### `PUT /api/v1/habits/{habit_id}/logs`
- **Summary**: Upsert a habit log (defaults to current local calendar date)
- **Request Body (`HabitLogUpsert`)**:
  ```json
  {
    "log_date": "2026-12-23",
    "is_completed": true,
    "value_numeric": 15,
    "value_time": null,
    "note": "Sunny morning walk"
  }
  ```
  - `log_date`: optional `YYYY-MM-DD`; defaults to `today_local()` when omitted.
  - `is_completed`: optional `bool` (required for `boolean` habits; auto-derived if omitted for `counter`/`time` habits).
  - `value_numeric`: optional finite float `>= 0` (required for `counter` habits; MUST be omitted/`null` for `boolean` and `time`).
  - `value_time`: optional `"HH:MM"` (required for `time` habits unless `is_completed` is `false`; MUST be omitted/`null` for `boolean` and `counter`).
  - `note`: optional string (max 500 chars).
- **Idempotency**: Creates or updates the unique row for `(habit_id, log_date)`.
- **Response `200 OK`**: `HabitLogRead`
- **Errors**:
  - `404`: Habit does not exist
  - `422`: Tracking-type payload mismatch, negative counter, invalid `HH:MM`, invalid `YYYY-MM-DD`, or extra fields

#### `PUT /api/v1/habits/{habit_id}/logs/{log_date}`
- **Summary**: Upsert a habit log for an explicit local calendar date
- **Path Params**: `habit_id` (`int >= 1`), `log_date` (`YYYY-MM-DD`)
- **Request Body (`HabitLogDateUpsert`)**: Same fields as `HabitLogUpsert` without `log_date` (date comes from path).
- **Response `200 OK`**: `HabitLogRead`
- **Errors**: `404`, `422`

#### `GET /api/v1/habits/{habit_id}/logs`
- **Summary**: List logs for a habit
- **Query Params**:
  - `start_date` (optional): `YYYY-MM-DD`
  - `end_date` (optional): `YYYY-MM-DD`
  - Rejects `start_date > end_date` with `422`.
- **Ordering**: Ordered by `log_date DESC`.
- **Response `200 OK`**: `list[HabitLogRead]`
- **Errors**: `404` if habit does not exist; `422` on invalid dates or inverted range.

**`HabitLogRead` Schema**:
```json
{
  "id": 10,
  "habit_id": 3,
  "log_date": "2026-12-23",
  "is_completed": true,
  "value_numeric": 15.0,
  "value_time": null,
  "note": "Sunny morning walk",
  "created_at": "2026-12-23T13:15:00Z",
  "updated_at": "2026-12-23T13:15:00Z"
}
```

---

### 4. Daily Check-Ins (`tags=["Check-Ins"]`)

#### `PUT /api/v1/check-ins`
- **Summary**: Upsert a daily check-in (defaults to current local calendar date)
- **Request Body (`DailyCheckInUpsert`)**:
  ```json
  {
    "log_date": "2026-12-23",
    "wake_time": "07:05",
    "sleep_time": "23:15",
    "energy_score": 4,
    "skin_score": 4,
    "note": "Felt rested"
  }
  ```
  - `log_date`: optional `YYYY-MM-DD`; defaults to `today_local()`.
  - `wake_time`: required `"HH:MM"`.
  - `sleep_time`: required `"HH:MM"`.
  - `energy_score`: required integer `1..5` inclusive.
  - `skin_score`: required integer `1..5` inclusive.
  - `note`: optional string (max 1000 chars).
- **Idempotency**: Creates or updates the unique row for `log_date`.
- **Response `200 OK`**: `DailyCheckInRead`
- **Errors**: `422` on invalid time, score out of `1..5`, invalid date, or extra fields.

#### `PUT /api/v1/check-ins/{log_date}`
- **Summary**: Upsert a daily check-in for an explicit local calendar date
- **Request Body (`DailyCheckInDateUpsert`)**: Same fields as `DailyCheckInUpsert` without `log_date`.
- **Response `200 OK`**: `DailyCheckInRead`
- **Errors**: `422`

#### `GET /api/v1/check-ins/today`
- **Summary**: Retrieve the daily check-in for the current local calendar date
- **Response `200 OK`**: `DailyCheckInRead`
- **Errors**: `404` if no check-in exists for today.

#### `GET /api/v1/check-ins/{log_date}`
- **Summary**: Retrieve the daily check-in for a specific local calendar date
- **Response `200 OK`**: `DailyCheckInRead`
- **Errors**: `404` if no check-in exists for `log_date`; `422` on invalid date format.

#### `GET /api/v1/check-ins`
- **Summary**: List daily check-ins (optionally filtered by date range)
- **Query Params**: `start_date` (optional `YYYY-MM-DD`), `end_date` (optional `YYYY-MM-DD`); rejects `start_date > end_date` with `422`.
- **Ordering**: `log_date DESC`.
- **Response `200 OK`**: `list[DailyCheckInRead]`

**`DailyCheckInRead` Schema**:
```json
{
  "id": 1,
  "log_date": "2026-12-23",
  "wake_time": "07:05",
  "sleep_time": "23:15",
  "energy_score": 4,
  "skin_score": 4,
  "note": "Felt rested",
  "created_at": "2026-12-23T12:10:00Z",
  "updated_at": "2026-12-23T12:10:00Z"
}
```

---

### 5. Dashboard (`tags=["Dashboard"]`)

#### `GET /api/v1/dashboard`
- **Summary**: Daily habit dashboard summary with streaks, rolling 7-day completion, and wake-time trend
- **Query Params**: `date` (optional `YYYY-MM-DD`; defaults to `today_local()`).
- **Response `200 OK` (`DashboardSummary`)**:
  ```json
  {
    "date": "2026-12-23",
    "timezone": "America/New_York",
    "habits": [
      {
        "habit": { "...": "HabitRead" },
        "log": { "...": "HabitLogRead or null" },
        "status": "completed",
        "current_streak": 4,
        "rolling_7d_completion_pct": 85.7
      }
    ],
    "daily_check_in": { "...": "DailyCheckInRead or null" },
    "current_streak": 2,
    "rolling_7d_completion_pct": 71.4,
    "wake_time_trend": {
      "window_start": "2026-12-17",
      "window_end": "2026-12-23",
      "average_wake_time": "07:02",
      "entries": [
        {
          "log_date": "2026-12-17",
          "wake_time": "07:00",
          "sleep_time": "23:10"
        }
      ]
    }
  }
  ```
  - `status`: `"completed"` (log exists and `is_completed == true`), `"partial"` (log exists and `is_completed == false`, e.g., counter below target), or `"unlogged"` (no log for `date`).
  - `current_streak`: overall consecutive days where **all** active habits were completed (with today-unlogged grace period; `0` if no active habits).
  - `rolling_7d_completion_pct`: inclusive `[date - 6 days, date]` window rounded to 1 decimal place (`0.0` if no active habits).
  - `wake_time_trend.average_wake_time`: circular time-of-day average in `"HH:MM"` or `null` (when no entries or canceling opposite times).
  - `wake_time_trend.entries`: chronological (`log_date ASC`) recorded check-ins within `[date - 6 days, date]`.
- **Errors**: `422` if `date` is not a valid `YYYY-MM-DD` local date.
