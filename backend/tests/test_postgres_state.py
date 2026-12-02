"""Codec/transaction tests run offline; real PostgreSQL tests require a test DSN."""
import json
import os
import uuid
from datetime import datetime
from decimal import Decimal
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from app.container import build_container
from app.infrastructure.state_codec import dump_container, load_container
from app.infrastructure.postgres_state import PostgreSQLStateTransaction
from app.main import app
from app.seed import FUAR, seed, seed_history, seed_demo_timeline


def test_full_demo_roundtrip_preserves_every_repository_and_events():
    c = build_container(now=datetime(2026, 11, 9, 10))
    seed_demo_timeline(c, seed_history(c, seed(c)))
    payload = dump_container(c)
    restored = load_container(json.loads(json.dumps(payload)))
    assert dump_container(restored) == payload
    assert len(restored.store.payments) > 0
    assert len(restored.bus.log) > 0
    assert all(isinstance(p.worker_amount, Decimal) for p in restored.store.payments)
    assert all(a.status == c.store.assignments.get(a.id).status for a in restored.store.assignments)


def test_restored_observers_continue_without_replaying_history():
    c = build_container(now=datetime(2026, 11, 9, 10))
    d = seed(c)
    a = c.applications.apply(d['workers'][0], d['shifts'][0].id)
    c.applications.accept(d['businesses'][0], a.id)
    restored = load_container(dump_container(c))
    worker = restored.store.users.get(d['workers'][0].id)
    business = restored.store.users.get(d['businesses'][0].id)
    restored.clock.set(d['shifts'][0].start_at)
    restored.attendance.check_in(worker, a.id, FUAR, 5)
    restored.clock.set(d['shifts'][0].end_at)
    restored.attendance.check_out(worker, a.id, FUAR, 5)
    assert len(restored.store.payments) == 0
    restored.attendance.approve_hours(business, a.id, 420)
    again = load_container(dump_container(restored))
    assert len(again.store.payments) == 1
    assert again.bus.names()[-3:] == ['HoursApproved', 'EarningsCalculated', 'PaymentRecordCreated']


def test_unknown_snapshot_format_rejected():
    payload = dump_container(build_container())
    payload['format'] = 99
    with pytest.raises(ValueError):
        load_container(payload)


class FakeConnection:
    def __init__(self):
        self.calls = []

    def execute(self, sql, params):
        self.calls.append(('execute', sql, params))

    def commit(self):
        self.calls.append('commit')

    def rollback(self):
        self.calls.append('rollback')

    def close(self):
        self.calls.append('close')


def test_transaction_persists_before_commit():
    c = build_container()
    conn = FakeConnection()
    PostgreSQLStateTransaction(conn, c, None).finish(True)
    assert conn.calls[0][0] == 'execute'
    assert json.loads(conn.calls[0][2][0]) == dump_container(c)
    assert conn.calls[1:] == ['commit', 'close']


def test_transaction_rolls_back_failed_http():
    conn = FakeConnection()
    PostgreSQLStateTransaction(conn, build_container(), None).finish(False)
    assert conn.calls == ['rollback', 'close']


def test_observer_failure_aborts_transaction():
    conn = FakeConnection()
    c = build_container()
    tx = PostgreSQLStateTransaction(conn, c, None)
    c.bus.failures.append((None, 'test', 'error'))
    with pytest.raises(RuntimeError):
        tx.finish(True)
    assert conn.calls == ['rollback', 'close']


def test_readonly_transaction_does_not_update():
    c = build_container()
    conn = FakeConnection()
    PostgreSQLStateTransaction(conn, c, dump_container(c)).finish(True)
    assert conn.calls == ['commit', 'close']


@pytest.fixture
def postgres_dsn(monkeypatch):
    dsn = os.environ.get('GIGWORK_TEST_DATABASE_URL')
    if not dsn:
        pytest.skip('Set GIGWORK_TEST_DATABASE_URL to a dedicated PostgreSQL test database')
    psycopg = pytest.importorskip('psycopg')
    from pathlib import Path
    from psycopg import sql
    from psycopg.conninfo import make_conninfo
    schema = 'gigwork_test_' + uuid.uuid4().hex
    with psycopg.connect(dsn, autocommit=True) as conn:
        conn.execute(sql.SQL('CREATE SCHEMA {}').format(sql.Identifier(schema)))
    scoped = make_conninfo(dsn, options=f'-csearch_path={schema}')
    try:
        with psycopg.connect(scoped, autocommit=True) as conn:
            conn.execute((Path(__file__).resolve().parents[2] / 'db/runtime_schema.sql').read_text())
        monkeypatch.setenv('GIGWORK_DATABASE_URL', scoped)
        monkeypatch.setenv('GIGWORK_SEED', '0')
        yield scoped
    finally:
        with psycopg.connect(dsn, autocommit=True) as conn:
            conn.execute(sql.SQL('DROP SCHEMA {} CASCADE').format(sql.Identifier(schema)))


def worker(email):
    return {'email': email, 'password': 'Demo12345!', 'full_name': 'Test Person', 'city': 'Istanbul',
            'district': 'Kartal', 'home': {'lat': 40.9, 'lng': 29.2}}


def test_real_postgres_http_persists_across_clients(postgres_dsn):
    with TestClient(app) as client:
        assert client.get('/api/health').json()['storage'] == 'postgresql'
        r = client.post('/api/v1/auth/register/worker', json=worker('persist@example.com'))
        assert r.status_code == 201, r.text
        uid = r.json()['id']
    with TestClient(app) as client:
        r = client.post('/api/v1/auth/login', json={'email': 'persist@example.com', 'password': 'Demo12345!'})
        assert r.status_code == 200, r.text
        headers = {'Authorization': 'Bearer ' + r.json()['access_token']}
        assert client.patch(f'/api/v1/workers/{uid}/profile', headers=headers, json={'district': 'Kadikoy'}).status_code == 200
    with TestClient(app) as client:
        assert client.get('/api/v1/me', headers=headers).json()['profile']['district'] == 'Kadikoy'


def test_real_postgres_concurrent_duplicate_registration(postgres_dsn):
    def register(_):
        with TestClient(app) as client:
            return client.post('/api/v1/auth/register/worker', json=worker('race@example.com')).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = sorted(pool.map(register, range(2)))
    assert statuses == [201, 422]


def test_real_postgres_rollback_and_reopen(postgres_dsn):
    tx = PostgreSQLStateTransaction.open(postgres_dsn, build_container)
    d = seed(tx.container)
    email = d['workers'][0].email
    tx.finish(False)
    tx = PostgreSQLStateTransaction.open(postgres_dsn, build_container)
    try:
        assert tx.container.store.user_by_email(email) is None
    finally:
        tx.finish(False)


def test_http_transaction_boundary_with_fake_database(monkeypatch):
    # Verifies middleware and context propagation without claiming to test PostgreSQL.
    from app.api.deps import get_container
    from app.api.persistence import PostgreSQLStateTransaction as Adapter
    state = {'payload': None}

    class Tx:
        def __init__(self, factory):
            self.container = factory() if state['payload'] is None else load_container(state['payload'])

        def finish(self, success):
            if success:
                state['payload'] = dump_container(self.container)

    monkeypatch.setenv('GIGWORK_DATABASE_URL', 'fake-for-unit-test')
    monkeypatch.setenv('GIGWORK_SEED', '0')
    monkeypatch.setattr(Adapter, 'open', staticmethod(lambda dsn, factory: Tx(factory)))
    assert get_container().store.user_by_email('boundary@example.com') is None
    with TestClient(app) as client:
        response = client.post('/api/v1/auth/register/worker', json=worker('boundary@example.com'))
        assert response.status_code == 201, response.text
        uid = response.json()['id']
        login = client.post('/api/v1/auth/login', json={'email': 'boundary@example.com', 'password': 'Demo12345!'})
        assert login.status_code == 200, login.text
        headers = {'Authorization': 'Bearer ' + login.json()['access_token']}
        assert client.get('/api/v1/me', headers=headers).json()['id'] == uid
        original = state['payload']
        assert client.post('/api/v1/auth/register/worker', json=worker('boundary@example.com')).status_code == 422
        assert state['payload'] == original


def test_http_database_unavailable_is_not_memory_fallback(monkeypatch):
    from app.api.persistence import PostgreSQLStateTransaction as Adapter
    monkeypatch.setenv('GIGWORK_DATABASE_URL', 'fake-for-unit-test')

    def fail(*args):
        raise OSError('test-only database failure')

    monkeypatch.setattr(Adapter, 'open', staticmethod(fail))
    with TestClient(app) as client:
        response = client.get('/api/health')
        assert response.status_code == 503
        assert response.json()['code'] == 'DATABASE_UNAVAILABLE'
