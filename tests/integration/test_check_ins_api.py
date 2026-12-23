"""Integration tests for idempotent daily check-ins."""

from fastapi.testclient import TestClient

from app.core.clock import today_local
from app.core.config import Settings


def test_check_in_upsert_today_and_idempotency(
    client: TestClient,
    test_settings: Settings,
) -> None:
    assert client.get("/api/v1/check-ins/today").status_code == 404

    first = client.put(
        "/api/v1/check-ins",
        json={
            "wake_time": "07:05",
            "sleep_time": "23:15",
            "energy_score": 4,
            "skin_score": 4,
            "note": "Initial entry",
        },
    )
    assert first.status_code == 200
    data1 = first.json()
    expected_today = today_local(test_settings).isoformat()
    assert data1["log_date"] == expected_today
    assert data1["wake_time"] == "07:05"
    assert data1["sleep_time"] == "23:15"

    # Second PUT updates the same row in place.
    second = client.put(
        f"/api/v1/check-ins/{expected_today}",
        json={
            "wake_time": "07:00",
            "sleep_time": "23:00",
            "energy_score": 5,
            "skin_score": 5,
            "note": "Updated reflection",
        },
    )
    assert second.status_code == 200
    data2 = second.json()
    assert data2["id"] == data1["id"]
    assert data2["energy_score"] == 5
    assert data2["note"] == "Updated reflection"
    assert data2["created_at"] == data1["created_at"]

    today_resp = client.get("/api/v1/check-ins/today")
    assert today_resp.status_code == 200
    assert today_resp.json()["id"] == data1["id"]

    listing = client.get("/api/v1/check-ins").json()
    assert len(listing) == 1


def test_check_in_range_list_and_errors(client: TestClient) -> None:
    for d in ("2026-12-20", "2026-12-21", "2026-12-22"):
        resp = client.put(
            f"/api/v1/check-ins/{d}",
            json={
                "wake_time": "07:00",
                "sleep_time": "23:30",
                "energy_score": 3,
                "skin_score": 4,
            },
        )
        assert resp.status_code == 200

    # Ordered DESC.
    all_items = client.get("/api/v1/check-ins").json()
    assert [i["log_date"] for i in all_items] == ["2026-12-22", "2026-12-21", "2026-12-20"]

    ranged = client.get("/api/v1/check-ins?start_date=2026-12-21&end_date=2026-12-22").json()
    assert [i["log_date"] for i in ranged] == ["2026-12-22", "2026-12-21"]

    # Missing date -> 404.
    assert client.get("/api/v1/check-ins/1999-01-01").status_code == 404

    # Inverted range -> 422.
    assert (
        client.get("/api/v1/check-ins?start_date=2026-12-25&end_date=2026-12-20").status_code == 422
    )

    # Validation failures -> 422.
    base = {
        "wake_time": "07:00",
        "sleep_time": "23:00",
        "energy_score": 3,
        "skin_score": 3,
    }
    assert client.put("/api/v1/check-ins", json={**base, "energy_score": 0}).status_code == 422
    assert client.put("/api/v1/check-ins", json={**base, "energy_score": 6}).status_code == 422
    assert client.put("/api/v1/check-ins", json={**base, "skin_score": 6}).status_code == 422
    assert client.put("/api/v1/check-ins", json={**base, "wake_time": "25:00"}).status_code == 422
    assert client.put("/api/v1/check-ins", json={**base, "sleep_time": "11pm"}).status_code == 422
    assert client.put("/api/v1/check-ins", json={**base, "extra": 1}).status_code == 422
    assert client.put("/api/v1/check-ins", json={**base, "energy_score": True}).status_code == 422
