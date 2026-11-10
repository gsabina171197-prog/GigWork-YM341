"""Modül J (puanlama), L (bildirim), M (raporlama)."""
from datetime import date

from fastapi import APIRouter, Depends

from ..deps import current_user, get_container, plain
from ..schemas import RatingIn

router = APIRouter(tags=["Puanlama, Bildirim, Rapor"])


@router.post("/assignments/{assignment_id}/ratings", status_code=201)
def rate(assignment_id: str, body: RatingIn, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.ratings.rate(user, assignment_id, body.criteria, body.comment))


@router.get("/ratings/{ratee_id}")
def ratings_of(ratee_id: str, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.ratings.ratings_of(ratee_id))


@router.get("/notifications")
def inbox(unread_only: bool = False, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.notifications.inbox(user, unread_only))


@router.post("/notifications/{notification_id}/read")
def mark_read(notification_id: str, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.notifications.mark_read(user, notification_id))


@router.get("/businesses/{business_id}/reports")
def business_report(business_id: str, start: date, end: date, user=Depends(current_user), c=Depends(get_container)):
    return c.reports.business_report(user, business_id, start, end)
