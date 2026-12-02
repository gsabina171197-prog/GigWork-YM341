"""Modül B (vardiya ilanı yönetimi) ve Modül C (iş arama ve filtreleme)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from ..domain.entities import Shift, User
from ..domain.enums import AccountStatus, AssignmentStatus, LineItemType, ShiftStatus
from ..domain.errors import AccessDenied, ValidationError
from ..domain.events import (
    ApplicationRejected,
    AssignmentCancelled,
    ShiftCancelled,
    ShiftPublished,
    ShiftReminderDue,
    ShiftUpdated,
)
from ..domain.geo import GeoPoint, haversine_m
from ..domain.pricing import PayCalculator
from .base import Service

EDITABLE = {"title", "category", "description", "start_at", "end_at", "headcount", "hourly_rate",
            "break_minutes", "required_skills", "required_documents", "application_deadline"}
# Başvuru alınmışsa çalışanı etkileyen alanlar değişince bildirim gider
WORKER_RELEVANT = {"start_at", "end_at", "hourly_rate", "break_minutes", "location_id"}


@dataclass
class SearchFilters:
    city: str | None = None
    district: str | None = None
    category: str | None = None
    day: date | None = None
    start_after: time | None = None
    end_before: time | None = None
    min_hourly_rate: Decimal | None = None
    skill: str | None = None
    min_business_rating: float | None = None
    near: GeoPoint | None = None
    radius_km: float | None = None
    sort: str = "start"   # start | rate | distance | rating


class ShiftService(Service):
    def __init__(self, store, bus, clock, calculator: PayCalculator):
        super().__init__(store, bus, clock)
        self.calculator = calculator

    # ----------------------------- posting (B) -------------------------------- #
    def create_shift(self, actor: User, business_id: str, *, location_id: str, title: str,
                     category: str, description: str, start_at: datetime, end_at: datetime,
                     headcount: int, hourly_rate: Decimal, break_minutes: int = 0,
                     required_skills: set[str] | None = None,
                     required_documents: set[str] | None = None,
                     application_deadline: datetime | None = None, publish: bool = False) -> Shift:
        self.require_business(actor, business_id)
        biz = self.store.businesses.get(business_id)
        if biz.status != AccountStatus.ACTIVE:
            raise ValidationError("İşletme hesabı henüz onaylanmadı")
        if location_id not in biz.locations:
            raise ValidationError("Çalışma konumu bu işletmeye ait değil")
        if start_at <= self.clock.now():
            raise ValidationError("Geçmiş tarihli vardiya oluşturulamaz")
        if application_deadline and application_deadline > start_at:
            raise ValidationError("Son başvuru tarihi vardiya başlangıcından sonra olamaz")
        try:
            shift = Shift(business_id, location_id, title.strip(), category.strip().lower(), description,
                          start_at, end_at, headcount, Decimal(hourly_rate), break_minutes,
                          {s.lower() for s in required_skills or ()},
                          {d.upper() for d in required_documents or ()}, application_deadline)
        except ValueError as e:
            raise ValidationError(str(e)) from None
        self.store.shifts.add(shift)
        if publish:
            self.publish(actor, shift.id)
        return shift

    def publish(self, actor: User, shift_id: str) -> Shift:
        shift = self.store.shifts.get(shift_id)
        self.require_business(actor, shift.business_id)
        shift.publish()
        self.bus.publish(ShiftPublished(occurred_at=self.clock.now(), shift_id=shift.id,
                                        business_id=shift.business_id))
        return shift

    def edit(self, actor: User, shift_id: str, **changes) -> Shift:
        shift = self.store.shifts.get(shift_id)
        self.require_business(actor, shift.business_id)
        shift.ensure_editable()   # State: only DRAFT / OPEN
        unknown = set(changes) - EDITABLE
        if unknown:
            raise ValidationError(f"Düzenlenemeyen alan(lar): {', '.join(sorted(unknown))}")
        occupied = self.store.occupied_slots(shift.id)
        if "headcount" in changes and changes["headcount"] < occupied:
            raise ValidationError(f"Kontenjan onaylı personel sayısının ({occupied}) altına düşürülemez")
        if "start_at" in changes and changes["start_at"] <= self.clock.now():
            raise ValidationError("Vardiya başlangıcı geçmiş bir zamana alınamaz")
        normalize = {
            "hourly_rate": Decimal,
            "category": lambda v: v.strip().lower(),
            "title": lambda v: v.strip(),
            "required_skills": lambda v: {x.lower() for x in v},
            "required_documents": lambda v: {x.upper() for x in v},
        }
        backup = {k: getattr(shift, k) for k in changes}
        if "start_at" in changes and "application_deadline" not in changes \
                and shift.application_deadline > changes["start_at"]:
            backup["application_deadline"] = shift.application_deadline
            changes["application_deadline"] = changes["start_at"]   # son başvuru yeni başlangıca çekilir
        for k, v in changes.items():
            setattr(shift, k, normalize.get(k, lambda x: x)(v))
        try:
            shift.__post_init__()      # re-validate invariants
            if shift.application_deadline > shift.start_at:
                raise ValueError("Son başvuru tarihi vardiya başlangıcından sonra olamaz")
        except ValueError as e:
            for k, v in backup.items():
                setattr(shift, k, v)
            raise ValidationError(str(e)) from None
        auto_rejected = []
        with self.store.lock:
            if shift.status == ShiftStatus.OPEN and self.store.occupied_slots(shift.id) >= shift.headcount:
                shift.mark_full()      # kontenjan onaylı kişi sayısına indirildiyse ilan dolar
                for a in self.store.assignments_of_shift(shift.id):
                    if a.status == AssignmentStatus.APPLIED:
                        a.reject(self.clock.now()); auto_rejected.append(a)
        for a in auto_rejected:
            self.bus.publish(ApplicationRejected(occurred_at=self.clock.now(), assignment_id=a.id,
                                                 shift_id=shift.id, worker_id=a.worker_id))
        if shift.status in (ShiftStatus.OPEN, ShiftStatus.FULL) and set(changes) & WORKER_RELEVANT:
            self.bus.publish(ShiftUpdated(occurred_at=self.clock.now(), shift_id=shift.id,
                                          business_id=shift.business_id, changes=tuple(sorted(changes))))
        return shift

    def cancel(self, actor: User, shift_id: str) -> Shift:
        shift = self.store.shifts.get(shift_id)
        self.require_business(actor, shift.business_id)
        now = self.clock.now()
        cancelled = []
        with self.store.lock:
            shift.cancel()
            for a in self.store.assignments_of_shift(shift.id):
                if a.status == AssignmentStatus.APPLIED:
                    a.reject(now)
                elif a.status == AssignmentStatus.ACCEPTED:
                    a.cancel(now)
                    cancelled.append(a)
        # Olaylar kilit dışında yayımlanır (bkz. ApplicationService.accept).
        self.bus.publish(ShiftCancelled(occurred_at=now, shift_id=shift.id, business_id=shift.business_id))
        for a in cancelled:
            self.bus.publish(AssignmentCancelled(occurred_at=now, assignment_id=a.id, shift_id=shift.id,
                                                 worker_id=a.worker_id, by_worker=False))
        return shift

    def start_due_shifts(self) -> list[Shift]:
        """Zamanlanmış iş: başlangıç saati gelen ilanları IN_PROGRESS yapar."""
        now, started = self.clock.now(), []
        for s in self.store.shifts.list(lambda s: s.status in (ShiftStatus.OPEN, ShiftStatus.FULL)):
            if s.start_at <= now:
                s.start(); started.append(s)
        return started

    def send_shift_reminders(self, hours_before: int = 2) -> int:
        """Zamanlanmış iş: başlangıcına `hours_before` saatten az kalan kabul edilmiş vardiyalar için
        çalışana bir kez hatırlatma gönderir (ShiftReminderDue → NotificationService)."""
        now, due = self.clock.now(), []
        with self.store.lock:
            for a in self.store.assignments.list(lambda a: a.status == AssignmentStatus.ACCEPTED and not a.reminder_sent):
                s = self.store.shifts.get(a.shift_id)
                if now < s.start_at <= now + timedelta(hours=hours_before):
                    a.reminder_sent = True
                    due.append((a, s))
        for a, s in due:
            self.bus.publish(ShiftReminderDue(occurred_at=now, assignment_id=a.id, shift_id=s.id, worker_id=a.worker_id))
        return len(due)

    def complete_finished_shifts(self) -> list[Shift]:
        """Zamanlanmış iş: bitiş saati geçmiş ve aktif ataması kalmamış vardiyaları COMPLETED yapar."""
        done = []
        for s in self.store.shifts.list(lambda s: s.status == ShiftStatus.IN_PROGRESS and s.end_at <= self.clock.now()):
            active = [a for a in self.store.assignments_of_shift(s.id)
                      if a.status in (AssignmentStatus.ACCEPTED, AssignmentStatus.CHECKED_IN)]
            if not active:
                s.complete(); done.append(s)
        return done

    def complete_if_done(self, shift_id: str) -> None:
        shift = self.store.shifts.get(shift_id)
        if shift.status != ShiftStatus.IN_PROGRESS:
            return
        active = [a for a in self.store.assignments_of_shift(shift_id)
                  if a.status in (AssignmentStatus.ACCEPTED, AssignmentStatus.CHECKED_IN)]
        if not active and self.clock.now() >= shift.start_at:
            shift.complete()

    # ----------------------------- search (C) --------------------------------- #
    def search(self, f: SearchFilters) -> list[dict]:
        now = self.clock.now()
        rows = []
        for s in self.store.shifts.list(lambda s: s.accepts_applications and s.application_deadline >= now):
            biz = self.store.businesses.get(s.business_id)
            loc = biz.locations[s.location_id]
            if f.city and loc.city.lower() != f.city.lower():
                continue
            if f.district and loc.district.lower() != f.district.lower():
                continue
            if f.category and s.category != f.category.lower():
                continue
            if f.day and s.start_at.date() != f.day:
                continue
            if f.start_after and s.start_at.time() < f.start_after:
                continue
            if f.end_before and (s.end_at.date() > s.start_at.date() or s.end_at.time() > f.end_before):
                continue
            if f.min_hourly_rate is not None and s.hourly_rate < f.min_hourly_rate:
                continue
            if f.skill and f.skill.lower() not in s.required_skills:
                continue
            if f.min_business_rating is not None and biz.rating < f.min_business_rating:
                continue
            dist = None
            if f.near:
                dist = haversine_m(f.near, loc.geofence.center) / 1000
                if f.radius_km is not None and dist > f.radius_km:
                    continue
            rows.append(self._summary(s, biz, loc, dist))
        key = {"start": lambda r: r["start_at"], "rate": lambda r: -r["hourly_rate"],
               "distance": lambda r: r["distance_km"] if r["distance_km"] is not None else 1e9,
               "rating": lambda r: -r["business_rating"]}.get(f.sort, lambda r: r["start_at"])
        return sorted(rows, key=key)

    def _summary(self, s: Shift, biz, loc, dist) -> dict:
        return {"id": s.id, "title": s.title, "category": s.category, "business": biz.name,
                "business_rating": biz.rating, "city": loc.city, "district": loc.district,
                "start_at": s.start_at, "end_at": s.end_at, "hourly_rate": float(s.hourly_rate),
                "open_slots": s.headcount - self.store.occupied_slots(s.id),
                "distance_km": round(dist, 2) if dist is not None else None}

    def detail(self, shift_id: str, actor: User | None = None) -> dict:
        """İlan detayı: çalışma koşulları, tahmini kazanç ve gerekli belgeler.

        Taslak (DRAFT) ilanlar yalnızca sahibi işletme ve platform yöneticisi tarafından görülebilir."""
        s = self.store.shifts.get(shift_id)
        if s.status == ShiftStatus.DRAFT:
            if actor is None:
                raise AccessDenied("Taslak ilan yayımlanmadan görüntülenemez")
            self.require_business(actor, s.business_id)
        biz = self.store.businesses.get(s.business_id)
        loc = biz.locations[s.location_id]
        items = self.calculator.calculate(s.start_at, s.end_at, s.payable_minutes, s.hourly_rate)
        estimate = sum((i.amount for i in items if i.type != LineItemType.PLATFORM_FEE), Decimal(0))
        return {**self._summary(s, biz, loc, None), "description": s.description,
                "business_id": s.business_id, "location_name": loc.name,
                "lat": loc.geofence.center.lat, "lng": loc.geofence.center.lng, "radius_m": loc.geofence.radius_m,
                "headcount": s.headcount,
                "address": loc.address, "status": s.status.value,
                "break_minutes": s.break_minutes, "paid_hours": round(s.payable_minutes / 60, 2),
                "required_skills": sorted(s.required_skills),
                "required_documents": sorted(s.required_documents),
                "application_deadline": s.application_deadline,
                "estimated_earning": float(estimate),
                "estimate_breakdown": [{"type": i.type.value, "amount": float(i.amount), "info": i.description}
                                       for i in items if i.type != LineItemType.PLATFORM_FEE],
                "note": "Tahmini tutardır; kesin ücret işletmenin onayladığı süre üzerinden hesaplanır."}

    def business_shifts(self, actor: User, business_id: str) -> list[Shift]:
        self.require_business(actor, business_id)
        return sorted(self.store.shifts.list(lambda s: s.business_id == business_id), key=lambda s: s.start_at)
