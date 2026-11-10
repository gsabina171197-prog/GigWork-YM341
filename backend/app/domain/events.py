"""Domain events (event-driven architecture, PDF §6).

Required chain:  ShiftCompleted → HoursApproved → EarningsCalculated → PaymentRecordCreated
ShiftCompleted alone never produces pay; only HoursApproved (approved minutes) does.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from .entities import new_id


@dataclass(frozen=True, kw_only=True)
class DomainEvent:
    occurred_at: datetime
    event_id: str = field(default_factory=new_id)

    @property
    def name(self) -> str:
        return type(self).__name__


# --- shift / posting -------------------------------------------------------- #
@dataclass(frozen=True, kw_only=True)
class ShiftPublished(DomainEvent):
    shift_id: str
    business_id: str


@dataclass(frozen=True, kw_only=True)
class ShiftUpdated(DomainEvent):
    shift_id: str
    business_id: str
    changes: tuple[str, ...]


@dataclass(frozen=True, kw_only=True)
class ShiftCancelled(DomainEvent):
    shift_id: str
    business_id: str


# --- applications ----------------------------------------------------------- #
@dataclass(frozen=True, kw_only=True)
class ApplicationSubmitted(DomainEvent):
    assignment_id: str
    shift_id: str
    worker_id: str
    business_id: str


@dataclass(frozen=True, kw_only=True)
class ApplicationAccepted(DomainEvent):
    assignment_id: str
    shift_id: str
    worker_id: str


@dataclass(frozen=True, kw_only=True)
class ApplicationRejected(DomainEvent):
    assignment_id: str
    shift_id: str
    worker_id: str


@dataclass(frozen=True, kw_only=True)
class AssignmentCancelled(DomainEvent):
    assignment_id: str
    shift_id: str
    worker_id: str
    by_worker: bool


# --- attendance ------------------------------------------------------------- #
@dataclass(frozen=True, kw_only=True)
class WorkerCheckedIn(DomainEvent):
    assignment_id: str
    shift_id: str
    worker_id: str
    flags: tuple[str, ...]


@dataclass(frozen=True, kw_only=True)
class AttendanceFlaggedForReview(DomainEvent):
    assignment_id: str
    shift_id: str
    business_id: str
    flags: tuple[str, ...]


@dataclass(frozen=True, kw_only=True)
class ShiftCompleted(DomainEvent):
    """One worker finished their part of the shift (check-out recorded)."""

    assignment_id: str
    shift_id: str
    worker_id: str
    business_id: str
    worked_minutes: int


@dataclass(frozen=True, kw_only=True)
class NoShowRecorded(DomainEvent):
    assignment_id: str
    shift_id: str
    worker_id: str
    business_id: str


# --- pay chain -------------------------------------------------------------- #
@dataclass(frozen=True, kw_only=True)
class HoursApproved(DomainEvent):
    assignment_id: str
    shift_id: str
    worker_id: str
    business_id: str
    approved_minutes: int
    approved_by: str


@dataclass(frozen=True, kw_only=True)
class HoursDisputed(DomainEvent):
    assignment_id: str
    shift_id: str
    worker_id: str
    business_id: str
    note: str


@dataclass(frozen=True, kw_only=True)
class EarningsCalculated(DomainEvent):
    earnings_id: str
    assignment_id: str
    worker_id: str
    business_id: str
    worker_amount: str      # Decimal as str – events are serialisable
    service_fee: str


@dataclass(frozen=True, kw_only=True)
class PaymentRecordCreated(DomainEvent):
    payment_id: str
    assignment_id: str
    worker_id: str
    business_id: str
    worker_amount: str


@dataclass(frozen=True, kw_only=True)
class PaymentStatusChanged(DomainEvent):
    payment_id: str
    worker_id: str
    status: str


# --- backup ----------------------------------------------------------------- #
@dataclass(frozen=True, kw_only=True)
class BackupOfferSent(DomainEvent):
    offer_id: str
    shift_id: str
    worker_id: str
    expires_at: datetime


@dataclass(frozen=True, kw_only=True)
class BackupOfferAccepted(DomainEvent):
    offer_id: str
    shift_id: str
    worker_id: str
    assignment_id: str


@dataclass(frozen=True, kw_only=True)
class BackupSearchExhausted(DomainEvent):
    shift_id: str
    business_id: str


# --- documents -------------------------------------------------------------- #
@dataclass(frozen=True, kw_only=True)
class DocumentReviewed(DomainEvent):
    document_id: str
    worker_id: str
    approved: bool


@dataclass(frozen=True, kw_only=True)
class DocumentExpiringSoon(DomainEvent):
    document_id: str
    worker_id: str
    doc_type: str
    days_left: int


@dataclass(frozen=True, kw_only=True)
class ShiftReminderDue(DomainEvent):
    assignment_id: str
    shift_id: str
    worker_id: str
