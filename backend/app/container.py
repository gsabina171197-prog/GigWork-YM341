"""Composition root – wires repositories, event bus, strategies and services.

Dependency Inversion: services receive their collaborators here; swapping the
in-memory store for the PostgreSQL adapter or the in-process bus for a broker
requires updating the infrastructure/composition boundary. v1.3 loads and saves
the current Store via the HTTP transaction adapter; domain services are unchanged.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .application.account_service import AccountService
from .application.application_service import ApplicationService
from .application.attendance_service import AttendancePolicy, AttendanceService
from .application.backup_service import BackupPolicy, BackupService
from .application.notification_service import NotificationService
from .application.payroll_service import PayrollService
from .application.rating_service import RatingService
from .application.reporting_service import AdminService, ReportingService
from .application.shift_service import ShiftService
from .domain.pricing import PayCalculator, PayRuleConfig
from .infrastructure.event_bus import EventBus
from .infrastructure.repositories import Clock, Store


@dataclass
class Container:
    store: Store
    bus: EventBus
    clock: Clock
    calculator: PayCalculator
    accounts: AccountService
    shifts: ShiftService
    applications: ApplicationService
    attendance: AttendanceService
    payroll: PayrollService
    backups: BackupService
    ratings: RatingService
    notifications: NotificationService
    reports: ReportingService
    admin: AdminService


def build_container(now: datetime | None = None, pay_rules: PayRuleConfig | None = None,
                    attendance_policy: AttendancePolicy | None = None,
                    backup_policy: BackupPolicy | None = None) -> Container:
    store, bus, clock = Store(), EventBus(), Clock(now)
    calc = PayCalculator(pay_rules)
    # Observer registration order = reaction order for the same event.
    payroll = PayrollService(store, bus, clock, calc)
    backups = BackupService(store, bus, clock, backup_policy)
    notifications = NotificationService(store, bus, clock)
    return Container(
        store=store, bus=bus, clock=clock, calculator=calc,
        accounts=AccountService(store, bus, clock),
        shifts=ShiftService(store, bus, clock, calc),
        applications=ApplicationService(store, bus, clock),
        attendance=AttendanceService(store, bus, clock, attendance_policy),
        payroll=payroll, backups=backups,
        ratings=RatingService(store, bus, clock),
        notifications=notifications,
        reports=ReportingService(store, bus, clock),
        admin=AdminService(store, bus, clock, calc),
    )


def run_scheduled_jobs(c: Container) -> dict:
    """Üretimde zamanlayıcının (ör. her 5 dk) çalıştırdığı işler; demo saatinde de tetiklenir."""
    reminders = c.shifts.send_shift_reminders()
    started = c.shifts.start_due_shifts()
    sweep = c.attendance.sweep()
    expired = c.backups.expire_offers()
    completed = c.shifts.complete_finished_shifts()
    docs = c.accounts.scan_expiring_documents()
    return {"reminders": reminders, "started_shifts": len(started), **sweep, "expired_offers": expired,
            "completed_shifts": len(completed), "expiring_documents": len(docs)}
