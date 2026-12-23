"""Integration tests for /health, X-Request-ID tracing, OpenAPI metadata, and error masking."""

from fastapi.testclient import TestClient

from app.main import create_app


def test_health_and_request_id_generation_and_echo(client: TestClient) -> None:
    r1 = client.get("/health")
    assert r1.status_code == 200
    body = r1.json()
    assert body["status"] == "ok"
    assert body["timezone"] == "America/New_York"
    assert "X-Request-ID" in r1.headers
    assert len(r1.headers["X-Request-ID"]) == 32

    r2 = client.get("/health", headers={"X-Request-ID": "trace-abc_123"})
    assert r2.status_code == 200
    assert r2.headers["X-Request-ID"] == "trace-abc_123"

    # Invalid inbound request ID must be replaced with a safe generated one.
    r3 = client.get("/health", headers={"X-Request-ID": "bad header with spaces!"})
    assert r3.status_code == 200
    assert r3.headers["X-Request-ID"] != "bad header with spaces!"
    assert len(r3.headers["X-Request-ID"]) == 32


def test_openapi_metadata_completeness_and_docs(client: TestClient) -> None:
    docs = client.get("/docs")
    assert docs.status_code == 200

    schema = client.get("/openapi.json").json()
    paths = schema["paths"]
    assert paths, "Expected API paths in OpenAPI schema"

    for path, methods in paths.items():
        for method, operation in methods.items():
            assert operation.get("summary"), f"Missing summary for {method.upper()} {path}"
            assert operation.get("description"), f"Missing description for {method.upper()} {path}"
            assert operation.get("tags"), f"Missing tags for {method.upper()} {path}"
            assert operation.get("responses"), f"Missing responses for {method.upper()} {path}"


def test_error_envelope_consistency_and_request_id_on_errors(client: TestClient) -> None:
    r404 = client.get("/api/v1/habits/99999")
    assert r404.status_code == 404
    assert list(r404.json().keys()) == ["detail"]
    assert "X-Request-ID" in r404.headers

    r422 = client.post(
        "/api/v1/habits",
        json={"name": "", "pillar": "invalid", "tracking_type": "boolean"},
    )
    assert r422.status_code == 422
    assert list(r422.json().keys()) == ["detail"]
    assert isinstance(r422.json()["detail"], str)
    assert "X-Request-ID" in r422.headers


def test_unhandled_exception_masks_stack_trace() -> None:
    app = create_app()

    @app.get("/boom", summary="Trigger error", description="Test route", tags=["Health"])
    def boom() -> dict[str, str]:
        raise RuntimeError("secret database password leaked")

    client = TestClient(app, raise_server_exceptions=False)
    resp = client.get("/boom")
    assert resp.status_code == 500
    assert resp.json() == {"detail": "An unexpected internal error occurred."}
    assert "Traceback" not in resp.text
    assert "secret database password" not in resp.text
    assert "X-Request-ID" in resp.headers
