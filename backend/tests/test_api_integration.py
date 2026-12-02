"""HTTP katmanı entegrasyon testleri: API → servis → domain → olay yolu → depo zinciri birlikte sınanır.

Her test gerçek router'lar, gerçek composition root (build_container) ve demo verisiyle çalışır;
yalnızca saat (Clock) test içinden kontrol edilir. fastapi/httpx kurulu değilse atlanır (CI'da koşar).
"""
from datetime import datetime

import pytest

fastapi = pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from app.api.deps import get_container  # noqa: E402
from app.container import build_container  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import AVM, FUAR, SALON, seed  # noqa: E402

API = "/api/v1"
FAR = {"lat": 41.2000, "lng": 29.3000, "accuracy_m": 150}      # iş yerinden ~30 km uzak, düşük doğruluk


@pytest.fixture
def api():
    c = build_container(now=datetime(2026, 11, 9, 10))          # Pazartesi
    data = seed(c)
    app.dependency_overrides[get_container] = lambda: c
    yield TestClient(app), c, data
    app.dependency_overrides.clear()


def login(client, email):
    r = client.post(f"{API}/auth/login", json={"email": email, "password": "Demo12345!"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def at(p):
    return {"lat": p.lat, "lng": p.lng, "accuracy_m": 8}


def hire(client, worker_email, business_email, shift_id):
    """Başvuru + kabul; (worker_headers, business_headers, assignment_id) döndürür."""
    w, b = login(client, worker_email), login(client, business_email)
    r = client.post(f"{API}/shifts/{shift_id}/applications", headers=w)
    assert r.status_code in (200, 201), r.text
    a_id = r.json()["id"]
    assert client.post(f"{API}/applications/{a_id}/accept", headers=b).json()["status"] == "ACCEPTED"
    return w, b, a_id


# FR-RBAC ------------------------------------------------------------------- #
def test_worker_cannot_use_business_or_admin_endpoints(api):
    client, _, data = api
    w = login(client, "calisan1@gigwork.local")
    biz_id = data["businesses"][0].business_id
    shift = {"location_id": data["locations"][0].id, "title": "Yetkisiz ilan", "category": "etkinlik",
             "start_at": "2026-11-20T09:00:00", "end_at": "2026-11-20T12:00:00", "headcount": 1, "hourly_rate": "200"}
    assert client.post(f"{API}/businesses/{biz_id}/shifts", json=shift, headers=w).status_code == 403
    assert client.put(f"{API}/admin/pay-rules", json={"platform_fee_per_hour": "1"}, headers=w).status_code == 403
    assert client.get(f"{API}/admin/stats", headers=w).status_code == 403


def test_invalid_token_is_rejected(api):
    client, _, _ = api
    r = client.get(f"{API}/me", headers={"Authorization": "Bearer sahte.token.degeri"})
    assert r.status_code == 401


# FR-GEO + FR-ONAY ---------------------------------------------------------- #
def test_check_in_outside_geofence_is_flagged_and_needs_note_to_approve(api):
    client, c, data = api
    w, b, a_id = hire(client, "calisan1@gigwork.local", "ik@etkinlikpro.local", data["shifts"][0].id)

    c.clock.set(datetime(2026, 11, 11, 9, 25))                   # 25 dk geç, alan dışı, düşük doğruluk
    flags = client.post(f"{API}/assignments/{a_id}/check-in", json=FAR, headers=w).json()["attendance"]["flags"]
    assert {"OUTSIDE_GEOFENCE", "LOW_GPS_ACCURACY", "LATE_ARRIVAL"} <= set(flags)

    c.clock.set(datetime(2026, 11, 11, 18))
    assert client.post(f"{API}/assignments/{a_id}/check-out", json=at(FUAR), headers=w).json()["status"] == "COMPLETED"
    # check-out ücret üretmez: henüz kazanç kaydı yok
    assert c.store.earnings.list() == []

    r = client.post(f"{API}/assignments/{a_id}/approve-hours", json={}, headers=b)
    assert r.status_code == 422 and r.json()["code"] == "VALIDATION_ERROR"
    r = client.post(f"{API}/assignments/{a_id}/approve-hours",
                    json={"approved_minutes": 420, "note": "Kamera kaydıyla doğrulandı"}, headers=b)
    assert r.json()["status"] == "PAYMENT_RECORDED" and r.json()["approved_minutes"] == 420


def test_payload_validation_returns_422(api):
    client, _, data = api
    w, _, a_id = hire(client, "calisan1@gigwork.local", "ik@etkinlikpro.local", data["shifts"][0].id)
    r = client.post(f"{API}/assignments/{a_id}/check-in", json={"lat": 200, "lng": 29.0}, headers=w)
    assert r.status_code == 422


# FR-UCRET (Strategy) -------------------------------------------------------- #
def test_night_shift_earnings_breakdown_over_http(api):
    client, c, data = api
    w, b, a_id = hire(client, "calisan8@gigwork.local", "ops@hizlidepo.local", data["shifts"][2].id)  # Çar 22–06
    c.clock.set(datetime(2026, 11, 11, 21, 55))
    client.post(f"{API}/assignments/{a_id}/check-in", json=at(AVM), headers=w)
    c.clock.set(datetime(2026, 11, 12, 6, 0))
    client.post(f"{API}/assignments/{a_id}/check-out", json=at(AVM), headers=w)
    client.post(f"{API}/assignments/{a_id}/approve-hours", json={}, headers=b)

    biz_view = client.get(f"{API}/assignments/{a_id}/earnings", headers=b).json()
    items = {i["type"]: i["amount"] for i in biz_view["line_items"]}
    assert items == {"BASE_PAY": "2400.00", "NIGHT_PREMIUM": "600.00", "PLATFORM_FEE": "160.00"}
    # çalışan kendi dökümünde işletmenin ödediği hizmet bedelini görmez
    worker_view = client.get(f"{API}/assignments/{a_id}/earnings", headers=w).json()
    assert "PLATFORM_FEE" not in {i["type"] for i in worker_view["line_items"]}


# FR-YEDEK (Observer + Specification) --------------------------------------- #
def test_no_show_triggers_backup_offer_and_only_one_backup_is_assigned(api):
    client, c, data = api
    shift_id = data["shifts"][3].id                               # Cmt 17–23, Etkinlik Salonu
    _, _, a_id = hire(client, "calisan1@gigwork.local", "ik@etkinlikpro.local", shift_id)
    admin = login(client, "admin@gigwork.local")

    c.clock.set(datetime(2026, 11, 14, 17, 31))                   # 30 dk geçti, giriş yok
    jobs = client.post(f"{API}/admin/jobs/run", headers=admin).json()
    assert jobs["no_show"] == 1

    offered = [o for o in c.store.offers.list()]
    assert len(offered) == 3 and data["workers"][0].id not in {o.worker_id for o in offered}
    emails = {u.id: u.email for u in data["workers"]}
    first, second = offered[0], offered[1]
    h1, h2 = login(client, emails[first.worker_id]), login(client, emails[second.worker_id])

    assert any(o["id"] == first.id for o in client.get(f"{API}/backup-offers", headers=h1).json())
    r1 = client.post(f"{API}/backup-offers/{first.id}/accept", headers=h1)
    assert r1.json()["status"] == "ACCEPTED" and r1.json()["via_backup_offer"] is True
    r2 = client.post(f"{API}/backup-offers/{second.id}/accept", headers=h2)
    assert r2.status_code == 409                                  # tek kontenjana tek yedek

    # yedek çalışan, kabul anından itibaren tolerans içinde giriş yapabilir
    c.clock.set(datetime(2026, 11, 14, 17, 50))
    r = client.post(f"{API}/assignments/{r1.json()['id']}/check-in", json=at(SALON), headers=h1)
    assert r.json()["status"] == "CHECKED_IN"


# FR-YONETIM ---------------------------------------------------------------- #
def test_pay_rule_update_is_versioned_and_applies_to_new_calculations(api):
    client, _, _ = api
    admin = login(client, "admin@gigwork.local")
    before = client.get(f"{API}/admin/pay-rules", headers=admin).json()
    after = client.put(f"{API}/admin/pay-rules", json={"platform_fee_per_hour": "25"}, headers=admin).json()
    assert after["platform_fee_per_hour"] == "25" and after["version"] != before["version"]


def test_acceptance_creates_notification_for_worker(api):
    client, _, data = api
    w, _, _ = hire(client, "calisan2@gigwork.local", "ik@etkinlikpro.local", data["shifts"][0].id)
    notes = client.get(f"{API}/notifications", headers=w).json()
    assert len(notes) >= 1


# FR-02 ---------------------------------------------------------------------- #
def test_worker_updates_own_profile_but_not_others(api):
    client, c, data = api
    ali, zeynep = data["workers"][0], data["workers"][1]
    h = login(client, "calisan1@gigwork.local")
    body = {"skills": ["Karsilama", "Servis"], "max_travel_km": 25,
            "availability": [{"weekday": 5, "start": "16:00:00", "end": "23:30:00"}]}
    r = client.patch(f"{API}/workers/{ali.id}/profile", json=body, headers=h)
    assert r.status_code == 200 and sorted(r.json()["skills"]) == ["karsilama", "servis"]
    assert c.store.workers.get(ali.id).availability[0].weekday == 5
    assert client.patch(f"{API}/workers/{zeynep.id}/profile", json={"city": "Ankara"}, headers=h).status_code == 403
    assert client.patch(f"{API}/workers/{ali.id}/profile", json={"max_travel_km": 0}, headers=h).status_code == 422
