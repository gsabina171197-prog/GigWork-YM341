"""FastAPI dependencies: container, current user (Bearer token), serialization helpers."""
from __future__ import annotations

import dataclasses
from contextvars import ContextVar
import os
import threading
from datetime import date, datetime, time
from decimal import Decimal
from enum import Enum

from fastapi import Depends, Header, HTTPException, status

from ..container import Container, build_container
from ..domain.entities import Assignment, Shift, User
from ..domain.enums import AccountStatus
from ..security import InvalidToken, decode_token

REQUEST_CONTAINER: ContextVar[Container | None] = ContextVar("gigwork_request_container", default=None)
_STATE: dict[str, Container] = {}
_STATE_LOCK = threading.Lock()


def new_container() -> Container:
    """Uygulama kapsayıcısını oluşturur; GIGWORK_SEED=1 ise demo verisi (geçmiş vardiyalar dahil) yüklenir."""
    c = build_container()
    if os.environ.get("GIGWORK_SEED", "0") == "1":
        from ..seed import seed, seed_demo_timeline, seed_history
        seed_demo_timeline(c, seed_history(c, seed(c)))
    return c


def get_container() -> Container:
    request_container = REQUEST_CONTAINER.get()
    if request_container is not None:
        return request_container
    if "c" not in _STATE:
        with _STATE_LOCK:            # ilk isteklerin eşzamanlı gelmesinde tek kapsayıcı oluşturulur
            if "c" not in _STATE:
                _STATE["c"] = new_container()
    return _STATE["c"]


def reset_container() -> Container:
    with _STATE_LOCK:
        _STATE["c"] = new_container()
        return _STATE["c"]


def demo_enabled() -> bool:
    """Demo uç noktaları (saat kontrolü, sıfırlama) yalnızca GIGWORK_DEMO=1 iken açıktır. Üretimde 0 yapılmalıdır."""
    return os.environ.get("GIGWORK_DEMO", "0") == "1"


def current_user(authorization: str = Header(default=""), c: Container = Depends(get_container)) -> User:
    if not authorization.lower().startswith("bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Kimlik doğrulama gerekli",
                            headers={"WWW-Authenticate": "Bearer"})
    try:
        data = decode_token(authorization.split(" ", 1)[1])
    except InvalidToken as e:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, str(e)) from None
    user = c.store.users.find(data["sub"])
    if user is None or user.status == AccountStatus.SUSPENDED:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Hesap geçersiz")
    return user


def plain(v):
    """Recursive conversion of domain objects to JSON-friendly values."""
    if isinstance(v, Shift):
        return {"id": v.id, "business_id": v.business_id, "location_id": v.location_id, "title": v.title,
                "category": v.category, "description": v.description, "start_at": v.start_at,
                "end_at": v.end_at, "headcount": v.headcount, "hourly_rate": str(v.hourly_rate),
                "break_minutes": v.break_minutes, "required_skills": sorted(v.required_skills),
                "required_documents": sorted(v.required_documents),
                "application_deadline": v.application_deadline, "status": v.status.value}
    if isinstance(v, Assignment):
        att = v.attendance
        return {"id": v.id, "shift_id": v.shift_id, "worker_id": v.worker_id, "status": v.status.value,
                "via_backup_offer": v.via_backup_offer, "approved_minutes": v.approved_minutes,
                "attendance": {"check_in_at": att.check_in_at, "check_out_at": att.check_out_at,
                               "check_in_distance_m": att.check_in_distance_m,
                               "check_out_distance_m": att.check_out_distance_m,
                               "flags": sorted(f.value for f in att.flags)},
                "history": [{"status": s, "at": t} for s, t in v.history]}
    if isinstance(v, User):
        return {"id": v.id, "email": v.email, "role": v.role.value, "full_name": v.full_name,
                "status": v.status.value, "business_id": v.business_id}
    if dataclasses.is_dataclass(v) and not isinstance(v, type):
        return {f.name: plain(getattr(v, f.name)) for f in dataclasses.fields(v) if not f.name.startswith("_")}
    if isinstance(v, Enum):
        return v.value
    if isinstance(v, Decimal):
        return str(v)
    if isinstance(v, (datetime, date, time)):
        return v.isoformat()
    if isinstance(v, dict):
        return {str(k): plain(x) for k, x in v.items()}
    if isinstance(v, (list, tuple, set, frozenset)):
        return [plain(x) for x in v]
    return v
