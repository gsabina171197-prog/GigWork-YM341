"""Modül G – konumla giriş–çıkış; Modül F – saat onayı, gelmeme, uyuşmazlık."""
from fastapi import APIRouter, Depends

from ...domain.geo import GeoPoint
from ..deps import current_user, get_container, plain
from ..schemas import ApproveHoursIn, DisputeIn, Point, ResolveIn

router = APIRouter(tags=["Giriş–Çıkış ve Saat Onayı"])


@router.post("/assignments/{assignment_id}/check-in")
def check_in(assignment_id: str, body: Point, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.attendance.check_in(user, assignment_id, GeoPoint(body.lat, body.lng), body.accuracy_m))


@router.post("/assignments/{assignment_id}/check-out")
def check_out(assignment_id: str, body: Point, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.attendance.check_out(user, assignment_id, GeoPoint(body.lat, body.lng), body.accuracy_m))


@router.post("/assignments/{assignment_id}/no-show")
def no_show(assignment_id: str, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.attendance.mark_no_show(user, assignment_id))


@router.get("/businesses/{business_id}/pending-approvals")
def pending(business_id: str, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.attendance.pending_approvals(user, business_id))


@router.post("/assignments/{assignment_id}/approve-hours")
def approve(assignment_id: str, body: ApproveHoursIn, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.attendance.approve_hours(user, assignment_id, body.approved_minutes, body.note))


@router.post("/assignments/{assignment_id}/dispute")
def dispute(assignment_id: str, body: DisputeIn, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.attendance.dispute(user, assignment_id, body.note))


@router.post("/admin/assignments/{assignment_id}/resolve-dispute")
def resolve(assignment_id: str, body: ResolveIn, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.attendance.resolve_dispute(user, assignment_id, body.approved_minutes, body.note))
