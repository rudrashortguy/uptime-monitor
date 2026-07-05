from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_create_and_list_url():
    r = client.post("/api/urls", json={"name": "Example", "url": "https://example.com"})
    assert r.status_code == 200
    data = r.json()
    assert data["name"] == "Example"

    r2 = client.get("/api/urls")
    assert any(u["name"] == "Example" for u in r2.json())

def test_status_returns_list():
    r = client.get("/api/status")
    assert r.status_code == 200
    assert isinstance(r.json(), list)

def test_history_404():
    r = client.get("/api/history/99999")
    assert r.status_code == 200

def test_delete_url():
    r = client.post("/api/urls", json={"name": "Del", "url": "https://del.example.com"})
    uid = r.json()["id"]
    r2 = client.delete(f"/api/urls/{uid}")
    assert r2.status_code == 200
