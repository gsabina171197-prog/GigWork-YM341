"""Modül N – platform yönetimi."""
from fastapi import APIRouter, Depends

from ...domain.enums import AccountStatus, Role
from ..deps import current_user, get_container, plain
from ..schemas import (
    AccountStatusIn, ComplaintIn, PayRulesIn, ResolveComplaintIn, ReviewIn,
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
    """Zamanlanmış işleri elle tetikler (demo): vardiya başlatma, gelmeme, teklif süresi, belge süresi."""
    c.admin.require_role(user, Role.PLATFORM_ADMIN)
    started = c.shifts.start_due_shifts()
    sweep = c.attendance.sweep()
    expired = c.backups.expire_offers()
    docs = c.accounts.scan_expiring_documents()
    return {"started_shifts": len(started), **sweep, "expired_offers": expired, "expiring_documents": len(docs)}
