"""Specification pattern – worker eligibility for a shift (Modül D, E, K).

Each rule is a small, independently testable object. Rules can be combined
with ``&``, ``|`` and ``~``. ``evaluate`` returns *all* reasons for failure so
that the mobile app can tell the worker exactly why they cannot apply.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from .entities import Assignment, Document, Shift, User, WorkerProfile, WorkLocation
from .enums import AccountStatus
from .geo import haversine_m


@dataclass
class EligibilityContext:
    """Everything a rule may need; built by the application service."""

    user: User
    profile: WorkerProfile
    shift: Shift
    location: WorkLocation
    documents: list[Document]
    worker_assignments: list[tuple[Assignment, Shift]]   # worker's other active assignments
    occupied_slots: int
    now: datetime


@dataclass
class Result:
    ok: bool
    reasons: list[str] = field(default_factory=list)

    def __bool__(self) -> bool:
        return self.ok


class Specification:
    name = "spec"

    def evaluate(self, ctx: EligibilityContext) -> Result:  # pragma: no cover - abstract
        raise NotImplementedError

    def is_satisfied_by(self, ctx: EligibilityContext) -> bool:
        return self.evaluate(ctx).ok

    def __and__(self, other: "Specification") -> "Specification":
        return AndSpecification(self, other)

    def __or__(self, other: "Specification") -> "Specification":
        return OrSpecification(self, other)

    def __invert__(self) -> "Specification":
        return NotSpecification(self)


class AndSpecification(Specification):
    def __init__(self, *specs: Specification):
        self.specs: list[Specification] = []
        for s in specs:  # flatten nested ANDs for readable reason lists
            self.specs.extend(s.specs if isinstance(s, AndSpecification) else [s])

    def evaluate(self, ctx):
        reasons: list[str] = []
        for spec in self.specs:
            reasons.extend(spec.evaluate(ctx).reasons)
        return Result(not reasons, reasons)


class OrSpecification(Specification):
    def __init__(self, left: Specification, right: Specification):
        self.left, self.right = left, right

    def evaluate(self, ctx):
        a = self.left.evaluate(ctx)
        if a.ok:
            return a
        b = self.right.evaluate(ctx)
        return b if b.ok else Result(False, a.reasons + b.reasons)


class NotSpecification(Specification):
    def __init__(self, spec: Specification):
        self.spec = spec

    def evaluate(self, ctx):
        r = self.spec.evaluate(ctx)
        return Result(False, [f"'{self.spec.name}' koşulu sağlanmamalıdır"]) if r.ok else Result(True)


# ----------------------------- concrete rules ------------------------------ #
class AccountIsActive(Specification):
    name = "hesap_aktif"

    def evaluate(self, ctx):
        if ctx.user.status != AccountStatus.ACTIVE:
            return Result(False, ["Hesabınız aktif değil (onay bekliyor veya askıda)"])
        return Result(True)


class ShiftIsOpenForApplications(Specification):
    name = "ilan_acik"

    def evaluate(self, ctx):
        if not ctx.shift.accepts_applications:
            return Result(False, [f"İlan başvuruya açık değil (durum: {ctx.shift.status.value})"])
        if ctx.now > ctx.shift.application_deadline:
            return Result(False, ["Son başvuru tarihi geçti"])
        return Result(True)


class HasRequiredSkills(Specification):
    name = "beceri"

    def evaluate(self, ctx):
        missing = sorted(ctx.shift.required_skills - ctx.profile.skills)
        if missing:
            return Result(False, [f"Eksik beceri: {', '.join(missing)}"])
        return Result(True)


class HasValidRequiredDocuments(Specification):
    """Required documents must be APPROVED and valid on the shift's end date."""

    name = "belge"

    def evaluate(self, ctx):
        day = ctx.shift.end_at.date()
        valid = {d.doc_type for d in ctx.documents if d.is_valid_on(day)}
        missing = sorted(ctx.shift.required_documents - valid)
        if missing:
            return Result(False, [f"Geçerli/onaylı belge eksik: {', '.join(missing)}"])
        return Result(True)


class NoScheduleConflict(Specification):
    name = "cakisma"

    def evaluate(self, ctx):
        for a, s in ctx.worker_assignments:
            if s.id != ctx.shift.id and not a.is_terminal and s.overlaps(ctx.shift.start_at, ctx.shift.end_at):
                return Result(False, [f"'{s.title}' vardiyası ile saat çakışması var"])
        return Result(True)


class NotAlreadyApplied(Specification):
    name = "tekrar_basvuru"

    def evaluate(self, ctx):
        for a, s in ctx.worker_assignments:
            if s.id == ctx.shift.id:   # DB: UNIQUE (shift_id, worker_id)
                return Result(False, ["Bu vardiyaya daha önce başvurdunuz"])
        return Result(True)


class CapacityAvailable(Specification):
    name = "kontenjan"

    def evaluate(self, ctx):
        if ctx.occupied_slots >= ctx.shift.headcount:
            return Result(False, ["Kontenjan dolu"])
        return Result(True)


class WithinAvailability(Specification):
    """Worker declared availability must cover the shift (çalışma koşulu uygunluğu)."""

    name = "musaitlik"

    def evaluate(self, ctx):
        if not ctx.profile.availability:      # boş = her zaman müsait
            return Result(True)
        if any(w.covers(ctx.shift.start_at, ctx.shift.end_at) for w in ctx.profile.availability):
            return Result(True)
        return Result(False, ["Vardiya saatleri belirttiğiniz müsaitlik aralıklarının dışında"])


class WithinTravelDistance(Specification):
    name = "mesafe"

    def evaluate(self, ctx):
        km = haversine_m(ctx.profile.home, ctx.location.geofence.center) / 1000
        if km > ctx.profile.max_travel_km:
            return Result(False, [f"İş yeri tercih edilen mesafenin dışında ({km:.1f} km)"])
        return Result(True)


def application_eligibility() -> Specification:
    """Composite rule used when a worker applies to a shift (Modül E)."""
    return (
        AccountIsActive() & ShiftIsOpenForApplications() & NotAlreadyApplied()
        & HasRequiredSkills() & HasValidRequiredDocuments() & NoScheduleConflict()
        & CapacityAvailable() & WithinAvailability()
    )


def acceptance_eligibility() -> Specification:
    """Re-checked when the business accepts an applicant (documents may have expired since)."""
    return AccountIsActive() & HasRequiredSkills() & HasValidRequiredDocuments() \
        & NoScheduleConflict() & CapacityAvailable()


def backup_eligibility() -> Specification:
    """Candidate filter for automatic backup offers (Modül K): skill, document, time, location."""
    return (
        AccountIsActive() & NotAlreadyApplied() & HasRequiredSkills()
        & HasValidRequiredDocuments() & NoScheduleConflict() & WithinTravelDistance()
    )
