"""Modül H (ücret) ve Modül I (günlük ödeme ve kazanç)."""
from datetime import date

from fastapi import APIRouter, Depends

from ...domain.enums import PaymentStatus
from ..deps import current_user, get_container, plain
from ..schemas import PaymentStatusIn

router = APIRouter(tags=["Ücret ve Ödeme"])


@router.get("/assignments/{assignment_id}/earnings")
def earnings(assignment_id: str, user=Depends(current_user), c=Depends(get_container)):
    return c.payroll.earnings_breakdown(user, assignment_id)


@router.get("/workers/{worker_id}/earnings")
def worker_dashboard(worker_id: str, user=Depends(current_user), c=Depends(get_container)):
    return c.payroll.worker_dashboard(user, worker_id)


@router.get("/businesses/{business_id}/service-fees")
def fees(business_id: str, start: date, end: date, user=Depends(current_user), c=Depends(get_container)):
    return c.payroll.business_fee_report(user, business_id, start, end)


@router.post("/admin/payments/{payment_id}/status")
def payment_status(payment_id: str, body: PaymentStatusIn, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.payroll.update_payment_status(user, payment_id, PaymentStatus(body.status)))
