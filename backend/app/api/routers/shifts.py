"""Modül B (vardiya ilanı) ve Modül C (arama/filtreleme)."""
from datetime import date, time
from decimal import Decimal

from fastapi import APIRouter, Depends, Query, status

from ...application.shift_service import SearchFilters
from ...domain.geo import GeoPoint
from ...domain.errors import ValidationError
from ..deps import current_user, get_container, plain
from ..schemas import ShiftIn, ShiftPatch

router = APIRouter(tags=["Vardiya İlanları"])


@router.post("/businesses/{business_id}/shifts", status_code=status.HTTP_201_CREATED)
def create_shift(business_id: str, body: ShiftIn, user=Depends(current_user), c=Depends(get_container)):
    data = body.model_dump()
    data["required_skills"] = set(data["required_skills"])
    data["required_documents"] = set(data["required_documents"])
    return plain(c.shifts.create_shift(user, business_id, **data))


@router.get("/businesses/{business_id}/shifts")
def list_business_shifts(business_id: str, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.shifts.business_shifts(user, business_id))


@router.patch("/shifts/{shift_id}")
def edit_shift(shift_id: str, body: ShiftPatch, user=Depends(current_user), c=Depends(get_container)):
    changes = body.model_dump(exclude_none=True)
    for k in ("required_skills", "required_documents"):
        if k in changes:
            changes[k] = set(changes[k])
    return plain(c.shifts.edit(user, shift_id, **changes))


@router.post("/shifts/{shift_id}/publish")
def publish_shift(shift_id: str, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.shifts.publish(user, shift_id))


@router.post("/shifts/{shift_id}/cancel")
def cancel_shift(shift_id: str, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.shifts.cancel(user, shift_id))


@router.get("/shifts/search")
def search_shifts(city: str | None = None, district: str | None = None, category: str | None = None,
                  day: date | None = None, start_after: time | None = None, end_before: time | None = None,
                  min_hourly_rate: Decimal | None = None, skill: str | None = None,
                  min_business_rating: float | None = Query(None, ge=0, le=5),
                  lat: float | None = Query(None, ge=-90, le=90), lng: float | None = Query(None, ge=-180, le=180),
                  radius_km: float | None = Query(None, gt=0, le=1000),
                  sort: str = Query("start", pattern="^(start|rate|distance|rating)$"),
                  user=Depends(current_user), c=Depends(get_container)):
    if (lat is None) != (lng is None) or (radius_km is not None and lat is None):
        raise ValidationError("Mesafe filtresi için enlem ve boylam birlikte gereklidir")
    near = GeoPoint(lat, lng) if lat is not None and lng is not None else None
    f = SearchFilters(city, district, category, day, start_after, end_before, min_hourly_rate, skill,
                      min_business_rating, near, radius_km, sort)
    return plain(c.shifts.search(f))


@router.get("/shifts/{shift_id}")
def shift_detail(shift_id: str, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.shifts.detail(shift_id, user))
