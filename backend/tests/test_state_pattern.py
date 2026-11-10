"""State deseni – vardiya ve başvuru yaşam döngüsü."""
from datetime import datetime
from decimal import Decimal

import pytest

from app.domain.entities import Assignment, Shift
from app.domain.enums import AssignmentStatus, ShiftStatus
from app.domain.errors import InvalidStateTransition

T = datetime(2026, 11, 11, 9)


def new_assignment():
    return Assignment("s1", "w1", T)


def test_assignment_happy_path_follows_pdf_lifecycle():
    a = new_assignment()
    a.accept(T); a.check_in(T); a.check_out(T)
    a.approve_hours(480, "biz", T); a.record_payment(T)
    assert a.status == AssignmentStatus.PAYMENT_RECORDED
    assert [h[0] for h in a.history] == ["ACCEPTED", "CHECKED_IN", "COMPLETED", "HOURS_APPROVED", "PAYMENT_RECORDED"]
    assert a.is_terminal


@pytest.mark.parametrize("action", [
    lambda a: a.check_in(T),
    lambda a: a.check_out(T),
    lambda a: a.approve_hours(60, "x", T),
    lambda a: a.record_payment(T),
    lambda a: a.mark_no_show(T),
])
def test_illegal_transitions_from_applied(action):
    with pytest.raises(InvalidStateTransition):
        action(new_assignment())


def test_payment_cannot_be_recorded_before_hours_approval():
    a = new_assignment(); a.accept(T); a.check_in(T); a.check_out(T)
    with pytest.raises(InvalidStateTransition):
        a.record_payment(T)


def test_dispute_then_resolution_leads_to_hours_approved():
    a = new_assignment(); a.accept(T); a.check_in(T); a.check_out(T)
    a.dispute(T, "çıkış saati hatalı")
    assert a.status == AssignmentStatus.DISPUTED
    a.resolve_dispute(450, "admin", T)
    assert a.status == AssignmentStatus.HOURS_APPROVED and a.approved_minutes == 450


def test_no_show_is_terminal_and_frees_slot():
    a = new_assignment(); a.accept(T)
    assert a.occupies_slot
    a.mark_no_show(T)
    assert not a.occupies_slot and a.is_terminal
    with pytest.raises(InvalidStateTransition):
        a.check_in(T)


def test_restore_state_from_database_value():
    a = new_assignment()
    a.restore_state(AssignmentStatus.CHECKED_IN)
    a.check_out(T)
    assert a.status == AssignmentStatus.COMPLETED


def make_shift():
    return Shift("b", "l", "Depo", "depo", "", datetime(2026, 11, 11, 8), datetime(2026, 11, 11, 16), 2, Decimal("220"))


def test_shift_lifecycle_and_guards():
    s = make_shift()
    assert s.status == ShiftStatus.DRAFT and not s.accepts_applications
    s.publish(); assert s.accepts_applications
    s.mark_full(); assert not s.accepts_applications
    s.reopen(); s.mark_full(); s.start(); s.complete()
    assert s.status == ShiftStatus.COMPLETED
    with pytest.raises(InvalidStateTransition):
        s.cancel()


def test_full_shift_cannot_be_edited():
    s = make_shift(); s.publish(); s.mark_full()
    with pytest.raises(InvalidStateTransition):
        s.ensure_editable()


@pytest.mark.parametrize("kwargs", [
    {"end_at": datetime(2026, 11, 11, 7)},
    {"headcount": 0},
    {"hourly_rate": Decimal("0")},
    {"break_minutes": 600},
])
def test_shift_invariants(kwargs):
    base = dict(business_id="b", location_id="l", title="x", category="c", description="",
                start_at=datetime(2026, 11, 11, 8), end_at=datetime(2026, 11, 11, 16), headcount=1,
                hourly_rate=Decimal("100"))
    base.update(kwargs)
    with pytest.raises(ValueError):
        Shift(**base)
