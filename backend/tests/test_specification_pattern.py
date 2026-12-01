"""Specification deseni – çalışanın vardiyaya uygunluğu (Modül D, E)."""
from datetime import date, datetime, time, timedelta
from decimal import Decimal

import pytest

from app.domain.entities import AvailabilityWindow
from app.domain.errors import EligibilityError
from app.domain.specifications import (
    HasRequiredSkills,
    HasValidRequiredDocuments,
    NoScheduleConflict,
    application_eligibility,
)
from tests.conftest import worker_by_name


def shift_named(world, title):
    return next(s for s in world["shifts"] if s.title == title)


def test_eligible_worker_can_apply(world):
    c, ali = world["c"], worker_by_name(world, "Ali Yılmaz")
    a = c.applications.apply(ali, shift_named(world, "Fuar görevlisi").id)
    assert a.status.value == "APPLIED"


def test_missing_skill_is_reported(world):
    c, can = world["c"], worker_by_name(world, "Can Öztürk")
    with pytest.raises(EligibilityError) as e:
        c.applications.apply(can, shift_named(world, "Fuar görevlisi").id)
    assert any("Eksik beceri" in r for r in e.value.details)


def test_missing_document_blocks_application(world):
    c, biz = world["c"], world["businesses"][1]
    depo = world["locations"][2]
    s = c.shifts.create_shift(biz, biz.business_id, location_id=depo.id, title="Forklift operatörü",
                              category="depo", description="", start_at=datetime(2026, 11, 12, 8),
                              end_at=datetime(2026, 11, 12, 16), headcount=1, hourly_rate=Decimal("280"),
                              required_skills={"paketleme"}, required_documents={"FORKLIFT_EHLIYETI"}, publish=True)
    elif_ = worker_by_name(world, "Elif Şahin")      # forklift belgesi yok
    res = c.applications.check_eligibility(elif_, s.id)
    assert not res and any("FORKLIFT_EHLIYETI" in r for r in res.reasons)
    assert c.applications.check_eligibility(worker_by_name(world, "Can Öztürk"), s.id)


def test_document_expiring_before_shift_is_not_valid(world):
    c = world["c"]
    can = worker_by_name(world, "Can Öztürk")
    doc = next(d for d in c.store.documents.list() if d.worker_id == can.id and d.doc_type == "FORKLIFT_EHLIYETI")
    doc.expires_at = date(2026, 11, 10)
    ctx = c.applications.build_context(can.id, shift_named(world, "Depo paketleme").id)
    ctx.shift.required_documents = {"FORKLIFT_EHLIYETI"}
    assert not HasValidRequiredDocuments().is_satisfied_by(ctx)


def test_schedule_conflict_is_detected(world):
    c = world["c"]
    elif_ = worker_by_name(world, "Elif Şahin")
    depo = shift_named(world, "Depo paketleme")              # Çarşamba 08–16
    a = c.applications.apply(elif_, depo.id)
    c.applications.accept(world["businesses"][1], a.id)
    biz = world["businesses"][1]
    other = c.shifts.create_shift(biz, biz.business_id, location_id=world["locations"][2].id, title="Öğle paketleme",
                                  category="depo", description="", start_at=datetime(2026, 11, 11, 12),
                                  end_at=datetime(2026, 11, 11, 18), headcount=2, hourly_rate=Decimal("220"),
                                  required_skills={"paketleme"}, publish=True)
    res = c.applications.check_eligibility(elif_, other.id)
    assert not res and any("çakışma" in r for r in res.reasons)


def test_all_reasons_are_collected(world):
    c, deniz = world["c"], worker_by_name(world, "Deniz Kurt")
    c.store.workers.get(deniz.id).availability = [AvailabilityWindow(0, time(9), time(17))]
    res = c.applications.check_eligibility(deniz, shift_named(world, "Fuar görevlisi").id)
    assert len(res.reasons) == 2  # beceri + müsaitlik


def test_deadline_passed(world):
    c, ali = world["c"], worker_by_name(world, "Ali Yılmaz")
    s = shift_named(world, "Fuar görevlisi")
    c.clock.set(s.application_deadline + timedelta(minutes=1))
    assert not c.applications.check_eligibility(ali, s.id)


def test_overnight_availability_window():
    w = AvailabilityWindow(2, time(21), time(7))
    assert w.covers(datetime(2026, 11, 11, 22), datetime(2026, 11, 12, 6))
    assert not w.covers(datetime(2026, 11, 11, 20), datetime(2026, 11, 12, 6))


def test_specifications_compose_with_operators(world):
    c, ali = world["c"], worker_by_name(world, "Ali Yılmaz")
    ctx = c.applications.build_context(ali.id, shift_named(world, "Depo paketleme").id)
    assert not HasRequiredSkills().is_satisfied_by(ctx)
    assert (HasRequiredSkills() | NoScheduleConflict()).is_satisfied_by(ctx)
    assert (~HasRequiredSkills()).is_satisfied_by(ctx)
    assert not application_eligibility().is_satisfied_by(ctx)
