"""Modül N – platform yönetimi."""
from fastapi import APIRouter, Depends

from ...container import run_scheduled_jobs
from ...domain.enums import AccountStatus, Role
from ..deps import current_user, get_container, plain
from ..schemas import (
    AccountStatusIn,
    ComplaintIn,
    PayRulesIn,
    ResolveComplaintIn,
    ReviewIn,
)

router = APIRouter(tags=["Platform Yönetimi"])


@router.post("/admin/businesses/{business_id}/review")
def review_business(business_id: str, body: ReviewIn, user=Depends(current_user), c=Depends(get_container)):
    c.admin.review_business(user, business_id, body.approve)
    return plain(c.store.businesses.get(business_id))


@router.post("/admin/users/{user_id}/status")
def set_status(user_id: str, body: AccountStatusIn, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.admin.set_account_status(user, user_id, AccountStatus(body.status)))


@router.get("/admin/pay-rules")
def get_rules(user=Depends(current_user), c=Depends(get_container)):
    c.admin.require_role(user, Role.PLATFORM_ADMIN)
    return plain(c.calculator.cfg)


@router.put("/admin/pay-rules")
def put_rules(body: PayRulesIn, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.admin.update_pay_rules(user, **body.model_dump(exclude_none=True)))


@router.post("/complaints", status_code=201)
def complain(body: ComplaintIn, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.admin.file_complaint(user, body.subject, body.description, body.assignment_id))


@router.post("/admin/complaints/{complaint_id}/resolve")
def resolve_complaint(complaint_id: str, body: ResolveComplaintIn, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.admin.resolve_complaint(user, complaint_id, body.accept, body.resolution))


@router.get("/admin/stats")
def stats(user=Depends(current_user), c=Depends(get_container)):
    return c.reports.platform_stats(user)


@router.get("/admin/audit-log")
def audit(limit: int = 100, user=Depends(current_user), c=Depends(get_container)):
    return c.admin.audit_log(user, limit)


@router.post("/admin/jobs/run")
def run_jobs(user=Depends(current_user), c=Depends(get_container)):
    """Zamanlanmış işleri elle tetikler: vardiya başlatma/tamamlama, gelmeme, teklif süresi, belge süresi."""
    c.admin.require_role(user, Role.PLATFORM_ADMIN)
    return run_scheduled_jobs(c)


@router.get("/admin/documents")
def list_documents(status: str | None = "PENDING", user=Depends(current_user), c=Depends(get_container)):
    return plain(c.admin.list_documents(user, None if status == "ALL" else status))


@router.get("/admin/businesses")
def list_businesses(user=Depends(current_user), c=Depends(get_container)):
    return c.admin.list_businesses(user)


@router.get("/admin/users")
def list_users(user=Depends(current_user), c=Depends(get_container)):
    return c.admin.list_users(user)


@router.get("/admin/payments")
def list_payments(user=Depends(current_user), c=Depends(get_container)):
    return plain(c.admin.list_payments(user))


@router.get("/admin/disputes")
def list_disputes(user=Depends(current_user), c=Depends(get_container)):
    return plain(c.admin.list_disputes(user))


@router.get("/admin/complaints")
def list_complaints(user=Depends(current_user), c=Depends(get_container)):
    return plain(c.admin.list_complaints(user))
