"""Shared helpers for application services (authorization + dependencies)."""
from __future__ import annotations

from ..domain.entities import User
from ..domain.enums import Role
from ..domain.errors import AccessDenied
from ..infrastructure.event_bus import EventBus
from ..infrastructure.repositories import Clock, Store


class Service:
    def __init__(self, store: Store, bus: EventBus, clock: Clock):
        self.store, self.bus, self.clock = store, bus, clock

    # ---- role based authorization (RBAC) + tenant isolation ----
    @staticmethod
    def require_role(actor: User, *roles: Role) -> None:
        if actor.role not in roles:
            raise AccessDenied("Bu işlem için yetkiniz yok")

    @staticmethod
    def require_business(actor: User, business_id: str) -> None:
        """İşletme verileri birbirinden ayrılır: işletme yöneticisi yalnızca kendi işletmesine erişir."""
        if actor.role == Role.PLATFORM_ADMIN:
            return
        if actor.role != Role.BUSINESS_ADMIN or actor.business_id != business_id:
            raise AccessDenied("Bu işletmenin verilerine erişim yetkiniz yok")

    @staticmethod
    def require_self(actor: User, worker_id: str) -> None:
        if actor.role == Role.PLATFORM_ADMIN:
            return
        if actor.id != worker_id:
            raise AccessDenied("Yalnızca kendi kayıtlarınıza erişebilirsiniz")
