"""Modül J – karşılıklı puanlama ve güven."""
from __future__ import annotations

from ..domain.entities import Rating, User
from ..domain.enums import AssignmentStatus, RatingDirection, Role
from ..domain.errors import ValidationError
from .base import Service

CRITERIA = {
    RatingDirection.BUSINESS_TO_WORKER: ("zamaninda_gelme", "gorev_tamamlama", "disiplin"),
    RatingDirection.WORKER_TO_BUSINESS: ("calisma_kosullari", "ilan_dogrulugu", "iletisim"),
}
RATEABLE = {AssignmentStatus.HOURS_APPROVED, AssignmentStatus.PAYMENT_RECORDED}


class RatingService(Service):
    def rate(self, actor: User, assignment_id: str, criteria: dict[str, int], comment: str = "") -> Rating:
        a = self.store.assignments.get(assignment_id)
        shift = self.store.shifts.get(a.shift_id)
        if actor.role == Role.WORKER:
            self.require_self(actor, a.worker_id)
            direction, ratee = RatingDirection.WORKER_TO_BUSINESS, shift.business_id
        else:
            self.require_business(actor, shift.business_id)
            direction, ratee = RatingDirection.BUSINESS_TO_WORKER, a.worker_id
        if a.status not in RATEABLE:
            raise ValidationError("Yalnızca tamamlanan (saatleri onaylanmış) vardiyalar değerlendirilebilir")
        if self.store.ratings.list(lambda r: r.assignment_id == a.id and r.direction == direction):
            raise ValidationError("Bu vardiya için zaten değerlendirme yaptınız")
        expected = set(CRITERIA[direction])
        if set(criteria) != expected:
            raise ValidationError(f"Değerlendirme ölçütleri: {', '.join(CRITERIA[direction])}")
        if any(not 1 <= v <= 5 for v in criteria.values()):
            raise ValidationError("Puanlar 1–5 yıldız arasında olmalıdır")
        if len(comment) > 500:
            raise ValidationError("Yorum en fazla 500 karakter olabilir")
        stars = round(sum(criteria.values()) / len(criteria))
        r = self.store.ratings.add(Rating(a.id, direction, actor.id, ratee, stars, dict(criteria),
                                          comment.strip(), self.clock.now()))
        if direction == RatingDirection.BUSINESS_TO_WORKER:
            p = self.store.workers.get(ratee)
        else:
            p = self.store.businesses.get(ratee)
        p.rating_sum += stars
        p.rating_count += 1
        return r

    def ratings_of(self, ratee_id: str) -> list[Rating]:
        return sorted(self.store.ratings.list(lambda r: r.ratee_id == ratee_id), key=lambda r: r.created_at, reverse=True)
