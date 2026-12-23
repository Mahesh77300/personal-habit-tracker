"""Integration tests for idempotent daily habit log upserts and validation."""

from datetime import UTC, datetime

from fastapi.testclient import TestClient

from app.core.clock import today_local
from app.core.config import Settings


def _create_habit(
    client: TestClient,
    name: str,
    pillar: str,
    tracking_type: str,
    target_value: float | None = None,
) -> dict[str, object]:
    body: dict[str, object] = {
        "name": name,
        "pillar": pillar,
        "tracking_type": tracking_type,
    }
    if target_value is not None:
        body["target_value"] = target_value
    resp = client.post("/api/v1/habits", json=body)
    assert resp.status_code == 201
    return dict(resp.json())


def test_boolean_habit_log_idempotent_upsert_and_default_date(
    client: TestClient,
    test_settings: Settings,
) -> None:
    habit = _create_habit(client, "Read 10 pages", "sleep", "boolean")
    habit_id = habit["id"]

    first = client.put(f"/api/v1/habits/{habit_id}/logs", json={"is_completed": True})
    assert first.status_code == 200
    data1 = first.json()
    expected_today = today_local(test_settings).isoformat()
    assert data1["log_date"] == expected_today
    assert data1["is_completed"] is True

    # Repeat for same date updates in place without duplicating.
    second = client.put(
        f"/api/v1/habits/{habit_id}/logs/{expected_today}",
        json={"is_completed": False, "note": "Corrected"},
    )
    assert second.status_code == 200
    data2 = second.json()
    assert data2["id"] == data1["id"]
    assert data2["is_completed"] is False
    assert data2["note"] == "Corrected"
    assert data2["created_at"] == data1["created_at"]

    logs = client.get(f"/api/v1/habits/{habit_id}/logs").json()
    assert len(logs) == 1


def test_counter_habit_auto_completion_and_upsert(client: TestClient) -> None:
    habit = _create_habit(client, "Water", "food", "counter", target_value=8)
    habit_id = habit["id"]

    below = client.put(f"/api/v1/habits/{habit_id}/logs/2026-12-20", json={"value_numeric": 3})
    assert below.status_code == 200
    assert below.json()["is_completed"] is False
    assert below.json()["value_numeric"] == 3.0

    met = client.put(f"/api/v1/habits/{habit_id}/logs/2026-12-20", json={"value_numeric": 8})
    assert met.status_code == 200
    assert met.json()["id"] == below.json()["id"]
    assert met.json()["is_completed"] is True
    assert met.json()["value_numeric"] == 8.0


def test_time_habit_upsert_and_list_range_filtering(client: TestClient) -> None:
    habit = _create_habit(client, "Bedtime", "sleep", "time")
    habit_id = habit["id"]

    r1 = client.put(f"/api/v1/habits/{habit_id}/logs/2026-12-21", json={"value_time": "23:15"})
    assert r1.status_code == 200
    assert r1.json()["is_completed"] is True
    assert r1.json()["value_time"] == "23:15"

    r2 = client.put(f"/api/v1/habits/{habit_id}/logs/2026-12-22", json={"value_time": "22:55"})
    assert r2.status_code == 200
    r3 = client.put(f"/api/v1/habits/{habit_id}/logs/2026-12-23", json={"value_time": "23:05"})
    assert r3.status_code == 200

    all_logs = client.get(f"/api/v1/habits/{habit_id}/logs").json()
    assert [entry["log_date"] for entry in all_logs] == ["2026-12-23", "2026-12-22", "2026-12-21"]

    filtered = client.get(
        f"/api/v1/habits/{habit_id}/logs?start_date=2026-12-22&end_date=2026-12-23"
    ).json()
    assert [entry["log_date"] for entry in filtered] == ["2026-12-23", "2026-12-22"]


def test_habit_log_errors_and_validation(client: TestClient) -> None:
    # Unknown habit -> 404
    assert client.put("/api/v1/habits/999/logs", json={"is_completed": True}).status_code == 404
    assert client.get("/api/v1/habits/999/logs").status_code == 404

    bool_h = _create_habit(client, "Floss", "skin", "boolean")
    ctr_h = _create_habit(client, "Walk", "movement", "counter", target_value=30)
    time_h = _create_habit(client, "Wake", "sleep", "time")

    # Tracking-type mismatches -> 422
    assert client.put(f"/api/v1/habits/{bool_h['id']}/logs", json={}).status_code == 422
    assert (
        client.put(
            f"/api/v1/habits/{bool_h['id']}/logs",
            json={"is_completed": True, "value_numeric": 2},
        ).status_code
        == 422
    )
    assert (
        client.put(
            f"/api/v1/habits/{ctr_h['id']}/logs",
            json={"value_numeric": -5},
        ).status_code
        == 422
    )
    assert (
        client.put(
            f"/api/v1/habits/{ctr_h['id']}/logs",
            json={"value_time": "07:00"},
        ).status_code
        == 422
    )
    assert (
        client.put(
            f"/api/v1/habits/{time_h['id']}/logs",
            json={"value_time": "25:00"},
        ).status_code
        == 422
    )
    assert (
        client.put(
            f"/api/v1/habits/{time_h['id']}/logs",
            json={"value_time": "7am"},
        ).status_code
        == 422
    )
    assert (
        client.put(
            f"/api/v1/habits/{time_h['id']}/logs/not-a-date",
            json={"value_time": "07:00"},
        ).status_code
        == 422
    )

    # Inverted date range -> 422
    inv = client.get(
        f"/api/v1/habits/{bool_h['id']}/logs?start_date=2026-12-25&end_date=2026-12-20"
    )
    assert inv.status_code == 422
    assert "detail" in inv.json()


def test_default_date_ignores_utc_midnight_rollover(client: TestClient) -> None:
    habit = _create_habit(client, "Midnight Check", "sleep", "boolean")
    # Confirm America/New_York resolves properly even when UTC instant is on the next day.
    cfg = Settings(TIMEZONE="America/New_York", SEED_ON_STARTUP=False)
    assert today_local(cfg, datetime(2027, 1, 1, 1, 0, tzinfo=UTC)).isoformat() == ("2026-12-31")
    resp = client.put(f"/api/v1/habits/{habit['id']}/logs", json={"is_completed": True})
    assert resp.status_code == 200
