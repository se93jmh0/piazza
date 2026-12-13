from fastapi.testclient import TestClient


def test_home(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["greeting"] == "Welcome to Piazza!"


def test_get_health(client):
    response = client.get("/health")

    assert response.status_code == 200
