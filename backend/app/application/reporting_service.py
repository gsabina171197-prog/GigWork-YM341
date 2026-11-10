"""Modül M (işletme raporlama) ve Modül N (platform istatistikleri, yönetim)."""
from __future__ import annotations

from collections import Counter
from datetime import date
from decimal import Decimal

from ..domain.entities import Complaint, User
from ..domain.enums import (
    AccountStatus, AssignmentStatus, ComplaintStatus, DocumentStatus, Role, ShiftStatus,
)
from ..domain.errors import ValidationError
from ..domain.pricing import PayCalculator, PayRuleConfig
from .base import Service

WORKED = {AssignmentStatus.COMPLETED, AssignmentStatus.DISPUTED, AssignmentStatus.HOURS_APPROVED,
          AssignmentStatus.PAYMENT_RECORDED}


class ReportingService(Service):
    def business_report(self, actor: User, business_id: str, start: date, end: date) -> dict:
        self.require_business(actor, business_id)
        shifts = self.store.shifts.list(lambda s: s.business_id == business_id and start <= s.start_at.date() <= end)
        ids = {s.id for s in shifts}
        assigns = self.store.assignments.list(lambda a: a.shift_id in ids)
        slots = sum(s.headcount for s in shifts if s.status != ShiftStatus.CANCELLED)
        filled = sum(1 for a in assigns if a.status in WORKED)
        no_show = sum(1 for a in assigns if a.status == AssignmentStatus.NO_SHOW)
        backups = sum(1 for a in assigns if a.via_backup_offer)
        earnings = self.store.earnings.list(lambda r: r.shift_id in ids)
        labor = sum((r.worker_earning for r in earnings), Decimal(0))
        fee = sum((r.platform_fee for r in earnings), Decimal(0))
        minutes = sum((a.approved_minutes or 0) for a in assigns
                      if a.status in (AssignmentStatus.HOURS_APPROVED, AssignmentStatus.PAYMENT_RECORDED))
        status_count = Counter(s.status.value for s in shifts)
        top = Counter()
        for a in assigns:
            if a.status in WORKED:
                top[a.worker_id] += 1
        return {
            "period": [start.isoformat(), end.isoformat()],
            "shifts": {"total": len(shifts), "open": status_count.get("OPEN", 0) + status_count.get("FULL", 0),
                       "completed": status_count.get("COMPLETED", 0), "cancelled": status_count.get("CANCELLED", 0)},
            "fill_rate": round(filled / slots, 3) if slots else 0.0,     # karşılanma oranı
            "approved_hours": round(minutes / 60, 2),
            "no_show": no_show,
            "no_show_rate": round(no_show / (filled + no_show), 3) if filled + no_show else 0.0,
            "backup_fills": backups,
            "labor_cost": str(labor), "service_fee": str(fee), "total_cost": str(labor + fee),
            "business_rating": self.store.businesses.get(business_id).rating,
            "top_workers": [{"worker": self.store.users.get(w).full_name, "shifts": n,
                             "rating": self.store.workers.get(w).rating} for w, n in top.most_common(5)],
        }

    def platform_stats(self, actor: User) -> dict:
        self.require_role(actor, Role.PLATFORM_ADMIN)
        earnings = self.store.earnings.list()
        return {
            "workers": len(self.store.workers),
            "businesses": len(self.store.businesses),
            "pending_business_reviews": len(self.store.businesses.list(lambda b: b.status == AccountStatus.PENDING_REVIEW)),
            "pending_documents": len(self.store.documents.list(lambda d: d.status == DocumentStatus.PENDING)),
            "shifts_by_status": dict(Counter(s.status.value for s in self.store.shifts.list())),
            "approved_hours": round(sum((a.approved_minutes or 0) for a in self.store.assignments.list()) / 60, 2),
            "gross_labor": str(sum((r.worker_earning for r in earnings), Decimal(0))),
            "platform_revenue": str(sum((r.platform_fee for r in earnings), Decimal(0))),
            "open_complaints": len(self.store.complaints.list(lambda c: c.status == ComplaintStatus.OPEN)),
            "event_failures": len(self.bus.failures),
        }


class AdminService(Service):
    def __init__(self, store, bus, clock, calculator: PayCalculator):
        super().__init__(store, bus, clock)
        self.calculator = calculator

    def review_business(self, actor: User, business_id: str, approve: bool) -> None:
        self.require_role(actor, Role.PLATFORM_ADMIN)
        biz = self.store.businesses.get(business_id)
        status = AccountStatus.ACTIVE if approve else AccountStatus.SUSPENDED
        biz.status = status
        for u in self.store.users.list(lambda u: u.business_id == business_id):
            u.status = status

    def set_account_status(self, actor: User, user_id: str, status: AccountStatus) -> User:
        self.require_role(actor, Role.PLATFORM_ADMIN)
        u = self.store.users.get(user_id)
        if u.role == Role.PLATFORM_ADMIN:
            raise ValidationError("Platform yöneticisi hesabı bu uç noktadan değiştirilemez")
        u.status = status
        return u

    def update_pay_rules(self, actor: User, **changes) -> PayRuleConfig:
        """Ücret kuralları sürümlenir; geçmiş kazanç kayıtları kendi sürümünü saklar."""
        self.require_role(actor, Role.PLATFORM_ADMIN)
        cur = self.calculator.cfg
        allowed = {"platform_fee_per_hour", "night_premium_rate", "weekend_premium_rate", "stack_premiums"}
        if set(changes) - allowed:
            raise ValidationError("Geçersiz ücret kuralı alanı")
        new_version = f"{cur.version}.{len(self.bus.log) + 1}"
        params = {**cur.__dict__, **{k: (Decimal(str(v)) if k != "stack_premiums" else bool(v)) for k, v in changes.items()},
                  "version": new_version}
        self.calculator.cfg = PayRuleConfig(**params)
        return self.calculator.cfg

    def file_complaint(self, actor: User, subject: str, description: str, assignment_id: str | None = None) -> Complaint:
        if assignment_id:
            a = self.store.assignments.get(assignment_id)
            shift = self.store.shifts.get(a.shift_id)
            if actor.role == Role.WORKER:
                self.require_self(actor, a.worker_id)
            else:
                self.require_business(actor, shift.business_id)
        return self.store.complaints.add(Complaint(actor.id, subject, description, self.clock.now(), assignment_id))

    def resolve_complaint(self, actor: User, complaint_id: str, accept: bool, resolution: str) -> Complaint:
        self.require_role(actor, Role.PLATFORM_ADMIN)
        c = self.store.complaints.get(complaint_id)
        if c.status != ComplaintStatus.OPEN:
            raise ValidationError("Şikâyet zaten sonuçlandırılmış")
        c.status = ComplaintStatus.RESOLVED if accept else ComplaintStatus.REJECTED
        c.resolution = resolution
        return c

    def audit_log(self, actor: User, limit: int = 100) -> list[dict]:
        """İşlem kayıtları: yayımlanan tüm olaylar (append-only)."""
        self.require_role(actor, Role.PLATFORM_ADMIN)
        return [{"event_id": e.event_id, "name": e.name, "at": e.occurred_at.isoformat(),
                 "data": {k: str(v) for k, v in e.__dict__.items() if k not in ("event_id", "occurred_at")}}
                for e in self.bus.log[-limit:]][::-1]
