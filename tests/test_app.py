import psycopg

from app import create_app


def test_landing_page_shows_live_service_status():
    client = create_app({"TESTING": True}).test_client()

    response = client.get("/")

    assert response.status_code == 200
    assert b"Your service is" in response.data
    assert b"PostgreSQL database" in response.data
    assert b"/health" in response.data


def test_health_reports_missing_database_configuration():
    client = create_app({"TESTING": True, "DATABASE_URL": None}).test_client()

    response = client.get("/health")

    assert response.status_code == 503
    assert response.json == {"status": "unhealthy", "database": "unavailable"}


def test_post_notes_rejects_empty_content():
    client = create_app({"TESTING": True}).test_client()

    response = client.post("/notes", json={"content": "   "})

    assert response.status_code == 400
    assert response.json == {"error": "content must be a non-empty string"}


def test_database_errors_return_generic_response(monkeypatch):
    def fail_to_connect(*_args, **_kwargs):
        raise psycopg.OperationalError("connection detail must not be exposed")

    monkeypatch.setattr("app.psycopg.connect", fail_to_connect)
    client = create_app(
        {"TESTING": True, "DATABASE_URL": "postgresql://placeholder"}
    ).test_client()

    response = client.get("/notes")

    assert response.status_code == 503
    assert response.json == {"error": "database unavailable"}
    assert b"connection detail" not in response.data
