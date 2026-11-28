import httpx
import psycopg
import pytest


def test_health_and_docs():
    with httpx.Client(base_url="http://api:8000", trust_env=False) as client:
        assert client.get("/health").json() == {"ok": 1}
        assert client.get("/docs").is_success
        assert "/health" in client.get("/openapi.json").json()["paths"]


def test_access():
    with psycopg.connect(autocommit=True) as db:
        assert db.execute("SELECT current_user").fetchone() == ("pawly_api",)
        for query in (
            "CREATE TABLE pawly.forbidden(id int)",
            "DELETE FROM audit_log WHERE false",
            "UPDATE audit_log SET actor = actor WHERE false",
        ):
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                db.execute(query)
