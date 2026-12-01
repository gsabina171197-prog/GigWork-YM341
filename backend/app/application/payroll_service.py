"""Modül H (ücret hesaplama) ve Modül I (günlük ödeme ve kazanç takibi).

Observers of the pay chain:
    HoursApproved      → EarningsHandler  → EarningsCalculated
    EarningsCalculated → PaymentHandler   → PaymentRecordCreated
Both handlers are idempotent: re-delivery of the same event never creates a
second earnings / payment record for an assignment (DB: UNIQUE(assignment_id)).
Gerçek para transferi yapılmaz; ödeme kaydı ve durum simülasyonu tutulur.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from ..domain.entities import EarningsRecord, PaymentRecord, User
from ..domain.enums import AssignmentStatus, PaymentStatus, Role
from ..domain.events import (
    EarningsCalculated,
    HoursApproved,
    PaymentRecordCreated,
    PaymentStatusChanged,
)
from ..domain.pricing import PayCalculator
from .base import Service


class PayrollService(Service):
    def __init__(self, store, bus, clock, calculator: PayCalculator):
        super().__init__(store, bus, clock)
        self.calculator = calculator
        bus.subscribe(HoursApproved, self.on_hours_approved)
        bus.subscribe(EarningsCalculated, self.on_earnings_calculated)

    # ------------------------------ observers --------------------------------- #
    def on_hours_approved(self, e: HoursApproved) -> None:
        with self.store.lock:
            if self.store.earnings.list(lambda r: r.assignment_id == e.assignment_id):
                return  # idempotent
            shift = self.store.shifts.get(e.shift_id)
            a = self.store.assignments.get(e.assignment_id)
            # Zaman kategorileri (gece/hafta sonu) planlanan aralık üzerinden belirlenir;
            # ödenen dakika = işletmenin onayladığı dakika.
            items = self.calculator.calculate(shift.start_at, shift.end_at, e.approved_minutes, shift.hourly_rate)
            rec = self.store.earnings.add(EarningsRecord(
                a.id, shift.id, a.worker_id, shift.business_id, shift.start_at.date(), items,
                self.clock.now(), self.calculator.cfg.version))
        self.bus.publish(EarningsCalculated(
            occurred_at=self.clock.now(), earnings_id=rec.id, assignment_id=a.id, worker_id=a.worker_id,
            business_id=shift.business_id, worker_amount=str(rec.worker_earning), service_fee=str(rec.platform_fee)))

    def on_earnings_calculated(self, e: EarningsCalculated) -> None:
        with self.store.lock:
            if self.store.payments.list(lambda p: p.assignment_id == e.assignment_id):
                return  # idempotent
            rec = self.store.earnings.get(e.earnings_id)
            pay = self.store.payments.add(PaymentRecord(
                rec.assignment_id, rec.id, rec.worker_id, rec.business_id, rec.work_date,
                rec.worker_earning, rec.platform_fee, self.clock.now()))
            pay.status_history.append((pay.status.value, pay.created_at))
            a = self.store.assignments.get(rec.assignment_id)
            a.record_payment(self.clock.now())       # State: HOURS_APPROVED → PAYMENT_RECORDED
            self.store.workers.get(a.worker_id).completed_shifts += 1
        self.bus.publish(PaymentRecordCreated(occurred_at=self.clock.now(), payment_id=pay.id,
                                              assignment_id=pay.assignment_id, worker_id=pay.worker_id,
                                              business_id=pay.business_id, worker_amount=str(pay.worker_amount)))

    # ---------------------- payment status simulation ------------------------- #
    def update_payment_status(self, actor: User, payment_id: str, status: PaymentStatus) -> PaymentRecord:
        self.require_role(actor, Role.PLATFORM_ADMIN)
        pay = self.store.payments.get(payment_id)
        pay.move_to(status, self.clock.now())
        self.bus.publish(PaymentStatusChanged(occurred_at=self.clock.now(), payment_id=pay.id,
                                              worker_id=pay.worker_id, status=status.value))
        return pay

    def run_daily_payout_simulation(self, day: date) -> list[PaymentRecord]:
        """Günlük ödeme simülasyonu: o güne ait PENDING kayıtları PROCESSING → PAID yapar."""
        done = []
        for p in self.store.payments.list(lambda p: p.work_date == day and p.status == PaymentStatus.PENDING):
            p.move_to(PaymentStatus.PROCESSING, self.clock.now())
            p.move_to(PaymentStatus.PAID, self.clock.now())
            self.bus.publish(PaymentStatusChanged(occurred_at=self.clock.now(), payment_id=p.id,
                                                  worker_id=p.worker_id, status=p.status.value))
            done.append(p)
        return done

    # ------------------------------- queries ---------------------------------- #
    def earnings_breakdown(self, actor: User, assignment_id: str) -> dict:
        rec = next(iter(self.store.earnings.list(lambda r: r.assignment_id == assignment_id)), None)
        a = self.store.assignments.get(assignment_id)
        if actor.role == Role.WORKER:
            self.require_self(actor, a.worker_id)
        else:
            self.require_business(actor, self.store.shifts.get(a.shift_id).business_id)
        if rec is None:
            return {"assignment_id": assignment_id, "status": a.status.value, "line_items": []}
        items = rec.line_items
        if actor.role == Role.WORKER:   # çalışan hizmet bedelini görmez
            items = [i for i in items if i.type.value != "PLATFORM_FEE"]
        return {"assignment_id": assignment_id, "status": a.status.value, "rule_version": rec.rule_version,
                "line_items": [{"type": i.type.value, "minutes": i.minutes, "rate": str(i.rate),
                                "amount": str(i.amount), "description": i.description} for i in items],
                "worker_earning": str(rec.worker_earning),
                **({} if actor.role == Role.WORKER else {"platform_fee": str(rec.platform_fee),
                                                          "business_total": str(rec.business_total)})}

    def worker_dashboard(self, actor: User, worker_id: str) -> dict:
        """Çalışan: günlük kazanç, onay bekleyen saatler, ödeme geçmişi."""
        self.require_self(actor, worker_id)
        daily: dict[str, Decimal] = defaultdict(Decimal)
        for p in self.store.payments.list(lambda p: p.worker_id == worker_id):
            daily[p.work_date.isoformat()] += p.worker_amount
        pending_minutes = 0
        for a, s in self.store.worker_assignments(worker_id):
            if a.status in (AssignmentStatus.COMPLETED, AssignmentStatus.DISPUTED):
                pending_minutes += max(0, s.payable_minutes)
        history = sorted(self.store.payments.list(lambda p: p.worker_id == worker_id),
                         key=lambda p: p.created_at, reverse=True)
        return {
            "daily_earnings": {k: str(v) for k, v in sorted(daily.items(), reverse=True)},
            "pending_approval_hours": round(pending_minutes / 60, 2),
            "total_paid": str(sum((p.worker_amount for p in history if p.status == PaymentStatus.PAID), Decimal(0))),
            "payments": [{"id": p.id, "date": p.work_date.isoformat(), "amount": str(p.worker_amount),
                          "status": p.status.value, "reference": p.reference} for p in history],
        }

    def business_fee_report(self, actor: User, business_id: str, start: date, end: date) -> dict:
        """İşletme bazlı hizmet bedeli raporu (günlük kırılım)."""
        self.require_business(actor, business_id)
        rows: dict[str, dict[str, Decimal]] = {}
        d = start
        while d <= end:
            rows[d.isoformat()] = {"labor": Decimal(0), "fee": Decimal(0)}
            d += timedelta(days=1)
        for p in self.store.payments.list(lambda p: p.business_id == business_id and start <= p.work_date <= end):
            r = rows[p.work_date.isoformat()]
            r["labor"] += p.worker_amount
            r["fee"] += p.service_fee
        return {k: {"labor_cost": str(v["labor"]), "service_fee": str(v["fee"]),
                    "total": str(v["labor"] + v["fee"])} for k, v in rows.items()}
