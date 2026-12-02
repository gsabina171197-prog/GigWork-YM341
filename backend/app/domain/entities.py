"""Domain entities. Pure Python – no framework or database dependency."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, time
from decimal import Decimal

from .enums import (
    AccountStatus,
    AssignmentStatus,
    AttendanceFlag,
    ComplaintStatus,
    DocumentStatus,
    LineItemType,
    OfferStatus,
    PaymentStatus,
    RatingDirection,
    Role,
    ShiftStatus,
)
from .geo import Geofence, GeoPoint
from .states import (
    ASSIGNMENT_STATES,
    SHIFT_STATES,
    Applied,
    AssignmentState,
    Draft,
    ShiftState,
)


def new_id() -> str:
    return uuid.uuid4().hex[:12]


# --------------------------------------------------------------------------- #
# Users & profiles (Modül A)
# --------------------------------------------------------------------------- #
@dataclass
class User:
    email: str
    password_hash: str
    role: Role
    full_name: str
    phone: str = ""
    status: AccountStatus = AccountStatus.ACTIVE
    business_id: str | None = None          # only for BUSINESS_ADMIN
    id: str = field(default_factory=new_id)


@dataclass(frozen=True)
class AvailabilityWindow:
    weekday: int        # 0 = Pazartesi … 6 = Pazar
    start: time
    end: time           # end <= start means the window passes midnight

    def covers(self, start_at: datetime, end_at: datetime) -> bool:
        if start_at.weekday() != self.weekday:
            return False
        s = start_at.time()
        overnight = self.end <= self.start
        if not overnight:
            return self.start <= s and end_at.date() == start_at.date() and end_at.time() <= self.end
        # overnight window, e.g. 22:00–06:00
        if s < self.start:
            return False
        if end_at.date() == start_at.date():
            return True
        return end_at.time() <= self.end


@dataclass
class WorkerProfile:
    user_id: str
    city: str
    district: str
    home: GeoPoint
    experience_years: int = 0
    skills: set[str] = field(default_factory=set)
    availability: list[AvailabilityWindow] = field(default_factory=list)
    max_travel_km: float = 15.0
    rating_sum: int = 0
    rating_count: int = 0
    completed_shifts: int = 0
    no_show_count: int = 0

    @property
    def rating(self) -> float:
        return round(self.rating_sum / self.rating_count, 2) if self.rating_count else 0.0

    @property
    def reliability(self) -> float:
        """Share of accepted shifts that were actually worked (1.0 for newcomers)."""
        total = self.completed_shifts + self.no_show_count
        return 1.0 if total == 0 else self.completed_shifts / total


@dataclass
class WorkLocation:
    name: str
    address: str
    city: str
    district: str
    geofence: Geofence
    id: str = field(default_factory=new_id)


@dataclass
class Business:
    name: str
    sector: str
    contact_person: str
    locations: dict[str, WorkLocation] = field(default_factory=dict)
    rating_sum: int = 0
    rating_count: int = 0
    status: AccountStatus = AccountStatus.ACTIVE
    id: str = field(default_factory=new_id)

    @property
    def rating(self) -> float:
        return round(self.rating_sum / self.rating_count, 2) if self.rating_count else 0.0

    def add_location(self, loc: WorkLocation) -> WorkLocation:
        self.locations[loc.id] = loc
        return loc


# --------------------------------------------------------------------------- #
# Documents (Modül D)
# --------------------------------------------------------------------------- #
@dataclass
class Document:
    worker_id: str
    doc_type: str               # ör. "HIJYEN_BELGESI", "FORKLIFT_EHLIYETI"
    file_ref: str
    expires_at: date | None
    status: DocumentStatus = DocumentStatus.PENDING
    reviewed_by: str | None = None
    review_note: str = ""
    expiry_notice_sent: bool = False    # süre uyarısı yalnızca bir kez gönderilir
    id: str = field(default_factory=new_id)

    def is_valid_on(self, day: date) -> bool:
        return self.status == DocumentStatus.APPROVED and (
            self.expires_at is None or self.expires_at >= day
        )


# --------------------------------------------------------------------------- #
# Shifts (Modül B) – State pattern context
# --------------------------------------------------------------------------- #
@dataclass
class Shift:
    business_id: str
    location_id: str
    title: str
    category: str
    description: str
    start_at: datetime
    end_at: datetime
    headcount: int
    hourly_rate: Decimal
    break_minutes: int = 0
    required_skills: set[str] = field(default_factory=set)
    required_documents: set[str] = field(default_factory=set)
    application_deadline: datetime | None = None
    id: str = field(default_factory=new_id)
    _state: ShiftState = field(default_factory=Draft, repr=False)

    def __post_init__(self) -> None:
        if self.end_at <= self.start_at:
            raise ValueError("Vardiya bitişi başlangıçtan sonra olmalıdır")
        if self.headcount < 1:
            raise ValueError("Personel sayısı en az 1 olmalıdır")
        if self.hourly_rate <= 0:
            raise ValueError("Saatlik ücret pozitif olmalıdır")
        total_min = (self.end_at - self.start_at).total_seconds() / 60
        if not 0 <= self.break_minutes < total_min:
            raise ValueError("Mola süresi vardiya süresinden kısa olmalıdır")
        if self.application_deadline is None:
            self.application_deadline = self.start_at

    # --- State pattern delegation ---
    @property
    def status(self) -> ShiftStatus:
        return self._state.status

    def _set_state(self, state: ShiftState) -> None:
        self._state = state

    def restore_state(self, status: ShiftStatus) -> None:
        self._state = SHIFT_STATES[status]()

    @property
    def accepts_applications(self) -> bool:
        return self._state.accepts_applications

    def publish(self) -> None:
        self._state.publish(self)

    def ensure_editable(self) -> None:
        self._state.edit(self)

    def mark_full(self) -> None:
        self._state.mark_full(self)

    def reopen(self) -> None:
        self._state.reopen(self)

    def start(self) -> None:
        self._state.start(self)

    def complete(self) -> None:
        self._state.complete(self)

    def cancel(self) -> None:
        self._state.cancel(self)

    # --- derived values ---
    @property
    def duration_minutes(self) -> int:
        return int((self.end_at - self.start_at).total_seconds() // 60)

    @property
    def payable_minutes(self) -> int:
        return self.duration_minutes - self.break_minutes

    def overlaps(self, other_start: datetime, other_end: datetime) -> bool:
        return self.start_at < other_end and other_start < self.end_at


# --------------------------------------------------------------------------- #
# Assignment (application + attendance) – State pattern context
# --------------------------------------------------------------------------- #
@dataclass
class Attendance:
    check_in_at: datetime | None = None
    check_in_point: GeoPoint | None = None
    check_in_distance_m: float | None = None
    check_out_at: datetime | None = None
    check_out_point: GeoPoint | None = None
    check_out_distance_m: float | None = None
    flags: set[AttendanceFlag] = field(default_factory=set)

    @property
    def needs_manual_review(self) -> bool:
        return bool(self.flags & {
            AttendanceFlag.OUTSIDE_GEOFENCE, AttendanceFlag.LOW_GPS_ACCURACY,
            AttendanceFlag.MISSING_CHECK_OUT,
        })

    @property
    def worked_minutes(self) -> int | None:
        if self.check_in_at and self.check_out_at:
            return int((self.check_out_at - self.check_in_at).total_seconds() // 60)
        return None


@dataclass
class Assignment:
    shift_id: str
    worker_id: str
    created_at: datetime
    via_backup_offer: bool = False
    attendance: Attendance = field(default_factory=Attendance)
    approved_minutes: int | None = None
    approved_by: str | None = None
    approval_note: str = ""
    reminder_sent: bool = False          # vardiya hatırlatması yalnızca bir kez gönderilir
    history: list[tuple[str, datetime]] = field(default_factory=list)
    id: str = field(default_factory=new_id)
    _state: AssignmentState = field(default_factory=Applied, repr=False)

    @property
    def status(self) -> AssignmentStatus:
        return self._state.status

    @property
    def occupies_slot(self) -> bool:
        return self._state.occupies_slot

    @property
    def is_terminal(self) -> bool:
        return self._state.terminal

    def _set_state(self, state: AssignmentState) -> None:
        self._state = state

    def restore_state(self, status: AssignmentStatus) -> None:
        self._state = ASSIGNMENT_STATES[status]()

    def _log(self, at: datetime) -> None:
        self.history.append((self.status.value, at))

    # transitions (delegate to the current State object)
    def accept(self, at: datetime) -> None:
        self._state.accept(self); self._log(at)

    def reject(self, at: datetime) -> None:
        self._state.reject(self); self._log(at)

    def withdraw(self, at: datetime) -> None:
        self._state.withdraw(self); self._log(at)

    def cancel(self, at: datetime) -> None:
        self._state.cancel(self); self._log(at)

    def check_in(self, at: datetime) -> None:
        self._state.check_in(self); self._log(at)

    def check_out(self, at: datetime) -> None:
        self._state.check_out(self); self._log(at)

    def mark_no_show(self, at: datetime) -> None:
        self._state.mark_no_show(self); self._log(at)

    def approve_hours(self, minutes: int, by: str, at: datetime, note: str = "") -> None:
        self._state.approve_hours(self)
        self.approved_minutes, self.approved_by, self.approval_note = minutes, by, note
        self._log(at)

    def dispute(self, at: datetime, note: str) -> None:
        self._state.dispute(self)
        self.approval_note = note
        self._log(at)

    def resolve_dispute(self, minutes: int, by: str, at: datetime, note: str = "") -> None:
        self._state.resolve_dispute(self)
        self.approved_minutes, self.approved_by, self.approval_note = minutes, by, note
        self._log(at)

    def record_payment(self, at: datetime) -> None:
        self._state.record_payment(self); self._log(at)


# --------------------------------------------------------------------------- #
# Earnings & payments (Modül H, I)
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class LineItem:
    type: LineItemType
    minutes: int
    rate: Decimal          # TL / saat (prim için prim tutarı / saat)
    amount: Decimal
    description: str


@dataclass
class EarningsRecord:
    assignment_id: str
    shift_id: str
    worker_id: str
    business_id: str
    work_date: date
    line_items: list[LineItem]
    calculated_at: datetime
    rule_version: str
    id: str = field(default_factory=new_id)

    @property
    def worker_earning(self) -> Decimal:
        return sum((li.amount for li in self.line_items if li.type != LineItemType.PLATFORM_FEE),
                   Decimal("0"))

    @property
    def platform_fee(self) -> Decimal:
        return sum((li.amount for li in self.line_items if li.type == LineItemType.PLATFORM_FEE),
                   Decimal("0"))

    @property
    def business_total(self) -> Decimal:
        return self.worker_earning + self.platform_fee


@dataclass
class PaymentRecord:
    assignment_id: str
    earnings_id: str
    worker_id: str
    business_id: str
    work_date: date
    worker_amount: Decimal
    service_fee: Decimal
    created_at: datetime
    status: PaymentStatus = PaymentStatus.PENDING
    status_history: list[tuple[str, datetime]] = field(default_factory=list)
    reference: str = field(default_factory=lambda: "SIM-" + new_id().upper())
    id: str = field(default_factory=new_id)

    _ALLOWED = {
        PaymentStatus.PENDING: {PaymentStatus.PROCESSING, PaymentStatus.FAILED},
        PaymentStatus.PROCESSING: {PaymentStatus.PAID, PaymentStatus.FAILED},
        PaymentStatus.FAILED: {PaymentStatus.PENDING},
        PaymentStatus.PAID: set(),
    }

    def move_to(self, status: PaymentStatus, at: datetime) -> None:
        from .errors import InvalidStateTransition
        if status not in self._ALLOWED[self.status]:
            raise InvalidStateTransition(f"Ödeme durumu {self.status.value} → {status.value} geçersiz")
        self.status = status
        self.status_history.append((status.value, at))


# --------------------------------------------------------------------------- #
# Backup offers (Modül K)
# --------------------------------------------------------------------------- #
@dataclass
class BackupOffer:
    shift_id: str
    worker_id: str
    replaced_assignment_id: str
    score: float
    created_at: datetime
    expires_at: datetime
    status: OfferStatus = OfferStatus.PENDING
    id: str = field(default_factory=new_id)

    def is_expired(self, now: datetime) -> bool:
        return now >= self.expires_at


# --------------------------------------------------------------------------- #
# Ratings, notifications, complaints (Modül J, L, N)
# --------------------------------------------------------------------------- #
@dataclass
class Rating:
    assignment_id: str
    direction: RatingDirection
    rater_id: str
    ratee_id: str
    stars: int
    criteria: dict[str, int]
    comment: str
    created_at: datetime
    id: str = field(default_factory=new_id)


@dataclass
class Notification:
    user_id: str
    type: str
    message: str
    created_at: datetime
    read: bool = False
    id: str = field(default_factory=new_id)


@dataclass
class Complaint:
    raised_by: str
    subject: str
    description: str
    created_at: datetime
    assignment_id: str | None = None
    status: ComplaintStatus = ComplaintStatus.OPEN
    resolution: str = ""
    id: str = field(default_factory=new_id)
