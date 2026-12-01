"""Repository pattern.

Application services depend only on the ``Repository`` protocol. The current
reference implementation keeps data in memory (fast, deterministic tests and
demo). The PostgreSQL adapter (SQLAlchemy, Faz 4 iş paketi) will implement the
same protocol against ``db/schema.sql``; the database constraints there
(unique / exclusion / partial indexes) give the same guarantees under real
concurrency that the lock below gives in-process.
"""
from __future__ import annotations

import threading
from datetime import datetime
from typing import Callable, Generic, Iterable, Protocol, TypeVar

from ..domain.entities import (
    Assignment,
    BackupOffer,
    Business,
    Complaint,
    Document,
    EarningsRecord,
    Notification,
    PaymentRecord,
    Rating,
    Shift,
    User,
    WorkerProfile,
)
from ..domain.errors import NotFound

T = TypeVar("T")


class Repository(Protocol[T]):
    def add(self, item: T) -> T: ...
    def get(self, item_id: str) -> T: ...
    def find(self, item_id: str) -> T | None: ...
    def list(self, pred: Callable[[T], bool] | None = None) -> list[T]: ...


class InMemoryRepository(Generic[T]):
    def __init__(self, label: str, key: Callable[[T], str] = lambda x: x.id):  # type: ignore[attr-defined]
        self._items: dict[str, T] = {}
        self._label = label
        self._key = key

    def add(self, item: T) -> T:
        self._items[self._key(item)] = item
        return item

    def get(self, item_id: str) -> T:
        try:
            return self._items[item_id]
        except KeyError:
            raise NotFound(f"{self._label} bulunamadı: {item_id}") from None

    def find(self, item_id: str) -> T | None:
        return self._items.get(item_id)

    def list(self, pred: Callable[[T], bool] | None = None) -> list[T]:
        return [i for i in self._items.values() if pred is None or pred(i)]

    def __len__(self) -> int:
        return len(self._items)

    def __iter__(self) -> Iterable[T]:
        return iter(list(self._items.values()))


class Store:
    """Unit of Work holding all repositories + one lock for critical sections."""

    def __init__(self) -> None:
        self.users: InMemoryRepository[User] = InMemoryRepository("Kullanıcı")
        self.workers: InMemoryRepository[WorkerProfile] = InMemoryRepository("Çalışan profili", key=lambda p: p.user_id)
        self.businesses: InMemoryRepository[Business] = InMemoryRepository("İşletme")
        self.documents: InMemoryRepository[Document] = InMemoryRepository("Belge")
        self.shifts: InMemoryRepository[Shift] = InMemoryRepository("Vardiya")
        self.assignments: InMemoryRepository[Assignment] = InMemoryRepository("Başvuru/atama")
        self.earnings: InMemoryRepository[EarningsRecord] = InMemoryRepository("Kazanç kaydı")
        self.payments: InMemoryRepository[PaymentRecord] = InMemoryRepository("Ödeme kaydı")
        self.offers: InMemoryRepository[BackupOffer] = InMemoryRepository("Yedek teklif")
        self.ratings: InMemoryRepository[Rating] = InMemoryRepository("Değerlendirme")
        self.notifications: InMemoryRepository[Notification] = InMemoryRepository("Bildirim")
        self.complaints: InMemoryRepository[Complaint] = InMemoryRepository("Şikâyet")
        # Equivalent of SELECT … FOR UPDATE / SERIALIZABLE transaction in PostgreSQL
        self.lock = threading.RLock()

    # frequently used queries
    def user_by_email(self, email: str) -> User | None:
        email = email.strip().lower()
        return next((u for u in self.users if u.email == email), None)

    def assignments_of_shift(self, shift_id: str) -> list[Assignment]:
        return self.assignments.list(lambda a: a.shift_id == shift_id)

    def occupied_slots(self, shift_id: str) -> int:
        return sum(1 for a in self.assignments_of_shift(shift_id) if a.occupies_slot)

    def worker_assignments(self, worker_id: str) -> list[tuple[Assignment, Shift]]:
        return [(a, self.shifts.get(a.shift_id)) for a in self.assignments.list(lambda a: a.worker_id == worker_id)]


class Clock:
    """Injectable clock so tests can control time (vardiya, teklif süresi)."""

    def __init__(self, fixed: datetime | None = None):
        self._fixed = fixed

    def now(self) -> datetime:
        # Demo: naive local time (Europe/Istanbul). DB stores TIMESTAMPTZ.
        return self._fixed or datetime.now().replace(second=0, microsecond=0)

    def set(self, value: datetime) -> None:
        self._fixed = value

    def advance(self, **kwargs) -> None:
        from datetime import timedelta
        self._fixed = self.now() + timedelta(**kwargs)
