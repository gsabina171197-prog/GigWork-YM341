"""Modül E – başvuru ve personel seçimi."""
from fastapi import APIRouter, Depends, status

from ..deps import current_user, get_container, plain

router = APIRouter(tags=["Başvurular"])


@router.get("/shifts/{shift_id}/eligibility")
def eligibility(shift_id: str, user=Depends(current_user), c=Depends(get_container)):
    r = c.applications.check_eligibility(user, shift_id)
    return {"eligible": r.ok, "reasons": r.reasons}


@router.post("/shifts/{shift_id}/applications", status_code=status.HTTP_201_CREATED)
def apply(shift_id: str, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.applications.apply(user, shift_id))


@router.get("/shifts/{shift_id}/applications")
def applicants(shift_id: str, user=Depends(current_user), c=Depends(get_container)):
    return c.applications.list_applicants(user, shift_id)


@router.post("/applications/{assignment_id}/accept")
def accept(assignment_id: str, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.applications.accept(user, assignment_id))


@router.post("/applications/{assignment_id}/reject")
def reject(assignment_id: str, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.applications.reject(user, assignment_id))


@router.post("/applications/{assignment_id}/withdraw")
def withdraw(assignment_id: str, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.applications.withdraw(user, assignment_id))


@router.post("/assignments/{assignment_id}/cancel")
def cancel(assignment_id: str, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.applications.cancel_accepted(user, assignment_id))


@router.get("/workers/{worker_id}/calendar")
def calendar(worker_id: str, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.applications.calendar(user, worker_id))


@router.get("/workers/{worker_id}/assignments")
def my_assignments(worker_id: str, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.applications.my_assignments(user, worker_id))
