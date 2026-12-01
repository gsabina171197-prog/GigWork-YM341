"""Modül M (işletme raporlama) ve Modül N (platform istatistikleri, yönetim)."""
from __future__ import annotations

from collections import Counter
from datetime import date
from decimal import Decimal

from ..domain.entities import Complaint, User
from ..domain.enums import (
    AccountStatus,
    AssignmentStatus,
    ComplaintStatus,
    DocumentStatus,
    Role,
    ShiftStatus,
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

    # ------------------------------ listeler (yönetim paneli) ------------------------------ #
    def list_documents(self, actor: User, status: str | None = "PENDING") -> list[dict]:
        self.require_role(actor, Role.PLATFORM_ADMIN)
        rows = []
        for d in self.store.documents.list(lambda d: status is None or d.status.value == status):
            rows.append({"id": d.id, "worker": self.store.users.get(d.worker_id).full_name, "worker_id": d.worker_id,
                         "doc_type": d.doc_type, "expires_at": d.expires_at, "status": d.status.value,
                         "file_ref": d.file_ref})
        return rows

    def list_businesses(self, actor: User) -> list[dict]:
        self.require_role(actor, Role.PLATFORM_ADMIN)
        out = []
        for b in self.store.businesses.list():
            admins = self.store.users.list(lambda u: u.business_id == b.id)
            out.append({"id": b.id, "name": b.name, "sector": b.sector, "status": b.status.value,
                        "contact": b.contact_person, "email": admins[0].email if admins else "",
                        "locations": len(b.locations), "rating": b.rating,
                        "shifts": len(self.store.shifts.list(lambda s: s.business_id == b.id))})
        return sorted(out, key=lambda x: (x["status"] != "PENDING_REVIEW", x["name"]))

    def list_users(self, actor: User) -> list[dict]:
        self.require_role(actor, Role.PLATFORM_ADMIN)
        return [{"id": u.id, "name": u.full_name, "email": u.email, "role": u.role.value, "status": u.status.value}
                for u in self.store.users.list()]

    def list_payments(self, actor: User) -> list[dict]:
        self.require_role(actor, Role.PLATFORM_ADMIN)
        rows = []
        for p in sorted(self.store.payments.list(), key=lambda p: p.created_at, reverse=True):
            rows.append({"id": p.id, "worker": self.store.users.get(p.worker_id).full_name,
                         "business": self.store.businesses.get(p.business_id).name, "work_date": p.work_date,
                         "worker_amount": str(p.worker_amount), "service_fee": str(p.service_fee),
                         "status": p.status.value, "reference": p.reference})
        return rows

    def list_disputes(self, actor: User) -> list[dict]:
        self.require_role(actor, Role.PLATFORM_ADMIN)
        from ..domain.enums import AssignmentStatus
        rows = []
        for a in self.store.assignments.list(lambda a: a.status == AssignmentStatus.DISPUTED):
            s = self.store.shifts.get(a.shift_id)
            rows.append({"assignment_id": a.id, "shift": s.title, "business": self.store.businesses.get(s.business_id).name,
                         "worker": self.store.users.get(a.worker_id).full_name, "note": a.approval_note,
                         "check_in_at": a.attendance.check_in_at, "check_out_at": a.attendance.check_out_at,
                         "planned_minutes": s.payable_minutes, "flags": sorted(f.value for f in a.attendance.flags)})
        return rows

    def list_complaints(self, actor: User) -> list[dict]:
        self.require_role(actor, Role.PLATFORM_ADMIN)
        return [{"id": c.id, "by": self.store.users.get(c.raised_by).full_name, "subject": c.subject,
                 "description": c.description, "status": c.status.value, "resolution": c.resolution,
                 "created_at": c.created_at} for c in sorted(self.store.complaints.list(), key=lambda c: c.created_at, reverse=True)]
