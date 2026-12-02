"""Pydantic request/response models (OpenAPI dokümantasyonu bu şemalardan üretilir)."""
from __future__ import annotations

from datetime import date, datetime, time
from decimal import Decimal

from pydantic import BaseModel, Field, conint, field_validator

from ..domain.enums import AccountStatus, PaymentStatus
from zoneinfo import ZoneInfo


def local_datetime(value: datetime | None) -> datetime | None:
    """Convert offset-aware input to the domain’s Istanbul wall clock."""
    if value is not None and value.tzinfo is not None:
        return value.astimezone(ZoneInfo("Europe/Istanbul")).replace(tzinfo=None)
    return value


class LoginIn(BaseModel):
    email: str
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class Point(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    accuracy_m: float = Field(10.0, ge=0)


class AvailabilityIn(BaseModel):
    weekday: conint(ge=0, le=6)
    start: time
    end: time


class WorkerRegisterIn(BaseModel):
    email: str
    password: str = Field(min_length=8)
    full_name: str
    phone: str = ""
    city: str
    district: str
    home: Point
    experience_years: int = Field(0, ge=0, le=60)
    skills: list[str] = []
    availability: list[AvailabilityIn] = []
    max_travel_km: float = Field(15.0, gt=0, le=200)


class WorkerProfilePatch(BaseModel):
    """Çalışan profili kısmi güncelleme (FR-02). Gönderilmeyen alanlar değişmez."""
    city: str | None = None
    district: str | None = None
    home: Point | None = None
    experience_years: int | None = Field(None, ge=0, le=60)
    skills: list[str] | None = None
    availability: list[AvailabilityIn] | None = None
    max_travel_km: float | None = Field(None, gt=0, le=200)


class BusinessRegisterIn(BaseModel):
    email: str
    password: str = Field(min_length=8)
    full_name: str
    phone: str = ""
    business_name: str
    sector: str


class LocationIn(BaseModel):
    name: str
    address: str
    city: str
    district: str
    center: Point
    radius_m: float = Field(150, ge=30, le=2000)


class ShiftIn(BaseModel):
    location_id: str
    title: str = Field(min_length=3, max_length=120)
    category: str
    description: str = ""
    start_at: datetime
    end_at: datetime
    headcount: conint(ge=1, le=500)
    hourly_rate: Decimal = Field(gt=0)
    break_minutes: conint(ge=0) = 0
    required_skills: list[str] = []
    required_documents: list[str] = []
    application_deadline: datetime | None = None
    publish: bool = False

    _normalize_dates = field_validator("start_at", "end_at", "application_deadline")(local_datetime)


class ShiftPatch(BaseModel):
    title: str | None = Field(None, min_length=3, max_length=120)
    description: str | None = None
    start_at: datetime | None = None
    end_at: datetime | None = None
    headcount: int | None = Field(None, ge=1, le=500)
    hourly_rate: Decimal | None = Field(None, gt=0)
    break_minutes: int | None = Field(None, ge=0)
    required_skills: list[str] | None = None
    required_documents: list[str] | None = None
    application_deadline: datetime | None = None


    _normalize_dates = field_validator("start_at", "end_at", "application_deadline")(local_datetime)


class DocumentIn(BaseModel):
    doc_type: str
    file_ref: str
    expires_at: date | None = None


class ReviewIn(BaseModel):
    approve: bool
    note: str = ""


class ApproveHoursIn(BaseModel):
    approved_minutes: int | None = Field(None, ge=0)
    note: str = ""


class DisputeIn(BaseModel):
    note: str = Field(min_length=3)


class ResolveIn(BaseModel):
    approved_minutes: int = Field(ge=0)
    note: str


class RatingIn(BaseModel):
    criteria: dict[str, conint(ge=1, le=5)]
    comment: str = Field("", max_length=500)


class PaymentStatusIn(BaseModel):
    status: PaymentStatus


class PayRulesIn(BaseModel):
    platform_fee_per_hour: Decimal | None = None
    night_premium_rate: Decimal | None = None
    weekend_premium_rate: Decimal | None = None
    stack_premiums: bool | None = None


class ComplaintIn(BaseModel):
    subject: str
    description: str
    assignment_id: str | None = None


class ResolveComplaintIn(BaseModel):
    accept: bool
    resolution: str


class AccountStatusIn(BaseModel):
    status: AccountStatus


class ErrorOut(BaseModel):
    code: str
    message: str
    details: list[str] = []
