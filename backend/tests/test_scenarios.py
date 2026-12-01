"""PDF §4 – temel kullanım senaryoları uçtan uca (servis katmanı üzerinden)."""
from datetime import datetime, time, timedelta
from decimal import Decimal

import pytest

from app.domain.enums import (
    AssignmentStatus,
    AttendanceFlag,
    OfferStatus,
    PaymentStatus,
    ShiftStatus,
)
from app.domain.errors import (
    AccessDenied,
    ConflictError,
    InvalidStateTransition,
    ValidationError,
)
from app.domain.geo import GeoPoint
from app.seed import FUAR, SALON
from tests.conftest import worker_by_name

NEAR_FUAR = GeoPoint(FUAR.lat + 0.0005, FUAR.lng)      # ~55 m
FAR_AWAY = GeoPoint(41.10, 29.10)


def shift_named(world, title):
    return next(s for s in world["shifts"] if s.title == title)


def accepted(world, worker_name, shift_title):
    c = world["c"]
    w = worker_by_name(world, worker_name)
    s = shift_named(world, shift_title)
    a = c.applications.apply(w, s.id)
    biz = next(b for b in world["businesses"] if b.business_id == s.business_id)
    c.applications.accept(biz, a.id)
    return w, s, a, biz


# --------------------------------------------------------------------------- #
def test_scenario1_personnel_need_five_attendants(world):
    """Etkinlik işletmesi Cumartesi 16–23 için 5 görevli ilanı açar, seçim yapar."""
    c, biz = world["c"], world["businesses"][0]
    salon = world["locations"][1]
    sat = datetime(2026, 11, 14)
    s = c.shifts.create_shift(biz, biz.business_id, location_id=salon.id, title="Gala görevlisi",
                              category="etkinlik", description="", start_at=sat.replace(hour=16),
                              end_at=sat.replace(hour=23), headcount=5, hourly_rate=Decimal("260"),
                              required_skills={"karsilama"}, publish=True)
    # karşılama becerisi olan 4 çalışan + 2 yeni çalışan
    names = ["Ali Yılmaz", "Zeynep Arslan", "Selin Aydın", "Emre Koç"]
    applicants = [worker_by_name(world, n) for n in names]
    for i in range(2):
        u = c.accounts.register_worker(email=f"yeni{i}@x.local", password="Sifre1234", full_name=f"Yeni {i}",
                                       phone="", city="İstanbul", district="Beşiktaş", home=SALON,
                                       skills={"karsilama"})
        applicants.append(u)
    assignments = [c.applications.apply(w, s.id) for w in applicants]
    rows = c.applications.list_applicants(biz, s.id)
    assert len(rows) == 6
    for a in assignments[:5]:
        c.applications.accept(biz, a.id)
    assert s.status == ShiftStatus.FULL
    assert assignments[5].status == AssignmentStatus.REJECTED          # otomatik ret
    assert c.applications.calendar(applicants[0], applicants[0].id)[-1]["title"] == "Gala görevlisi"
    assert any(n.type == "BASVURU_SONUCU" for n in c.notifications.inbox(applicants[5]))


def test_scenario2_and_5_location_checkin_approval_and_daily_payment(world):
    """Konumla giriş–çıkış → işletme onayı → kazanç → günlük ödeme kaydı."""
    c = world["c"]
    w, s, a, biz = accepted(world, "Ali Yılmaz", "Fuar görevlisi")   # Çar 09–18, 60 dk mola, 250 TL

    c.clock.set(datetime(2026, 11, 11, 8, 50))
    c.attendance.check_in(w, a.id, NEAR_FUAR)
    c.clock.set(datetime(2026, 11, 11, 18, 2))
    c.attendance.check_out(w, a.id, NEAR_FUAR)

    # Konum doğrulaması tek başına ücret onayı sayılmaz
    assert a.status == AssignmentStatus.COMPLETED
    assert "ShiftCompleted" in c.bus.names() and "EarningsCalculated" not in c.bus.names()
    assert c.store.payments.list() == []

    pending = c.attendance.pending_approvals(biz, biz.business_id)
    assert pending[0]["suggested_minutes"] == 480 and not pending[0]["needs_manual_review"]
    c.attendance.approve_hours(biz, a.id)

    chain = [n for n in c.bus.names() if n in ("ShiftCompleted", "HoursApproved", "EarningsCalculated", "PaymentRecordCreated")]
    assert chain == ["ShiftCompleted", "HoursApproved", "EarningsCalculated", "PaymentRecordCreated"]
    assert a.status == AssignmentStatus.PAYMENT_RECORDED

    pay = c.store.payments.list()[0]
    assert (pay.worker_amount, pay.service_fee, pay.status) == (Decimal("2000.00"), Decimal("160.00"), PaymentStatus.PENDING)
    br = c.payroll.earnings_breakdown(biz, a.id)
    assert br["business_total"] == "2160.00"
    assert "platform_fee" not in c.payroll.earnings_breakdown(w, a.id)

    c.payroll.run_daily_payout_simulation(s.start_at.date())
    dash = c.payroll.worker_dashboard(w, w.id)
    assert dash["daily_earnings"]["2026-11-11"] == "2000.00" and dash["total_paid"] == "2000.00"
    report = c.payroll.business_fee_report(biz, biz.business_id, s.start_at.date(), s.start_at.date())
    assert report["2026-11-11"] == {"labor_cost": "2000.00", "service_fee": "160.00", "total": "2160.00"}


def test_pay_chain_is_idempotent_on_redelivery(world):
    c = world["c"]
    w, s, a, biz = accepted(world, "Ali Yılmaz", "Fuar görevlisi")
    c.clock.set(datetime(2026, 11, 11, 9)); c.attendance.check_in(w, a.id, NEAR_FUAR)
    c.clock.set(datetime(2026, 11, 11, 18)); c.attendance.check_out(w, a.id, NEAR_FUAR)
    c.attendance.approve_hours(biz, a.id)
    event = c.bus.of_type(__import__("app.domain.events", fromlist=["HoursApproved"]).HoursApproved)[0]
    c.bus.publish(event)   # at-least-once teslimatta tekrar
    assert len(c.store.earnings.list()) == 1 and len(c.store.payments.list()) == 1


def test_scenario3_night_shift_end_to_end(world):
    c = world["c"]
    w, s, a, biz = accepted(world, "Deniz Kurt", "Mağaza sayımı")    # Çar 22 – Per 06, 300 TL
    c.clock.set(datetime(2026, 11, 11, 21, 55))
    loc = world["locations"][3].geofence.center
    c.attendance.check_in(w, a.id, loc)
    c.clock.set(datetime(2026, 11, 12, 6, 0))
    c.attendance.check_out(w, a.id, loc)
    c.attendance.approve_hours(biz, a.id)
    items = {i["type"]: i["amount"] for i in c.payroll.earnings_breakdown(biz, a.id)["line_items"]}
    assert items == {"BASE_PAY": "2400.00", "NIGHT_PREMIUM": "600.00", "PLATFORM_FEE": "160.00"}


def test_geofence_violation_requires_manual_review(world):
    c = world["c"]
    w, s, a, biz = accepted(world, "Ali Yılmaz", "Fuar görevlisi")
    c.clock.set(datetime(2026, 11, 11, 9, 25))
    c.attendance.check_in(w, a.id, FAR_AWAY, accuracy_m=150)
    assert {AttendanceFlag.OUTSIDE_GEOFENCE, AttendanceFlag.LOW_GPS_ACCURACY, AttendanceFlag.LATE_ARRIVAL} <= a.attendance.flags
    c.clock.set(datetime(2026, 11, 11, 17, 0))
    c.attendance.check_out(w, a.id, NEAR_FUAR)
    assert AttendanceFlag.EARLY_LEAVE in a.attendance.flags
    with pytest.raises(ValidationError):
        c.attendance.approve_hours(biz, a.id)            # açıklama olmadan onaylanamaz
    c.attendance.approve_hours(biz, a.id, 420, note="Kamera kaydı ile doğrulandı")
    assert a.approved_minutes == 420


def test_check_in_too_early_is_rejected(world):
    c = world["c"]
    w, s, a, _ = accepted(world, "Ali Yılmaz", "Fuar görevlisi")
    c.clock.set(datetime(2026, 11, 11, 8, 0))
    with pytest.raises(ValidationError):
        c.attendance.check_in(w, a.id, NEAR_FUAR)


def test_missing_check_out_is_closed_by_sweep_and_flagged(world):
    c = world["c"]
    w, s, a, _ = accepted(world, "Ali Yılmaz", "Fuar görevlisi")
    c.clock.set(datetime(2026, 11, 11, 9)); c.attendance.check_in(w, a.id, NEAR_FUAR)
    c.clock.set(datetime(2026, 11, 11, 19, 30))
    assert c.attendance.sweep()["missing_check_out"] == 1
    assert a.status == AssignmentStatus.COMPLETED and AttendanceFlag.MISSING_CHECK_OUT in a.attendance.flags


def test_dispute_flow_resolved_by_platform_admin(world):
    c, admin = world["c"], world["admin"]
    w, s, a, biz = accepted(world, "Ali Yılmaz", "Fuar görevlisi")
    c.clock.set(datetime(2026, 11, 11, 9)); c.attendance.check_in(w, a.id, NEAR_FUAR)
    c.clock.set(datetime(2026, 11, 11, 18)); c.attendance.check_out(w, a.id, NEAR_FUAR)
    c.attendance.dispute(biz, a.id, "Çalışan 1 saat erken ayrıldı")
    with pytest.raises(AccessDenied):
        c.attendance.resolve_dispute(biz, a.id, 420, "x")
    c.attendance.resolve_dispute(admin, a.id, 420, "Kayıtlar incelendi")
    assert c.store.payments.list()[0].worker_amount == Decimal("1750.00")


# --------------------------------------------------------------------------- #
def test_scenario4_no_show_backup_offer_single_assignment(world):
    c = world["c"]
    w, s, a, biz = accepted(world, "Ali Yılmaz", "Etkinlik karşılama")    # Cmt 17–23
    c.clock.set(datetime(2026, 11, 14, 17, 31))
    c.attendance.sweep()                                   # 30 dk geçti, giriş yok → gelmeme
    assert a.status == AssignmentStatus.NO_SHOW
    offers = c.store.offers.list()
    offered = {o.worker_id for o in offers}
    assert w.id not in offered                             # gelmeyen çalışana teklif gitmez
    assert worker_by_name(world, "Can Öztürk").id not in offered    # beceri uymuyor
    assert len(offers) == 3 and all(o.status == OfferStatus.PENDING for o in offers)

    first, second = offers[0], offers[1]
    u1, u2 = c.store.users.get(first.worker_id), c.store.users.get(second.worker_id)
    new_a = c.backups.accept_offer(u1, first.id)
    assert new_a.status == AssignmentStatus.ACCEPTED and new_a.via_backup_offer
    with pytest.raises(ConflictError):
        c.backups.accept_offer(u2, second.id)              # tek kontenjana tek çalışan
    assert sum(1 for x in c.store.assignments_of_shift(s.id) if x.occupies_slot) == 1
    assert {o.status for o in offers[1:]} == {OfferStatus.SUPERSEDED}


def test_backup_offers_expire_and_next_wave_is_sent(world):
    c = world["c"]
    w, s, a, biz = accepted(world, "Ali Yılmaz", "Etkinlik karşılama")
    for i in range(2):   # ikinci dalga için ek adaylar
        u = c.accounts.register_worker(email=f"yedek{i}@x.local", password="Sifre1234", full_name=f"Yedek {i}",
                                       phone="", city="İstanbul", district="", home=SALON, skills={"karsilama"})
        d = c.accounts.upload_document(u, doc_type="KIMLIK", file_ref="s3://k", expires_at=None)
        c.accounts.review_document(world["admin"], d.id, True)
    c.clock.set(datetime(2026, 11, 14, 17, 31)); c.attendance.sweep()
    first_wave = {o.id for o in c.store.offers.list()}
    c.clock.advance(minutes=16)
    assert c.backups.expire_offers() == 3
    second_wave = [o for o in c.store.offers.list() if o.id not in first_wave]
    assert second_wave and all(o.status == OfferStatus.PENDING for o in second_wave)
    late = c.store.offers.get(next(iter(first_wave)))
    with pytest.raises(ConflictError):
        c.backups.accept_offer(c.store.users.get(late.worker_id), late.id)


def test_backup_search_exhausted_notifies_business(world):
    c = world["c"]
    w, s, a, biz = accepted(world, "Deniz Kurt", "Mağaza sayımı")
    # sayım becerisi olan diğerleri: Elif, Burak → 1. dalga; bitince tükenir
    c.clock.set(datetime(2026, 11, 11, 22, 31)); c.attendance.sweep()
    c.clock.advance(minutes=16); c.backups.expire_offers()
    assert "BackupSearchExhausted" in c.bus.names()


def test_cancellation_reopens_slot(world):
    c = world["c"]
    w, s, a, biz = accepted(world, "Ali Yılmaz", "Etkinlik karşılama")
    for n in ("Zeynep Arslan", "Selin Aydın", "Emre Koç"):
        x = c.applications.apply(worker_by_name(world, n), s.id); c.applications.accept(biz, x.id)
    assert s.status == ShiftStatus.FULL
    c.applications.cancel_accepted(w, a.id)
    assert s.status == ShiftStatus.OPEN and a.status == AssignmentStatus.CANCELLED


# --------------------------------------------------------------------------- #
def test_business_data_is_isolated(world):
    c = world["c"]
    other_biz = world["businesses"][1]
    s = shift_named(world, "Fuar görevlisi")
    with pytest.raises(AccessDenied):
        c.applications.list_applicants(other_biz, s.id)
    with pytest.raises(AccessDenied):
        c.reports.business_report(other_biz, world["businesses"][0].business_id, s.start_at.date(), s.start_at.date())


def test_worker_cannot_approve_hours_or_create_shifts(world):
    c = world["c"]
    w, s, a, biz = accepted(world, "Ali Yılmaz", "Fuar görevlisi")
    with pytest.raises(AccessDenied):
        c.attendance.approve_hours(w, a.id, 480)
    with pytest.raises(AccessDenied):
        c.shifts.create_shift(w, biz.business_id, location_id="x", title="x", category="x", description="",
                              start_at=datetime(2026, 11, 20, 9), end_at=datetime(2026, 11, 20, 17),
                              headcount=1, hourly_rate=Decimal("100"))


def test_capacity_never_exceeded(world):
    c, biz = world["c"], world["businesses"][0]
    s = shift_named(world, "Etkinlik karşılama")     # 4 kişi
    names = ["Ali Yılmaz", "Zeynep Arslan", "Selin Aydın", "Emre Koç"]
    apps = [c.applications.apply(worker_by_name(world, n), s.id) for n in names]
    for x in apps[:4]:
        c.applications.accept(biz, x.id)
    extra = c.accounts.register_worker(email="extra@x.local", password="Sifre1234", full_name="Ek",
                                       phone="", city="İstanbul", district="", home=SALON, skills={"karsilama"})
    with pytest.raises(Exception):
        c.applications.apply(extra, s.id)
    assert c.store.occupied_slots(s.id) == 4


# --------------------------------------------------------------------------- #
def test_mutual_rating_only_after_completion(world):
    c = world["c"]
    w, s, a, biz = accepted(world, "Ali Yılmaz", "Fuar görevlisi")
    good_w = {"zamaninda_gelme": 5, "gorev_tamamlama": 4, "disiplin": 5}
    with pytest.raises(ValidationError):
        c.ratings.rate(biz, a.id, good_w)
    c.clock.set(datetime(2026, 11, 11, 9)); c.attendance.check_in(w, a.id, NEAR_FUAR)
    c.clock.set(datetime(2026, 11, 11, 18)); c.attendance.check_out(w, a.id, NEAR_FUAR)
    c.attendance.approve_hours(biz, a.id)
    c.ratings.rate(biz, a.id, good_w, "Çok iyi")
    c.ratings.rate(w, a.id, {"calisma_kosullari": 4, "ilan_dogrulugu": 5, "iletisim": 3})
    with pytest.raises(ValidationError):
        c.ratings.rate(biz, a.id, good_w)
    assert c.store.workers.get(w.id).rating == 5.0
    assert c.store.businesses.get(biz.business_id).rating == 4.0


def test_business_report_metrics(world):
    c = world["c"]
    w, s, a, biz = accepted(world, "Ali Yılmaz", "Fuar görevlisi")
    w2, _, a2, _ = accepted(world, "Selin Aydın", "Fuar görevlisi")
    c.clock.set(datetime(2026, 11, 11, 9)); c.attendance.check_in(w, a.id, NEAR_FUAR)
    c.clock.set(datetime(2026, 11, 11, 9, 31)); c.attendance.sweep()          # Selin gelmedi
    c.clock.set(datetime(2026, 11, 11, 18)); c.attendance.check_out(w, a.id, NEAR_FUAR)
    c.attendance.approve_hours(biz, a.id)
    r = c.reports.business_report(biz, biz.business_id, s.start_at.date(), s.start_at.date())
    assert r["no_show"] == 1 and r["approved_hours"] == 8.0
    assert r["labor_cost"] == "2000.00" and r["service_fee"] == "160.00"
    assert 0 < r["fill_rate"] < 1
    stats = c.reports.platform_stats(world["admin"])
    assert stats["platform_revenue"] == "160.00" and stats["event_failures"] == 0


def test_audit_log_records_events(world):
    c = world["c"]
    log = c.admin.audit_log(world["admin"], limit=5)
    assert log and all("name" in e for e in log)
    with pytest.raises(AccessDenied):
        c.admin.audit_log(world["businesses"][0])


def test_pay_rule_update_is_versioned(world):
    c, admin = world["c"], world["admin"]
    old = c.calculator.cfg.version
    cfg = c.admin.update_pay_rules(admin, platform_fee_per_hour=25)
    assert cfg.platform_fee_per_hour == Decimal("25") and cfg.version != old


def test_shift_edit_notifies_applicants_and_respects_state(world):
    c = world["c"]
    w = worker_by_name(world, "Ali Yılmaz")
    s = shift_named(world, "Fuar görevlisi"); biz = world["businesses"][0]
    c.applications.apply(w, s.id)
    c.shifts.edit(biz, s.id, hourly_rate=Decimal("275"))
    assert any(n.type == "DEGISIKLIK" for n in c.notifications.inbox(w))
    with pytest.raises(ValidationError):
        c.shifts.edit(biz, s.id, end_at=s.start_at - timedelta(hours=1))
    assert s.end_at > s.start_at


def test_search_filters_and_estimate(world):
    from app.application.shift_service import SearchFilters
    c = world["c"]
    rows = c.shifts.search(SearchFilters(city="İstanbul", category="etkinlik", min_hourly_rate=Decimal("255")))
    assert [r["title"] for r in rows] == ["Etkinlik karşılama"]
    near = c.shifts.search(SearchFilters(near=SALON, radius_km=5, sort="distance"))
    assert near[0]["title"] == "Etkinlik karşılama"
    night = c.shifts.search(SearchFilters(start_after=time(21)))
    assert [r["title"] for r in night] == ["Mağaza sayımı"]
    d = c.shifts.detail(shift_named(world, "Fuar görevlisi").id)
    assert d["estimated_earning"] == 2000.0 and d["required_documents"] == ["KIMLIK"]


def test_document_review_and_expiry_scan(world):
    from datetime import date
    c, admin = world["c"], world["admin"]
    w = worker_by_name(world, "Ali Yılmaz")
    d = c.accounts.upload_document(w, doc_type="hijyen_belgesi", file_ref="s3://x", expires_at=date(2026, 11, 20))
    with pytest.raises(AccessDenied):
        c.accounts.review_document(w, d.id, True)
    c.accounts.review_document(admin, d.id, True)
    assert d in c.accounts.scan_expiring_documents(14)
    with pytest.raises(ValidationError):
        c.accounts.upload_document(w, doc_type="x", file_ref="y", expires_at=date(2026, 1, 1))


def test_cannot_create_shift_until_business_approved(world):
    c = world["c"]
    u = c.accounts.register_business(email="new@biz.local", password="Sifre1234", full_name="N", phone="",
                                     business_name="Yeni", sector="Perakende")
    with pytest.raises(ValidationError):
        c.shifts.create_shift(u, u.business_id, location_id="x", title="x", category="x", description="",
                              start_at=datetime(2026, 11, 20, 9), end_at=datetime(2026, 11, 20, 17),
                              headcount=1, hourly_rate=Decimal("100"))


def test_payment_status_transitions(world):
    c = world["c"]
    w, s, a, biz = accepted(world, "Ali Yılmaz", "Fuar görevlisi")
    c.clock.set(datetime(2026, 11, 11, 9)); c.attendance.check_in(w, a.id, NEAR_FUAR)
    c.clock.set(datetime(2026, 11, 11, 18)); c.attendance.check_out(w, a.id, NEAR_FUAR)
    c.attendance.approve_hours(biz, a.id)
    p = c.store.payments.list()[0]
    with pytest.raises(InvalidStateTransition):
        c.payroll.update_payment_status(world["admin"], p.id, PaymentStatus.PAID)   # PENDING → PAID atlanamaz
    c.payroll.update_payment_status(world["admin"], p.id, PaymentStatus.PROCESSING)
    c.payroll.update_payment_status(world["admin"], p.id, PaymentStatus.PAID)
    assert [h[0] for h in p.status_history] == ["PENDING", "PROCESSING", "PAID"]


def test_concurrent_backup_acceptance_assigns_exactly_one_worker(world):
    """Eşzamanlı kabul denemelerinde (thread) yalnızca bir çalışan atanır."""
    import threading
    c = world["c"]
    w, s, a, biz = accepted(world, "Ali Yılmaz", "Etkinlik karşılama")
    c.clock.set(datetime(2026, 11, 14, 17, 31)); c.attendance.sweep()
    offers = c.store.offers.list()
    results, barrier = [], threading.Barrier(len(offers))

    def try_accept(o):
        barrier.wait()
        try:
            c.backups.accept_offer(c.store.users.get(o.worker_id), o.id); results.append("ok")
        except ConflictError:
            results.append("conflict")

    threads = [threading.Thread(target=try_accept, args=(o,)) for o in offers]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert results.count("ok") == 1 and results.count("conflict") == len(offers) - 1
    assert c.store.occupied_slots(s.id) == 1


def test_backup_worker_assigned_after_start_is_not_marked_no_show_immediately(world):
    """Vardiya başladıktan sonra yedek olarak atanan çalışanın gelmeme süresi atanma anından başlar."""
    c = world["c"]
    w, s, a, biz = accepted(world, "Ali Yılmaz", "Etkinlik karşılama")
    c.clock.set(datetime(2026, 11, 14, 17, 31)); c.attendance.sweep()
    offer = c.store.offers.list()[0]
    backup = c.backups.accept_offer(c.store.users.get(offer.worker_id), offer.id)
    c.clock.set(datetime(2026, 11, 14, 17, 36)); c.attendance.sweep()
    assert backup.status == AssignmentStatus.ACCEPTED
    c.clock.set(datetime(2026, 11, 14, 17, 38))   # atanmadan 7 dk sonra → geç sayılmaz
    c.attendance.check_in(c.store.users.get(offer.worker_id), backup.id, SALON)
    assert AttendanceFlag.LATE_ARRIVAL not in backup.attendance.flags
