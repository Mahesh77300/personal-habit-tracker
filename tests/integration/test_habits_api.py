"""Integration tests for starter seeding on startup and Habits CRUD API."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session, sessionmaker

import app.main as main_module
from app.core.config import Settings
from app.models.habit import Habit


def test_lifespan_seeds_starter_habits_idempotently(
    db_engine_and_factory: tuple[Engine, sessionmaker[Session]],
    temp_db_url: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _, factory = db_engine_and_factory
    cfg = Settings(
        DATABASE_URL=temp_db_url,
        TIMEZONE="America/New_York",
        SEED_ON_STARTUP=True,
        LOG_LEVEL="WARNING",
    )
    monkeypatch.setattr(main_module, "get_settings", lambda: cfg)
    monkeypatch.setattr(main_module, "SessionLocal", factory)

    app1 = main_module.create_app()
    with TestClient(app1):
        pass
    with factory() as db:
        assert len(list(db.scalars(select(Habit)).all())) == 9

    # Second startup must remain at 9 rows.
    app2 = main_module.create_app()
    with TestClient(app2):
        pass
    with factory() as db:
        assert len(list(db.scalars(select(Habit)).all())) == 9


def test_list_habits_and_filters(seeded_client: TestClient) -> None:
    resp = seeded_client.get("/api/v1/habits")
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) == 9
    assert {item["pillar"] for item in items} == {
        "sleep",
        "sunlight",
        "food",
        "skin",
        "movement",
    }

    sleep_resp = seeded_client.get("/api/v1/habits?pillar=sleep")
    assert sleep_resp.status_code == 200
    sleep_items = sleep_resp.json()
    assert len(sleep_items) == 2
    assert all(i["pillar"] == "sleep" for i in sleep_items)

    # Deactivate one sleep habit and verify combined pillar + active filter.
    first_id = sleep_items[0]["id"]
    patch_resp = seeded_client.patch(f"/api/v1/habits/{first_id}", json={"is_active": False})
    assert patch_resp.status_code == 200
    assert patch_resp.json()["is_active"] is False

    active_sleep = seeded_client.get("/api/v1/habits?pillar=sleep&active=true").json()
    assert len(active_sleep) == 1
    inactive_sleep = seeded_client.get("/api/v1/habits?pillar=sleep&active=false").json()
    assert len(inactive_sleep) == 1
    assert inactive_sleep[0]["id"] == first_id


def test_create_habit_success_and_duplicate_conflict(client: TestClient) -> None:
    payload = {
        "name": "Evening Walk",
        "description": "Walk after dinner",
        "pillar": "movement",
        "tracking_type": "counter",
        "target_value": 20,
        "unit": "minutes",
    }
    resp = client.post("/api/v1/habits", json=payload)
    assert resp.status_code == 201
    created = resp.json()
    assert created["name"] == "Evening Walk"
    assert created["is_active"] is True
    assert created["is_seeded"] is False

    # Case-insensitive duplicate within the same pillar returns 400.
    dup = {**payload, "name": "evening walk"}
    dup_resp = client.post("/api/v1/habits", json=dup)
    assert dup_resp.status_code == 400
    assert "detail" in dup_resp.json()

    # Same name in a different pillar is allowed.
    other_pillar = {**payload, "pillar": "sunlight"}
    assert client.post("/api/v1/habits", json=other_pillar).status_code == 201


def test_get_and_update_habit_errors(client: TestClient) -> None:
    assert client.get("/api/v1/habits/999").status_code == 404
    assert client.patch("/api/v1/habits/999", json={"name": "Nope"}).status_code == 404

    h1 = client.post(
        "/api/v1/habits",
        json={"name": "SPF", "pillar": "skin", "tracking_type": "boolean"},
    ).json()
    h2 = client.post(
        "/api/v1/habits",
        json={"name": "Moisturizer", "pillar": "skin", "tracking_type": "boolean"},
    ).json()

    # Rename collision returns 400.
    collide = client.patch(f"/api/v1/habits/{h2['id']}", json={"name": "spf"})
    assert collide.status_code == 400
    assert "detail" in collide.json()

    # Invalid update payloads return 422.
    assert client.patch(f"/api/v1/habits/{h1['id']}", json={"name": "   "}).status_code == 422
    assert client.patch(f"/api/v1/habits/{h1['id']}", json={"target_value": -1}).status_code == 422
    assert (
        client.post(
            "/api/v1/habits",
            json={"name": "Bad", "pillar": "mind", "tracking_type": "boolean"},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/habits",
            json={"name": "Extra", "pillar": "skin", "tracking_type": "boolean", "foo": "bar"},
        ).status_code
        == 422
    )
