"""Uç durumlar ve sağlamlık: kod incelemesinde bulunan hataların regresyon testleri."""
import threading
from datetime import date, datetime, timedelta
from decimal import Decimal

import pytest

from app.domain.enums import AssignmentStatus, ShiftStatus
from app.domain.errors import AccessDenied, ValidationError
from app.domain.events import ApplicationAccepted, AssignmentCancelled
from tests.conftest import worker_by_name
from tests.test_scenarios import NEAR_FUAR, accepted, shift_named


def _lock_free_from_other_thread(store) -> bool:
    """Başka bir iş parçacığı Store.lock'u alabiliyor mu? (Olay kilit içinde yayımlanırsa alamaz.)"""
    result = {}

    def probe():
        ok = store.lock.acquire(timeout=0.2)
        if ok:
            store.lock.release()
        result["ok"] = ok

    t = threading.Thread(target=probe)
    t.start(); t.join()
    return result["ok"]


def test_events_are_published_outside_store_lock(world):
    """Kilitlenme (deadlock) önlemi: olay işleyicileri çalışırken Store.lock serbest olmalı."""
    c = world["c"]
    seen = []
    c.bus.subscribe(ApplicationAccepted, lambda e: seen.append(_lock_free_from_other_thread(c.store)))
    c.bus.subscribe(AssignmentCancelled, lambda e: seen.append(_lock_free_from_other_thread(c.store)))
    w, s, a, biz = accepted(world, "Ali Yılmaz", "Fuar görevlisi")
    c.shifts.cancel(biz, s.id)
    assert seen == [True, True]


def test_suggested_minutes_deducts_break_proportionally(world):
    c = world["c"]
    w, s, a, biz = accepted(world, "Ali Yılmaz", "Fuar görevlisi")     # 09–18, 60 dk mola
    c.clock.set(datetime(2026, 11, 11, 9, 0)); c.attendance.check_in(w, a.id, NEAR_FUAR)
    c.clock.set(datetime(2026, 11, 11, 13, 30)); c.attendance.check_out(w, a.id, NEAR_FUAR)
    # 270 dk çalışıldı; molanın 270/540 = yarısı (30 dk) düşülür
    assert c.attendance.suggested_minutes(a, s) == 240


def test_full_shift_suggestion_still_deducts_whole_break(world):
    c = world["c"]
    w, s, a, biz = accepted(world, "Ali Yılmaz", "Fuar görevlisi")
    c.clock.set(datetime(2026, 11, 11, 9, 0)); c.attendance.check_in(w, a.id, NEAR_FUAR)
    c.clock.set(datetime(2026, 11, 11, 18, 0)); c.attendance.check_out(w, a.id, NEAR_FUAR)
    assert c.attendance.suggested_minutes(a, s) == 480


def test_business_cannot_mark_late_assigned_backup_as_no_show_immediately(world):
    c = world["c"]
    w, s, a, biz = accepted(world, "Ali Yılmaz", "Etkinlik karşılama")   # Cmt 17–23
    c.clock.set(datetime(2026, 11, 14, 17, 31)); c.attendance.sweep()
    offer = c.store.offers.list()[0]
    backup = c.backups.accept_offer(c.store.users.get(offer.worker_id), offer.id)
    c.clock.set(datetime(2026, 11, 14, 17, 35))
    with pytest.raises(ValidationError):
        c.attendance.mark_no_show(biz, backup.id)          # kabulden yalnızca 4 dk sonra
    c.clock.set(datetime(2026, 11, 14, 17, 45))
    assert c.attendance.mark_no_show(biz, backup.id).status == AssignmentStatus.NO_SHOW


def test_expired_offers_are_not_listed_even_before_sweep(world):
    c = world["c"]
    w, s, a, biz = accepted(world, "Ali Yılmaz", "Etkinlik karşılama")
    c.clock.set(datetime(2026, 11, 14, 17, 31)); c.attendance.sweep()
    offer = c.store.offers.list()[0]
    candidate = c.store.users.get(offer.worker_id)
    assert c.backups.my_offers(candidate)
    c.clock.advance(minutes=16)                             # expire_offers henüz çalışmadı
    assert c.backups.my_offers(candidate) == []


def test_reducing_headcount_to_accepted_count_fills_shift(world):
    c = world["c"]
    s = shift_named(world, "Etkinlik karşılama")             # 4 kişilik
    w, _, a, biz = accepted(world, "Ali Yılmaz", "Etkinlik karşılama")
    waiting = c.applications.apply(worker_by_name(world, "Zeynep Arslan"), s.id)
    c.shifts.edit(biz, s.id, headcount=1)
    assert s.status == ShiftStatus.FULL and waiting.status == AssignmentStatus.REJECTED


def test_edit_normalises_values_and_rejects_past_start(world):
    c = world["c"]
    s = shift_named(world, "Etkinlik karşılama")
    biz = next(b for b in world["businesses"] if b.business_id == s.business_id)
    c.shifts.edit(biz, s.id, required_skills={"KARSILAMA", "Iletisim"}, category="  Etkinlik ")
    assert s.required_skills == {"karsilama", "iletisim"} and s.category == "etkinlik"
    with pytest.raises(ValidationError):
        c.shifts.edit(biz, s.id, start_at=c.clock.now() - timedelta(hours=1),
                      end_at=c.clock.now() + timedelta(hours=3))


def test_moving_start_earlier_pulls_application_deadline(world):
    c = world["c"]
    s = shift_named(world, "Etkinlik karşılama")              # Cmt 17:00, son başvuru = başlangıç
    biz = next(b for b in world["businesses"] if b.business_id == s.business_id)
    new_start = s.start_at - timedelta(days=1)
    c.shifts.edit(biz, s.id, start_at=new_start, end_at=new_start + timedelta(hours=6))
    assert s.application_deadline == new_start


def test_draft_shift_is_visible_only_to_owner(world):
    c = world["c"]
    etk = world["businesses"][0]
    draft = c.shifts.create_shift(etk, etk.business_id, location_id=world["locations"][1].id, title="Taslak ilan",
                                  category="etkinlik", description="", start_at=datetime(2026, 11, 20, 9),
                                  end_at=datetime(2026, 11, 20, 13), headcount=2, hourly_rate=Decimal("250"))
    assert c.shifts.detail(draft.id, etk)["status"] == "DRAFT"
    with pytest.raises(AccessDenied):
        c.shifts.detail(draft.id, worker_by_name(world, "Ali Yılmaz"))
    with pytest.raises(AccessDenied):
        c.shifts.detail(draft.id, world["businesses"][1])


def test_document_expiry_notice_is_sent_once(world):
    c, admin = world["c"], world["admin"]
    w = worker_by_name(world, "Ali Yılmaz")
    d = c.accounts.upload_document(w, doc_type="HIJYEN", file_ref="x.pdf", expires_at=date(2026, 11, 15))
    c.accounts.review_document(admin, d.id, approve=True)
    assert d in c.accounts.scan_expiring_documents()
    assert d not in c.accounts.scan_expiring_documents()     # demo saati ilerledikçe tekrar bildirim yok


def test_profile_update_is_validated_and_normalised(world):
    c = world["c"]
    w = worker_by_name(world, "Ali Yılmaz")
    p = c.accounts.update_worker_profile(w, w.id, skills={" Karsilama ", "SERVIS"})
    assert p.skills == {"karsilama", "servis"}
    with pytest.raises(ValidationError):
        c.accounts.update_worker_profile(w, w.id, max_travel_km=0)
    with pytest.raises(ValidationError):
        c.accounts.update_worker_profile(w, w.id, role="PLATFORM_ADMIN")
    with pytest.raises(AccessDenied):
        c.accounts.update_worker_profile(worker_by_name(world, "Zeynep Arslan"), w.id, city="Ankara")


def test_check_in_after_shift_end_is_rejected(world):
    c = world["c"]
    w, s, a, _ = accepted(world, "Ali Yılmaz", "Fuar görevlisi")
    c.clock.set(s.end_at + timedelta(minutes=1))
    with pytest.raises(ValidationError):
        c.attendance.check_in(w, a.id, NEAR_FUAR)



def test_shift_reminder_is_sent_once_two_hours_before(world):
    from app.container import run_scheduled_jobs
    c = world["c"]
    w, s, a, _ = accepted(world, "Ali Yılmaz", "Fuar görevlisi")          # Çar 09:00
    c.clock.set(datetime(2026, 11, 11, 6, 30))
    assert c.shifts.send_shift_reminders() == 0                          # 2,5 saat var
    c.clock.set(datetime(2026, 11, 11, 7, 15))
    assert run_scheduled_jobs(c)["reminders"] == 1
    assert run_scheduled_jobs(c)["reminders"] == 0                       # ikinci kez gönderilmez
    notes = c.store.notifications.list(lambda n: n.user_id == w.id and n.type == "HATIRLATMA")
    assert len(notes) == 1
