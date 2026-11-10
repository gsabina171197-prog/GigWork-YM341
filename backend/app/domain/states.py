"""State design pattern for shift and assignment (application) life cycles (Modül F).

Every state is a class that only implements the transitions that are legal
from that state. Any other call falls back to the base class and raises
``InvalidStateTransition``. The context objects (``Shift`` / ``Assignment``)
delegate to their current state object, so the life-cycle rules live in one
place and cannot be bypassed by setting a status field directly.

Assignment happy path (PDF §3-F):
    APPLIED → ACCEPTED → CHECKED_IN → COMPLETED → HOURS_APPROVED → PAYMENT_RECORDED
Alternative paths: REJECTED, WITHDRAWN, CANCELLED, NO_SHOW, DISPUTED → HOURS_APPROVED
"""
from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from .enums import AssignmentStatus, ShiftStatus
from .errors import InvalidStateTransition

if TYPE_CHECKING:  # pragma: no cover
    from .entities import Assignment, Shift


# --------------------------------------------------------------------------- #
# Assignment states
# --------------------------------------------------------------------------- #
class AssignmentState:
    status: ClassVar[AssignmentStatus]
    terminal: ClassVar[bool] = False

    def _deny(self, action: str) -> None:
        raise InvalidStateTransition(
            f"'{self.status.value}' durumundaki başvuru için '{action}' işlemi yapılamaz"
        )

    def accept(self, ctx: "Assignment") -> None:
        self._deny("accept")

    def reject(self, ctx: "Assignment") -> None:
        self._deny("reject")

    def withdraw(self, ctx: "Assignment") -> None:
        self._deny("withdraw")

    def cancel(self, ctx: "Assignment") -> None:
        self._deny("cancel")

    def check_in(self, ctx: "Assignment") -> None:
        self._deny("check_in")

    def check_out(self, ctx: "Assignment") -> None:
        self._deny("check_out")

    def mark_no_show(self, ctx: "Assignment") -> None:
        self._deny("mark_no_show")

    def approve_hours(self, ctx: "Assignment") -> None:
        self._deny("approve_hours")

    def dispute(self, ctx: "Assignment") -> None:
        self._deny("dispute")

    def resolve_dispute(self, ctx: "Assignment") -> None:
        self._deny("resolve_dispute")

    def record_payment(self, ctx: "Assignment") -> None:
        self._deny("record_payment")

    @property
    def occupies_slot(self) -> bool:
        """Whether the worker currently holds one of the shift's positions."""
        return False


class Applied(AssignmentState):
    status = AssignmentStatus.APPLIED

    def accept(self, ctx):
        ctx._set_state(Accepted())

    def reject(self, ctx):
        ctx._set_state(Rejected())

    def withdraw(self, ctx):
        ctx._set_state(Withdrawn())


class Accepted(AssignmentState):
    status = AssignmentStatus.ACCEPTED

    @property
    def occupies_slot(self) -> bool:
        return True

    def check_in(self, ctx):
        ctx._set_state(CheckedIn())

    def cancel(self, ctx):
        ctx._set_state(Cancelled())

    def mark_no_show(self, ctx):
        ctx._set_state(NoShow())


class CheckedIn(AssignmentState):
    status = AssignmentStatus.CHECKED_IN

    @property
    def occupies_slot(self) -> bool:
        return True

    def check_out(self, ctx):
        ctx._set_state(Completed())


class Completed(AssignmentState):
    """Worker left the site. ShiftCompleted is raised, but *no pay yet*."""

    status = AssignmentStatus.COMPLETED

    @property
    def occupies_slot(self) -> bool:
        return True

    def approve_hours(self, ctx):
        ctx._set_state(HoursApproved())

    def dispute(self, ctx):
        ctx._set_state(Disputed())


class Disputed(AssignmentState):
    status = AssignmentStatus.DISPUTED

    @property
    def occupies_slot(self) -> bool:
        return True

    def resolve_dispute(self, ctx):
        ctx._set_state(HoursApproved())


class HoursApproved(AssignmentState):
    status = AssignmentStatus.HOURS_APPROVED

    @property
    def occupies_slot(self) -> bool:
        return True

    def record_payment(self, ctx):
        ctx._set_state(PaymentRecorded())


class PaymentRecorded(AssignmentState):
    status = AssignmentStatus.PAYMENT_RECORDED
    terminal = True

    @property
    def occupies_slot(self) -> bool:
        return True


class Rejected(AssignmentState):
    status = AssignmentStatus.REJECTED
    terminal = True


class Withdrawn(AssignmentState):
    status = AssignmentStatus.WITHDRAWN
    terminal = True


class Cancelled(AssignmentState):
    status = AssignmentStatus.CANCELLED
    terminal = True


class NoShow(AssignmentState):
    status = AssignmentStatus.NO_SHOW
    terminal = True


ASSIGNMENT_STATES: dict[AssignmentStatus, type[AssignmentState]] = {
    cls.status: cls
    for cls in (
        Applied, Accepted, CheckedIn, Completed, Disputed, HoursApproved,
        PaymentRecorded, Rejected, Withdrawn, Cancelled, NoShow,
    )
}


# --------------------------------------------------------------------------- #
# Shift (job posting) states
# --------------------------------------------------------------------------- #
class ShiftState:
    status: ClassVar[ShiftStatus]

    def _deny(self, action: str) -> None:
        raise InvalidStateTransition(
            f"'{self.status.value}' durumundaki vardiya için '{action}' işlemi yapılamaz"
        )

    def edit(self, ctx: "Shift") -> None:
        self._deny("edit")

    def publish(self, ctx: "Shift") -> None:
        self._deny("publish")

    def mark_full(self, ctx: "Shift") -> None:
        self._deny("mark_full")

    def reopen(self, ctx: "Shift") -> None:
        self._deny("reopen")

    def start(self, ctx: "Shift") -> None:
        self._deny("start")

    def complete(self, ctx: "Shift") -> None:
        self._deny("complete")

    def cancel(self, ctx: "Shift") -> None:
        self._deny("cancel")

    @property
    def accepts_applications(self) -> bool:
        return False


class Draft(ShiftState):
    status = ShiftStatus.DRAFT

    def edit(self, ctx):
        pass

    def publish(self, ctx):
        ctx._set_state(Open())

    def cancel(self, ctx):
        ctx._set_state(ShiftCancelled())


class Open(ShiftState):
    status = ShiftStatus.OPEN

    @property
    def accepts_applications(self) -> bool:
        return True

    def edit(self, ctx):
        pass

    def mark_full(self, ctx):
        ctx._set_state(Full())

    def start(self, ctx):
        ctx._set_state(InProgress())

    def cancel(self, ctx):
        ctx._set_state(ShiftCancelled())


class Full(ShiftState):
    status = ShiftStatus.FULL

    def reopen(self, ctx):
        ctx._set_state(Open())

    def start(self, ctx):
        ctx._set_state(InProgress())

    def cancel(self, ctx):
        ctx._set_state(ShiftCancelled())


class InProgress(ShiftState):
    status = ShiftStatus.IN_PROGRESS

    def reopen(self, ctx):
        # a no-show during the shift frees a slot for a backup worker,
        # the posting itself stays "in progress".
        pass

    def complete(self, ctx):
        ctx._set_state(ShiftCompleted())


class ShiftCompleted(ShiftState):
    status = ShiftStatus.COMPLETED


class ShiftCancelled(ShiftState):
    status = ShiftStatus.CANCELLED


SHIFT_STATES: dict[ShiftStatus, type[ShiftState]] = {
    cls.status: cls for cls in (Draft, Open, Full, InProgress, ShiftCompleted, ShiftCancelled)
}
