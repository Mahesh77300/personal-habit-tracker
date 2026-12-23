"""Integration tests for the daily dashboard summary endpoint."""

from fastapi.testclient import TestClient

from app.core.clock import today_local
from app.core.config import Settings


def test_dashboard_zero_active_habits(client: TestClient, test_settings: Settings) -> None:
    resp = client.get("/api/v1/dashboard")
    assert resp.status_code == 200
    body = resp.json()
    assert body["date"] == today_local(test_settings).isoformat()
    assert body["timezone"] == "America/New_York"
    assert body["habits"] == []
    assert body["daily_check_in"] is None
    assert body["current_streak"] == 0
    assert body["rolling_7d_completion_pct"] == 0.0
    assert body["wake_time_trend"]["average_wake_time"] is None
    assert body["wake_time_trend"]["entries"] == []


def test_dashboard_multi_day_summary_statuses_streaks_and_wake_trend(client: TestClient) -> None:
    h_bool = client.post(
        "/api/v1/habits",
        json={"name": "Stretch", "pillar": "movement", "tracking_type": "boolean"},
    ).json()
    h_ctr = client.post(
        "/api/v1/habits",
        json={
            "name": "Water",
            "pillar": "food",
            "tracking_type": "counter",
            "target_value": 8,
            "unit": "glasses",
        },
    ).json()
    h_inactive = client.post(
        "/api/v1/habits",
        json={
            "name": "Archived",
            "pillar": "skin",
            "tracking_type": "boolean",
            "is_active": False,
        },
    ).json()

    # Day 2026-12-21 & 2026-12-22: both active habits completed (overall streak = 2).
    for d in ("2026-12-21", "2026-12-22"):
        assert (
            client.put(
                f"/api/v1/habits/{h_bool['id']}/logs/{d}", json={"is_completed": True}
            ).status_code
            == 200
        )
        assert (
            client.put(
                f"/api/v1/habits/{h_ctr['id']}/logs/{d}", json={"value_numeric": 8}
            ).status_code
            == 200
        )

    # Day 2026-12-23: bool completed, counter partial (4/8).
    assert (
        client.put(
            f"/api/v1/habits/{h_bool['id']}/logs/2026-12-23", json={"is_completed": True}
        ).status_code
        == 200
    )
    assert (
        client.put(
            f"/api/v1/habits/{h_ctr['id']}/logs/2026-12-23", json={"value_numeric": 4}
        ).status_code
        == 200
    )

    # Log on inactive habit must not affect dashboard active list or metrics.
    assert (
        client.put(
            f"/api/v1/habits/{h_inactive['id']}/logs/2026-12-23", json={"is_completed": True}
        ).status_code
        == 200
    )

    # Boundary wake times near midnight within trailing 7-day window.
    client.put(
        "/api/v1/check-ins/2026-12-22",
        json={
            "wake_time": "23:55",
            "sleep_time": "08:00",
            "energy_score": 3,
            "skin_score": 3,
        },
    )
    client.put(
        "/api/v1/check-ins/2026-12-23",
        json={
            "wake_time": "00:05",
            "sleep_time": "08:15",
            "energy_score": 4,
            "skin_score": 4,
        },
    )

    resp = client.get("/api/v1/dashboard?date=2026-12-23")
    assert resp.status_code == 200
    data = resp.json()

    assert data["date"] == "2026-12-23"
    assert len(data["habits"]) == 2
    by_name = {item["habit"]["name"]: item for item in data["habits"]}

    assert by_name["Stretch"]["status"] == "completed"
    assert by_name["Stretch"]["current_streak"] == 3
    assert by_name["Stretch"]["rolling_7d_completion_pct"] == 42.9

    assert by_name["Water"]["status"] == "partial"
    assert by_name["Water"]["current_streak"] == 2
    assert by_name["Water"]["rolling_7d_completion_pct"] == 28.6

    # Overall streak uses grace period on 2026-12-23 -> 2 (2026-12-21 & 2026-12-22).
    assert data["current_streak"] == 2
    # 5 completed out of 14 active habit-days = 35.7%
    assert data["rolling_7d_completion_pct"] == 35.7

    assert data["daily_check_in"]["log_date"] == "2026-12-23"
    trend = data["wake_time_trend"]
    assert trend["window_start"] == "2026-12-17"
    assert trend["window_end"] == "2026-12-23"
    assert trend["average_wake_time"] == "00:00"
    assert [e["log_date"] for e in trend["entries"]] == ["2026-12-22", "2026-12-23"]


def test_dashboard_invalid_date_returns_422(client: TestClient) -> None:
    resp = client.get("/api/v1/dashboard?date=23-12-2026")
    assert resp.status_code == 422
    assert "detail" in resp.json()


def test_dashboard_unlogged_habit_status(client: TestClient) -> None:
    client.post(
        "/api/v1/habits",
        json={"name": "Sun Exposure", "pillar": "sunlight", "tracking_type": "boolean"},
    )
    resp = client.get("/api/v1/dashboard?date=2026-12-23")
    assert resp.status_code == 200
    assert resp.json()["habits"][0]["status"] == "unlogged"
    assert resp.json()["habits"][0]["log"] is None
