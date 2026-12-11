import pytest

pytestmark = pytest.mark.django_db


def test_health_endpoint_returns_ok_when_database_is_available(client):
    response = client.get("/health/")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "database": "ok",
    }


def test_health_endpoint_accepts_only_get(client):
    response = client.post("/health/")

    assert response.status_code == 405
