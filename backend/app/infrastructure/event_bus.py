"""Observer pattern – in-process event bus with an append-only event log.

* Publishers (application services) do not know their subscribers.
* Subscribers (payroll, payment, notification, backup handlers) register per
  event type – adding a new reaction never changes the publisher (OCP).
* Every published event is appended to ``log`` → işlem kayıtları / audit trail.
* Events published *while* another event is being handled are queued and
  dispatched afterwards (breadth-first). This keeps the chain
  ShiftCompleted → HoursApproved → EarningsCalculated → PaymentRecordCreated
  deterministic and avoids deep recursion.

In production the same interface is backed by a transactional outbox table
(``event_log`` in db/schema.sql) and a message broker (e.g. RabbitMQ / Redis
Streams); handlers are idempotent so at-least-once delivery is safe.
"""
from __future__ import annotations

import logging
import threading
from collections import defaultdict, deque
from typing import Callable

from ..domain.events import DomainEvent

log = logging.getLogger("gigwork.events")
Handler = Callable[[DomainEvent], None]


class EventBus:
    def __init__(self) -> None:
        self._subscribers: dict[type[DomainEvent], list[Handler]] = defaultdict(list)
        self._queue: deque[DomainEvent] = deque()
        self._dispatching = False
        self._lock = threading.RLock()
        self.log: list[DomainEvent] = []
        self.failures: list[tuple[DomainEvent, str, str]] = []

    def subscribe(self, event_type: type[DomainEvent], handler: Handler) -> None:
        self._subscribers[event_type].append(handler)

    def publish(self, event: DomainEvent) -> None:
        with self._lock:
            self.log.append(event)
            self._queue.append(event)
            if self._dispatching:
                return
            self._dispatching = True
            try:
                while self._queue:
                    self._dispatch(self._queue.popleft())
            finally:
                self._dispatching = False

    def _dispatch(self, event: DomainEvent) -> None:
        for handler in list(self._subscribers.get(type(event), [])):
            try:
                handler(event)
            except Exception as exc:  # one failing observer must not break the others
                log.exception("Handler %s failed for %s", getattr(handler, "__qualname__", handler), event.name)
                self.failures.append((event, getattr(handler, "__qualname__", str(handler)), str(exc)))

    # helpers for tests / audit endpoint
    def names(self) -> list[str]:
        return [e.name for e in self.log]

    def of_type(self, event_type: type[DomainEvent]) -> list[DomainEvent]:
        return [e for e in self.log if isinstance(e, event_type)]
