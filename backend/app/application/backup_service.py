"""Modül K – yedek çalışan eşleştirme ve süreli otomatik teklif.

Observer: NoShowRecorded / AssignmentCancelled → open_backup_search()
Eşleştirme: backup_eligibility() spesifikasyonu (beceri, belge, zaman, konum)
+ puanlama (puan, güvenilirlik, mesafe). Teklifler dalgalar halinde gönderilir.
Tek kontenjana yalnızca bir çalışan atanır: kabul işlemi kilit altında
"boş kontenjan var mı?" kontrolü yapar (DB: SELECT … FOR UPDATE + kısmi unique index).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

from ..domain.entities import Assignment, BackupOffer, User
from ..domain.enums import AccountStatus, OfferStatus, Role, ShiftStatus
from ..domain.errors import ConflictError, EligibilityError, ValidationError
from ..domain.events import (
    AssignmentCancelled,
    BackupOfferAccepted,
    BackupOfferSent,
    BackupSearchExhausted,
    NoShowRecorded,
)
from ..domain.geo import haversine_m
from ..domain.specifications import EligibilityContext, backup_eligibility
from .base import Service


@dataclass(frozen=True)
class BackupPolicy:
    offers_per_wave: int = 3
    offer_ttl_min: int = 15
    w_rating: float = 0.4
    w_reliability: float = 0.35
    w_distance: float = 0.25


class BackupService(Service):
    def __init__(self, store, bus, clock, policy: BackupPolicy | None = None):
        super().__init__(store, bus, clock)
        self.policy = policy or BackupPolicy()
        bus.subscribe(NoShowRecorded, lambda e: self.open_backup_search(e.shift_id, e.assignment_id))
        bus.subscribe(AssignmentCancelled, lambda e: self.open_backup_search(e.shift_id, e.assignment_id))

    # ----------------------------- matching ----------------------------------- #
    def rank_candidates(self, shift_id: str) -> list[tuple[str, float, list[str]]]:
        shift = self.store.shifts.get(shift_id)
        loc = self.store.businesses.get(shift.business_id).locations[shift.location_id]
        spec, now = backup_eligibility(), self.clock.now()
        occupied = self.store.occupied_slots(shift_id)
        offered = {o.worker_id for o in self.store.offers.list(lambda o: o.shift_id == shift_id)}
        ranked = []
        for user in self.store.users.list(lambda u: u.role == Role.WORKER and u.status == AccountStatus.ACTIVE):
            if user.id in offered:
                continue
            profile = self.store.workers.get(user.id)
            ctx = EligibilityContext(user, profile, shift, loc,
                                     self.store.documents.list(lambda d, uid=user.id: d.worker_id == uid),
                                     self.store.worker_assignments(user.id), occupied, now)
            if not spec.is_satisfied_by(ctx):
                continue
            km = haversine_m(profile.home, loc.geofence.center) / 1000
            p = self.policy
            score = (p.w_rating * (profile.rating / 5 if profile.rating_count else 0.6)
                     + p.w_reliability * profile.reliability
                     + p.w_distance * max(0.0, 1 - km / max(profile.max_travel_km, 0.1)))
            ranked.append((user.id, round(score, 4), [f"{km:.1f} km", f"puan {profile.rating}"]))
        return sorted(ranked, key=lambda r: -r[1])

    def open_backup_search(self, shift_id: str, replaced_assignment_id: str) -> list[BackupOffer]:
        shift = self.store.shifts.get(shift_id)
        now = self.clock.now()
        if shift.status not in (ShiftStatus.OPEN, ShiftStatus.FULL, ShiftStatus.IN_PROGRESS) or now >= shift.end_at:
            return []
        if self.store.occupied_slots(shift_id) >= shift.headcount:
            return []
        ranked = self.rank_candidates(shift_id)[: self.policy.offers_per_wave]
        if not ranked:
            self.bus.publish(BackupSearchExhausted(occurred_at=now, shift_id=shift_id, business_id=shift.business_id))
            return []
        expires = min(now + timedelta(minutes=self.policy.offer_ttl_min), shift.end_at)
        offers = []
        for worker_id, score, _ in ranked:
            o = self.store.offers.add(BackupOffer(shift_id, worker_id, replaced_assignment_id, score, now, expires))
            offers.append(o)
            self.bus.publish(BackupOfferSent(occurred_at=now, offer_id=o.id, shift_id=shift_id,
                                             worker_id=worker_id, expires_at=expires))
        return offers

    # ----------------------------- accept / decline --------------------------- #
    def accept_offer(self, actor: User, offer_id: str) -> Assignment:
        with self.store.lock:  # kritik bölge: tek kontenjan → tek çalışan
            offer = self.store.offers.get(offer_id)
            self.require_self(actor, offer.worker_id)
            now = self.clock.now()
            if offer.status != OfferStatus.PENDING:
                raise ConflictError(f"Teklif artık geçerli değil ({offer.status.value})")
            if offer.is_expired(now):
                offer.status = OfferStatus.EXPIRED
                raise ConflictError("Teklifin süresi doldu")
            shift = self.store.shifts.get(offer.shift_id)
            if self.store.occupied_slots(shift.id) >= shift.headcount:
                offer.status = OfferStatus.SUPERSEDED
                raise ConflictError("Kontenjan başka bir çalışan tarafından dolduruldu")
            loc = self.store.businesses.get(shift.business_id).locations[shift.location_id]
            ctx = EligibilityContext(actor, self.store.workers.get(actor.id), shift, loc,
                                     self.store.documents.list(lambda d: d.worker_id == actor.id),
                                     self.store.worker_assignments(actor.id),
                                     self.store.occupied_slots(shift.id), now)
            result = backup_eligibility().evaluate(ctx)
            if not result:
                offer.status = OfferStatus.DECLINED
                raise EligibilityError("Uygunluk koşulları artık sağlanmıyor", details=result.reasons)
            a = Assignment(shift.id, actor.id, now, via_backup_offer=True)
            a.history.append((a.status.value, now))
            a.accept(now)
            self.store.assignments.add(a)
            offer.status = OfferStatus.ACCEPTED
            for other in self.store.offers.list(lambda o: o.shift_id == shift.id and o.status == OfferStatus.PENDING
                                                and o.replaced_assignment_id == offer.replaced_assignment_id):
                other.status = OfferStatus.SUPERSEDED
            if shift.status == ShiftStatus.OPEN and self.store.occupied_slots(shift.id) >= shift.headcount:
                shift.mark_full()
        self.bus.publish(BackupOfferAccepted(occurred_at=now, offer_id=offer.id, shift_id=shift.id,
                                             worker_id=actor.id, assignment_id=a.id))
        return a

    def decline_offer(self, actor: User, offer_id: str) -> BackupOffer:
        offer = self.store.offers.get(offer_id)
        self.require_self(actor, offer.worker_id)
        if offer.status != OfferStatus.PENDING:
            raise ValidationError("Teklif yanıtlanamaz")
        offer.status = OfferStatus.DECLINED
        self._next_wave_if_needed(offer)
        return offer

    def expire_offers(self) -> int:
        """Zamanlanmış iş: süresi dolan teklifleri kapatır, gerekirse sonraki dalgayı başlatır."""
        now, n = self.clock.now(), 0
        for o in self.store.offers.list(lambda o: o.status == OfferStatus.PENDING and o.is_expired(now)):
            o.status = OfferStatus.EXPIRED; n += 1
            self._next_wave_if_needed(o)
        return n

    def _next_wave_if_needed(self, offer: BackupOffer) -> None:
        pending = self.store.offers.list(lambda o: o.replaced_assignment_id == offer.replaced_assignment_id
                                         and o.status == OfferStatus.PENDING)
        accepted = self.store.offers.list(lambda o: o.replaced_assignment_id == offer.replaced_assignment_id
                                          and o.status == OfferStatus.ACCEPTED)
        if not pending and not accepted:
            self.open_backup_search(offer.shift_id, offer.replaced_assignment_id)

    def my_offers(self, actor: User) -> list[BackupOffer]:
        self.require_role(actor, Role.WORKER)
        now = self.clock.now()   # zamanlanmış iş henüz çalışmadıysa süresi geçen teklifler gösterilmez
        return self.store.offers.list(lambda o: o.worker_id == actor.id and o.status == OfferStatus.PENDING
                                      and not o.is_expired(now))
