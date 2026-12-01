"""Sunum/demo yardımcıları: kontrol edilebilir saat ve veriyi sıfırlama.

Vardiya, giriş–çıkış, gelmeme ve teklif süresi gibi zamana bağlı kuralları canlı
gösterebilmek için platform saati ileri alınabilir. Saat değiştirildiğinde
zamanlanmış işler (vardiya başlatma, gelmeme taraması, teklif süresi) hemen çalışır.
GIGWORK_DEMO=0 ile tamamen kapatılır.
"""
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from ...container import run_scheduled_jobs
from ..deps import demo_enabled, get_container, reset_container

router = APIRouter(tags=["Demo"])


class ClockIn(BaseModel):
    at: datetime | None = None
    advance_minutes: int | None = None
    real_time: bool = False


def _guard():
    if not demo_enabled():
        raise HTTPException(404, "Demo modu kapalı")


def _status(c):
    return {"enabled": demo_enabled(), "now": c.clock.now().isoformat(), "real_time": c.clock._fixed is None}


@router.get("/demo/status")
def status(c=Depends(get_container)):
    return _status(c)


@router.post("/demo/clock")
def set_clock(body: ClockIn, c=Depends(get_container)):
    _guard()
    if body.real_time:
        c.clock._fixed = None
    elif body.at is not None:
        c.clock.set(body.at.replace(tzinfo=None, second=0, microsecond=0))
    elif body.advance_minutes:
        c.clock.set(c.clock.now() + timedelta(minutes=body.advance_minutes))
    jobs = run_scheduled_jobs(c)
    return {**_status(c), "jobs": jobs}


@router.post("/demo/reset")
def reset():
    _guard()
    c = reset_container()
    return _status(c)
