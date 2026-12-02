"""1 Aralık sürüm denetimi regresyon testleri."""
from datetime import datetime, timedelta
import pytest
from fastapi.testclient import TestClient
from app.api.deps import get_container
from app.container import build_container
from app.main import app
from app.security import create_token, decode_token, InvalidToken
from app.seed import seed
from app.domain.entities import Assignment


@pytest.fixture(scope='module')
def release():
    c = build_container(now=datetime(2026, 11, 9, 10))
    data = seed(c)
    app.dependency_overrides[get_container] = lambda: c
    client = TestClient(app)
    def auth(email):
            r = client.post('/api/v1/auth/login', json={'email': email, 'password': 'Demo12345!'})
            assert r.status_code == 200
            return {'Authorization': 'Bearer ' + r.json()['access_token']}
    yield client, c, data, auth('calisan1@gigwork.local'), auth('ik@etkinlikpro.local'), auth('admin@gigwork.local')
    app.dependency_overrides.clear()


@pytest.mark.parametrize('query', ['lat=999&lng=29', 'lat=41', 'radius_km=10', 'lat=41&lng=29&radius_km=-1'])
def test_bad_search_coordinates(release, query):
    client, _, _, worker, _, _ = release
    assert client.get('/api/v1/shifts/search?' + query, headers=worker).status_code == 422


def test_invalid_status_is_422(release):
    client, _, data, _, _, admin = release
    assert client.post(f'/api/v1/admin/users/{data["workers"][0].id}/status', headers=admin, json={'status': 'INVALID'}).status_code == 422
    assert client.post('/api/v1/admin/payments/nonexistent/status', headers=admin, json={'status': 'INVALID'}).status_code == 422


def test_business_history_is_tenant_scoped(release):
    client, c, data, _, business, _ = release
    worker = data['workers'][0]
    shifts = c.store.shifts.list()
    own = next(s for s in shifts if s.business_id == data['businesses'][0].business_id)
    foreign = next(s for s in shifts if s.business_id != own.business_id)
    a = c.store.assignments.add(Assignment(own.id, worker.id, c.clock.now()))
    b = c.store.assignments.add(Assignment(foreign.id, worker.id, c.clock.now()))
    result = client.get(f'/api/v1/workers/{worker.id}/history', headers=business)
    assert result.status_code == 200
    ids = {r['assignment_id'] for r in result.json()}
    assert a.id in ids and b.id not in ids


def test_patch_deadline_rejected_without_mutating_shift(release):
    client, _, data, _, business, _ = release
    shift = data['shifts'][0]
    before = shift.application_deadline
    r = client.patch(f'/api/v1/shifts/{shift.id}', headers=business,
                     json={'application_deadline': (shift.start_at + timedelta(hours=1)).isoformat()})
    assert r.status_code == 422, r.text
    assert shift.application_deadline == before


def test_aware_dates_normalized(release):
    client, _, data, _, business, _ = release
    payload = {'location_id': data['locations'][0].id, 'title': 'Saat dilimi testi', 'category': 'etkinlik',
               'start_at': '2026-11-25T06:00:00Z', 'end_at': '2026-11-25T09:00:00Z', 'headcount': 1, 'hourly_rate': '250'}
    r = client.post(f'/api/v1/businesses/{data["businesses"][0].business_id}/shifts', headers=business, json=payload)
    assert r.status_code == 201, r.text
    assert r.json()['start_at'] == '2026-11-25T09:00:00'


def test_demo_mutations_disabled_by_default(release, monkeypatch):
    client, _, _, _, _, _ = release
    monkeypatch.delenv('GIGWORK_DEMO', raising=False)
    assert client.get('/api/v1/demo/status').json()['enabled'] is False
    assert client.post('/api/v1/demo/clock', json={'advance_minutes': 10}).status_code == 404
    assert client.post('/api/v1/demo/reset').status_code == 404


def test_demo_mutations_block_non_loopback(release, monkeypatch):
    client, _, _, _, _, _ = release
    monkeypatch.setenv('GIGWORK_DEMO', '1')
    assert client.post('/api/v1/demo/reset').status_code == 404


def test_token_expiry_boundary():
    token = create_token('user', 'WORKER', ttl=10, now=100)
    with pytest.raises(InvalidToken):
        decode_token(token, now=110)
