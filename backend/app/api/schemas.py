"""Pydantic request/response models (OpenAPI dokümantasyonu bu şemalardan üretilir)."""
from __future__ import annotations

from datetime import date, datetime, time
from decimal import Decimal

from pydantic import BaseModel, Field, conint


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
    experience_years: int = 0
    skills: list[str] = []
    availability: list[AvailabilityIn] = []
    max_travel_km: float = 15.0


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


class ShiftPatch(BaseModel):
    title: str | None = None
    description: str | None = None
    start_at: datetime | None = None
    end_at: datetime | None = None
    headcount: int | None = None
    hourly_rate: Decimal | None = None
    break_minutes: int | None = None
    required_skills: list[str] | None = None
    required_documents: list[str] | None = None
    application_deadline: datetime | None = None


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
    status: str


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
    status: str


class ErrorOut(BaseModel):
    code: str
    message: str
    details: list[str] = []
