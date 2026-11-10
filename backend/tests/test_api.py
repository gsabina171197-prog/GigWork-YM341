"""REST API entegrasyon testleri (FastAPI TestClient). fastapi/httpx kurulu değilse atlanır."""
import pytest

fastapi = pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from datetime import datetime  # noqa: E402

from fastapi.testclient import TestClient  # noqa: E402

from app.api.deps import get_container  # noqa: E402
from app.container import build_container  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import FUAR, seed  # noqa: E402


@pytest.fixture
def api():
    c = build_container(now=datetime(2026, 11, 9, 10))
    data = seed(c)
    app.dependency_overrides[get_container] = lambda: c
    yield TestClient(app), c, data
    app.dependency_overrides.clear()


def login(client, email):
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "Demo12345!"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_unauthenticated_request_is_rejected(api):
    client, _, _ = api
    assert client.get("/api/v1/shifts/search").status_code == 401


def test_full_flow_over_http(api):
    client, c, data = api
    w = login(client, "calisan1@gigwork.local")
    b = login(client, "ik@etkinlikpro.local")
    shift_id = data["shifts"][0].id

    assert client.get(f"/api/v1/shifts/{shift_id}/eligibility", headers=w).json()["eligible"]
    a = client.post(f"/api/v1/shifts/{shift_id}/applications", headers=w).json()
    assert client.post(f"/api/v1/applications/{a['id']}/accept", headers=b).json()["status"] == "ACCEPTED"

    c.clock.set(datetime(2026, 11, 11, 9))
    p = {"lat": FUAR.lat, "lng": FUAR.lng, "accuracy_m": 8}
    assert client.post(f"/api/v1/assignments/{a['id']}/check-in", json=p, headers=w).status_code == 200
    c.clock.set(datetime(2026, 11, 11, 18))
    client.post(f"/api/v1/assignments/{a['id']}/check-out", json=p, headers=w)
    r = client.post(f"/api/v1/assignments/{a['id']}/approve-hours", json={}, headers=b)
    assert r.json()["status"] == "PAYMENT_RECORDED"
    assert client.get(f"/api/v1/assignments/{a['id']}/earnings", headers=b).json()["business_total"] == "2160.00"


def test_domain_errors_map_to_http_codes(api):
    client, _, data = api
    w = login(client, "calisan3@gigwork.local")     # karşılama becerisi yok
    r = client.post(f"/api/v1/shifts/{data['shifts'][0].id}/applications", headers=w)
    assert r.status_code == 422 and r.json()["code"] == "NOT_ELIGIBLE" and r.json()["details"]
    other = login(client, "ops@hizlidepo.local")
    r = client.get(f"/api/v1/shifts/{data['shifts'][0].id}/applications", headers=other)
    assert r.status_code == 403


def test_openapi_document_is_generated(api):
    client, _, _ = api
    spec = client.get("/openapi.json").json()
    assert spec["info"]["title"] == "GigWork API" and len(spec["paths"]) > 40
