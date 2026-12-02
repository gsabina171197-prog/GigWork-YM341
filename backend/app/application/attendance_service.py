"""Modül G – konum tabanlı giriş–çıkış ve Modül F/H – saat onayı, uyuşmazlık.

Konum doğrulaması tek başına ücret onayı sayılmaz: check-out yalnızca
ShiftCompleted üretir; ücret ancak işletme saatleri onaylayınca (HoursApproved)
hesaplanır.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

from ..domain.entities import Assignment, User
from ..domain.enums import AssignmentStatus, AttendanceFlag, Role
from ..domain.errors import ValidationError
from ..domain.events import (
    AttendanceFlaggedForReview,
    HoursApproved,
    HoursDisputed,
    NoShowRecorded,
    ShiftCompleted,
    WorkerCheckedIn,
)
from ..domain.geo import GeoPoint
from .base import Service


@dataclass(frozen=True)
class AttendancePolicy:
    early_check_in_min: int = 30       # en erken giriş: başlangıçtan 30 dk önce
    late_tolerance_min: int = 10       # 10 dk sonrası "geç kalma"
    early_leave_tolerance_min: int = 10
    no_show_after_min: int = 30        # başlangıçtan 30 dk sonra giriş yoksa gelmeme
    max_gps_accuracy_m: float = 100.0
    max_overtime_min: int = 120        # onaylanabilecek fazla mesai sınırı


class AttendanceService(Service):
    def __init__(self, store, bus, clock, policy: AttendancePolicy | None = None):
        super().__init__(store, bus, clock)
        self.policy = policy or AttendancePolicy()

    @staticmethod
    def _expected_start(a: Assignment, shift):
        """Yedek olarak vardiya başladıktan sonra atanan çalışan için beklenen başlangıç = atanma zamanı."""
        return max(shift.start_at, a.created_at) if a.via_backup_offer else shift.start_at

    def _ctx(self, assignment_id: str):
        a = self.store.assignments.get(assignment_id)
        shift = self.store.shifts.get(a.shift_id)
        loc = self.store.businesses.get(shift.business_id).locations[shift.location_id]
        return a, shift, loc

    # ------------------------------- check-in --------------------------------- #
    def check_in(self, actor: User, assignment_id: str, point: GeoPoint, accuracy_m: float = 10.0) -> Assignment:
        a, shift, loc = self._ctx(assignment_id)
        self.require_self(actor, a.worker_id)
        now, p = self.clock.now(), self.policy
        if now < shift.start_at - timedelta(minutes=p.early_check_in_min):
            raise ValidationError(f"Giriş en erken vardiyadan {p.early_check_in_min} dk önce yapılabilir")
        if now > shift.end_at:
            raise ValidationError("Vardiya süresi bitti, giriş yapılamaz")
        a.check_in(now)   # State: only ACCEPTED → CHECKED_IN
        att = a.attendance
        att.check_in_at, att.check_in_point = now, point
        att.check_in_distance_m = round(loc.geofence.distance_to(point), 1)
        if not loc.geofence.contains(point):
            att.flags.add(AttendanceFlag.OUTSIDE_GEOFENCE)
        if accuracy_m > p.max_gps_accuracy_m:
            att.flags.add(AttendanceFlag.LOW_GPS_ACCURACY)
        if now > self._expected_start(a, shift) + timedelta(minutes=p.late_tolerance_min):
            att.flags.add(AttendanceFlag.LATE_ARRIVAL)
        self.bus.publish(WorkerCheckedIn(occurred_at=now, assignment_id=a.id, shift_id=shift.id,
                                         worker_id=a.worker_id, flags=tuple(sorted(f.value for f in att.flags))))
        self._flag_if_needed(a, shift)
        return a

    # ------------------------------- check-out -------------------------------- #
    def check_out(self, actor: User, assignment_id: str, point: GeoPoint, accuracy_m: float = 10.0) -> Assignment:
        a, shift, loc = self._ctx(assignment_id)
        self.require_self(actor, a.worker_id)
        now = self.clock.now()
        a.check_out(now)   # State: only CHECKED_IN → COMPLETED
        att = a.attendance
        att.check_out_at, att.check_out_point = now, point
        att.check_out_distance_m = round(loc.geofence.distance_to(point), 1)
        if not loc.geofence.contains(point):
            att.flags.add(AttendanceFlag.OUTSIDE_GEOFENCE)
        if accuracy_m > self.policy.max_gps_accuracy_m:
            att.flags.add(AttendanceFlag.LOW_GPS_ACCURACY)
        if now < shift.end_at - timedelta(minutes=self.policy.early_leave_tolerance_min):
            att.flags.add(AttendanceFlag.EARLY_LEAVE)
        self._completed(a, shift)
        return a

    def _completed(self, a: Assignment, shift) -> None:
        self.bus.publish(ShiftCompleted(occurred_at=self.clock.now(), assignment_id=a.id, shift_id=shift.id,
                                        worker_id=a.worker_id, business_id=shift.business_id,
                                        worked_minutes=a.attendance.worked_minutes or 0))
        self._flag_if_needed(a, shift)

    def _flag_if_needed(self, a: Assignment, shift) -> None:
        if a.attendance.flags:
            self.bus.publish(AttendanceFlaggedForReview(
                occurred_at=self.clock.now(), assignment_id=a.id, shift_id=shift.id,
                business_id=shift.business_id, flags=tuple(sorted(f.value for f in a.attendance.flags))))

    # ------------------------- scheduled sweeps ------------------------------- #
    def sweep(self) -> dict[str, int]:
        """Zamanlanmış iş (ör. her 5 dk): gelmeme ve eksik çıkış tespiti."""
        now, no_show, missing = self.clock.now(), 0, 0
        for a in self.store.assignments.list(lambda a: a.status in (AssignmentStatus.ACCEPTED, AssignmentStatus.CHECKED_IN)):
            shift = self.store.shifts.get(a.shift_id)
            if a.status == AssignmentStatus.ACCEPTED and now >= self._expected_start(a, shift) + timedelta(minutes=self.policy.no_show_after_min):
                self._no_show(a, shift); no_show += 1
            elif a.status == AssignmentStatus.CHECKED_IN and now >= shift.end_at + timedelta(minutes=60):
                # çıkış yapılmadı: planlanan bitiş saatiyle kapatılır ve manuel incelemeye düşer
                a.check_out(now)
                a.attendance.check_out_at = shift.end_at
                a.attendance.flags.add(AttendanceFlag.MISSING_CHECK_OUT)
                self._completed(a, shift); missing += 1
        return {"no_show": no_show, "missing_check_out": missing}

    def mark_no_show(self, actor: User, assignment_id: str) -> Assignment:
        a, shift, _ = self._ctx(assignment_id)
        self.require_business(actor, shift.business_id)
        if self.clock.now() < self._expected_start(a, shift) + timedelta(minutes=self.policy.late_tolerance_min):
            raise ValidationError("Gelmeme kaydı vardiya başladıktan sonra açılabilir")
        self._no_show(a, shift)
        return a

    def _no_show(self, a: Assignment, shift) -> None:
        a.mark_no_show(self.clock.now())
        self.store.workers.get(a.worker_id).no_show_count += 1
        self.bus.publish(NoShowRecorded(occurred_at=self.clock.now(), assignment_id=a.id, shift_id=shift.id,
                                        worker_id=a.worker_id, business_id=shift.business_id))

    # -------------------------- hours approval -------------------------------- #
    def suggested_minutes(self, a: Assignment, shift) -> int:
        """Önerilen onay süresi: planlanan aralık ile gerçekleşen giriş–çıkışın kesişimi − mola.

        Mola, çalışılan sürenin planlanan süreye oranında düşülür; vardiyanın yarısında ayrılan
        çalışandan molanın tamamı kesilmez. İşletme öneriyi onay ekranında değiştirebilir."""
        att = a.attendance
        if not (att.check_in_at and att.check_out_at):
            return 0
        start = max(att.check_in_at, shift.start_at)
        end = min(att.check_out_at, shift.end_at)
        worked = max(0, int((end - start).total_seconds() // 60))
        planned = int((shift.end_at - shift.start_at).total_seconds() // 60)
        brk = round(shift.break_minutes * worked / planned) if planned else 0
        return max(0, worked - brk)

    def approve_hours(self, actor: User, assignment_id: str, approved_minutes: int | None = None,
                      note: str = "") -> Assignment:
        a, shift, _ = self._ctx(assignment_id)
        self.require_business(actor, shift.business_id)
        minutes = self.suggested_minutes(a, shift) if approved_minutes is None else approved_minutes
        self._validate_minutes(minutes, shift)
        if a.attendance.needs_manual_review and not note:
            raise ValidationError("Konum/çıkış uyarısı olan kayıtlar açıklama girilerek onaylanmalıdır")
        a.approve_hours(minutes, actor.id, self.clock.now(), note)   # State: COMPLETED → HOURS_APPROVED
        self._publish_approved(a, shift, actor.id)
        return a

    def dispute(self, actor: User, assignment_id: str, note: str) -> Assignment:
        """Uyuşmazlık: işletme veya çalışan, saat onayından önce itiraz açar."""
        a, shift, _ = self._ctx(assignment_id)
        if actor.role == Role.WORKER:
            self.require_self(actor, a.worker_id)
        else:
            self.require_business(actor, shift.business_id)
        if not note.strip():
            raise ValidationError("Uyuşmazlık açıklaması zorunludur")
        a.dispute(self.clock.now(), note)
        self.bus.publish(HoursDisputed(occurred_at=self.clock.now(), assignment_id=a.id, shift_id=shift.id,
                                       worker_id=a.worker_id, business_id=shift.business_id, note=note))
        return a

    def resolve_dispute(self, actor: User, assignment_id: str, approved_minutes: int, note: str) -> Assignment:
        self.require_role(actor, Role.PLATFORM_ADMIN)
        a, shift, _ = self._ctx(assignment_id)
        self._validate_minutes(approved_minutes, shift)
        a.resolve_dispute(approved_minutes, actor.id, self.clock.now(), note)
        self._publish_approved(a, shift, actor.id)
        return a

    def _validate_minutes(self, minutes: int, shift) -> None:
        if minutes < 0 or minutes > shift.payable_minutes + self.policy.max_overtime_min:
            raise ValidationError("Onaylanan süre geçerli aralıkta değil")

    def _publish_approved(self, a: Assignment, shift, by: str) -> None:
        self.bus.publish(HoursApproved(occurred_at=self.clock.now(), assignment_id=a.id, shift_id=shift.id,
                                       worker_id=a.worker_id, business_id=shift.business_id,
                                       approved_minutes=a.approved_minutes or 0, approved_by=by))

    def pending_approvals(self, actor: User, business_id: str) -> list[dict]:
        self.require_business(actor, business_id)
        rows = []
        for a in self.store.assignments.list(lambda a: a.status == AssignmentStatus.COMPLETED):
            shift = self.store.shifts.get(a.shift_id)
            if shift.business_id != business_id:
                continue
            rows.append({"assignment_id": a.id, "shift": shift.title,
                         "worker": self.store.users.get(a.worker_id).full_name,
                         "check_in_at": a.attendance.check_in_at, "check_out_at": a.attendance.check_out_at,
                         "suggested_minutes": self.suggested_minutes(a, shift),
                         "flags": sorted(f.value for f in a.attendance.flags),
                         "needs_manual_review": a.attendance.needs_manual_review})
        return rows
