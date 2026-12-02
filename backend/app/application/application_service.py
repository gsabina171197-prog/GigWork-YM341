"""Modül E – başvuru ve personel seçimi (Specification + State)."""
from __future__ import annotations

from ..domain.entities import Assignment, User
from ..domain.enums import AssignmentStatus, Role, ShiftStatus
from ..domain.errors import EligibilityError, ValidationError
from ..domain.events import (
    ApplicationAccepted,
    ApplicationRejected,
    ApplicationSubmitted,
    AssignmentCancelled,
)
from ..domain.specifications import (
    EligibilityContext,
    Result,
    acceptance_eligibility,
    application_eligibility,
)
from .base import Service


class ApplicationService(Service):
    def build_context(self, worker_id: str, shift_id: str) -> EligibilityContext:
        user = self.store.users.get(worker_id)
        shift = self.store.shifts.get(shift_id)
        location = self.store.businesses.get(shift.business_id).locations[shift.location_id]
        return EligibilityContext(
            user=user, profile=self.store.workers.get(worker_id), shift=shift, location=location,
            documents=self.store.documents.list(lambda d: d.worker_id == worker_id),
            worker_assignments=self.store.worker_assignments(worker_id),
            occupied_slots=self.store.occupied_slots(shift_id), now=self.clock.now())

    def check_eligibility(self, actor: User, shift_id: str) -> Result:
        """Mobil uygulama 'Başvur' butonundan önce nedenleri gösterebilsin diye ayrı uç nokta."""
        self.require_role(actor, Role.WORKER)
        return application_eligibility().evaluate(self.build_context(actor.id, shift_id))

    def apply(self, actor: User, shift_id: str) -> Assignment:
        self.require_role(actor, Role.WORKER)
        with self.store.lock:
            result = application_eligibility().evaluate(self.build_context(actor.id, shift_id))
            if not result:
                raise EligibilityError("Bu vardiyaya başvuru koşullarını sağlamıyorsunuz", details=result.reasons)
            a = self.store.assignments.add(Assignment(shift_id, actor.id, self.clock.now()))
            a.history.append((a.status.value, a.created_at))
        shift = self.store.shifts.get(shift_id)
        self.bus.publish(ApplicationSubmitted(occurred_at=self.clock.now(), assignment_id=a.id,
                                              shift_id=shift_id, worker_id=actor.id,
                                              business_id=shift.business_id))
        return a

    def list_applicants(self, actor: User, shift_id: str) -> list[dict]:
        shift = self.store.shifts.get(shift_id)
        self.require_business(actor, shift.business_id)
        rows = []
        for a in self.store.assignments_of_shift(shift_id):
            u, p = self.store.users.get(a.worker_id), self.store.workers.get(a.worker_id)
            rows.append({"assignment_id": a.id, "worker_id": u.id, "name": u.full_name,
                         "status": a.status.value, "via_backup_offer": a.via_backup_offer,
                         "flags": sorted(f.value for f in a.attendance.flags),
                         "check_in_at": a.attendance.check_in_at, "check_out_at": a.attendance.check_out_at,
                         "approved_minutes": a.approved_minutes, "rating": p.rating, "experience_years": p.experience_years,
                         "completed_shifts": p.completed_shifts, "reliability": round(p.reliability, 2),
                         "skills": sorted(p.skills)})
        return sorted(rows, key=lambda r: (-r["rating"], -r["reliability"]))

    def accept(self, actor: User, assignment_id: str) -> Assignment:
        a = self.store.assignments.get(assignment_id)
        shift = self.store.shifts.get(a.shift_id)
        self.require_business(actor, shift.business_id)
        with self.store.lock:   # kontenjan aşımını engelleyen kritik bölge
            if a.status != AssignmentStatus.APPLIED:
                a.accept(self.clock.now())   # State raises a descriptive error
            if shift.status != ShiftStatus.OPEN:
                raise ValidationError("Kontenjan dolu veya ilan başvuruya kapalı")
            result = acceptance_eligibility().evaluate(self.build_context(a.worker_id, a.shift_id))
            if not result:
                raise EligibilityError("Aday artık uygun değil", details=result.reasons)
            a.accept(self.clock.now())
            auto_rejected = []
            if self.store.occupied_slots(shift.id) >= shift.headcount:
                shift.mark_full()
                auto_rejected = self._auto_reject_rest(shift.id)
        # Olaylar kilit dışında yayımlanır: olay işleyicileri de Store.lock aldığından
        # kilit içinde yayımlamak iki iş parçacığı arasında kilitlenmeye (deadlock) yol açabilir.
        self.bus.publish(ApplicationAccepted(occurred_at=self.clock.now(), assignment_id=a.id,
                                             shift_id=shift.id, worker_id=a.worker_id))
        for other in auto_rejected:
            self.bus.publish(ApplicationRejected(occurred_at=self.clock.now(), assignment_id=other.id,
                                                 shift_id=shift.id, worker_id=other.worker_id))
        return a

    def _auto_reject_rest(self, shift_id: str) -> list[Assignment]:
        rejected = []
        for other in self.store.assignments_of_shift(shift_id):
            if other.status == AssignmentStatus.APPLIED:
                other.reject(self.clock.now())
                rejected.append(other)
        return rejected

    def reject(self, actor: User, assignment_id: str) -> Assignment:
        a = self.store.assignments.get(assignment_id)
        shift = self.store.shifts.get(a.shift_id)
        self.require_business(actor, shift.business_id)
        a.reject(self.clock.now())
        self.bus.publish(ApplicationRejected(occurred_at=self.clock.now(), assignment_id=a.id,
                                             shift_id=shift.id, worker_id=a.worker_id))
        return a

    def withdraw(self, actor: User, assignment_id: str) -> Assignment:
        a = self.store.assignments.get(assignment_id)
        self.require_self(actor, a.worker_id)
        a.withdraw(self.clock.now())
        return a

    def cancel_accepted(self, actor: User, assignment_id: str) -> Assignment:
        """Onaylı vardiyanın iptali (çalışan veya işletme). Boşalan kontenjan için yedek süreci başlar."""
        a = self.store.assignments.get(assignment_id)
        shift = self.store.shifts.get(a.shift_id)
        by_worker = actor.role == Role.WORKER
        if by_worker:
            self.require_self(actor, a.worker_id)
        else:
            self.require_business(actor, shift.business_id)
        with self.store.lock:
            a.cancel(self.clock.now())
            if shift.status == ShiftStatus.FULL:
                shift.reopen()
        self.bus.publish(AssignmentCancelled(occurred_at=self.clock.now(), assignment_id=a.id,
                                             shift_id=shift.id, worker_id=a.worker_id, by_worker=by_worker))
        return a

    def calendar(self, actor: User, worker_id: str) -> list[dict]:
        """Kabul edilen vardiyalar çalışanın takvimine eklenir."""
        self.require_self(actor, worker_id)
        active = {AssignmentStatus.ACCEPTED, AssignmentStatus.CHECKED_IN}
        rows = [{"assignment_id": a.id, "shift_id": s.id, "title": s.title,
                 "start_at": s.start_at, "end_at": s.end_at, "status": a.status.value}
                for a, s in self.store.worker_assignments(worker_id) if a.status in active]
        return sorted(rows, key=lambda r: r["start_at"])

    def my_assignments(self, actor: User, worker_id: str) -> list[dict]:
        """Çalışanın tüm başvuru/atamaları – vardiya, kazanç, ödeme ve değerlendirme durumu ile."""
        self.require_self(actor, worker_id)
        rows = []
        for a, s in self.store.worker_assignments(worker_id):
            biz = self.store.businesses.get(s.business_id)
            loc = biz.locations[s.location_id]
            rec = next(iter(self.store.earnings.list(lambda r: r.assignment_id == a.id)), None)
            pay = next(iter(self.store.payments.list(lambda p: p.assignment_id == a.id)), None)
            rated = bool(self.store.ratings.list(lambda r: r.assignment_id == a.id and r.rater_id == worker_id))
            rows.append({
                "assignment_id": a.id, "shift_id": s.id, "title": s.title, "business": biz.name,
                "location": loc.name, "district": loc.district, "lat": loc.geofence.center.lat,
                "lng": loc.geofence.center.lng, "radius_m": loc.geofence.radius_m,
                "start_at": s.start_at, "end_at": s.end_at, "hourly_rate": str(s.hourly_rate),
                "break_minutes": s.break_minutes, "status": a.status.value, "via_backup_offer": a.via_backup_offer,
                "check_in_at": a.attendance.check_in_at, "check_out_at": a.attendance.check_out_at,
                "check_in_distance_m": a.attendance.check_in_distance_m,
                "flags": sorted(f.value for f in a.attendance.flags), "approved_minutes": a.approved_minutes,
                "worker_earning": str(rec.worker_earning) if rec else None,
                "payment_status": pay.status.value if pay else None, "rated": rated,
            })
        return sorted(rows, key=lambda r: r["start_at"], reverse=True)
