"""Modül L – bildirim yönetimi (Observer).

Her bildirim türü bir olaya abone olan küçük bir fonksiyondur. Kanal (push,
e-posta, SMS) ``NotificationChannel`` arayüzüyle soyutlanmıştır; referans
gerçekleştirim uygulama içi bildirim kutusuna yazar.
"""
from __future__ import annotations

from typing import Protocol

from ..domain import events as ev
from ..domain.entities import Notification, User
from ..domain.enums import Role
from .base import Service

PAYMENT_TEXT = {
    "PROCESSING": "Ödemeniz işleme alındı.",
    "PAID": "Ödemeniz tamamlandı.",
    "FAILED": "Ödemeniz başarısız oldu; destek ekibimiz sizinle iletişime geçecek.",
    "PENDING": "Ödemeniz yeniden kuyruğa alındı.",
}


class NotificationChannel(Protocol):
    def send(self, n: Notification) -> None: ...


class InAppChannel:
    def send(self, n: Notification) -> None:  # stored in repository = in-app inbox
        pass


class NotificationService(Service):
    def __init__(self, store, bus, clock, channels: list[NotificationChannel] | None = None):
        super().__init__(store, bus, clock)
        self.channels = channels or [InAppChannel()]
        sub = bus.subscribe
        sub(ev.ShiftPublished, self._new_listing)
        sub(ev.ShiftUpdated, self._shift_changed)
        sub(ev.ShiftCancelled, self._shift_cancelled)
        sub(ev.ApplicationSubmitted, lambda e: self._to_business(e.business_id, "BASVURU", "Vardiyanıza yeni başvuru geldi."))
        sub(ev.ApplicationAccepted, lambda e: self._notify(e.worker_id, "BASVURU_SONUCU", f"Başvurunuz kabul edildi: {self._title(e.shift_id)}. Vardiya takviminize eklendi."))
        sub(ev.ApplicationRejected, lambda e: self._notify(e.worker_id, "BASVURU_SONUCU", f"Başvurunuz sonuçlandı: {self._title(e.shift_id)} için seçilmediniz."))
        sub(ev.ShiftReminderDue, lambda e: self._notify(e.worker_id, "HATIRLATMA", f"Hatırlatma: {self._title(e.shift_id)} vardiyanız yaklaşıyor."))
        sub(ev.AttendanceFlaggedForReview, lambda e: self._to_business(e.business_id, "GIRIS_CIKIS", f"Manuel inceleme gereken giriş–çıkış kaydı: {', '.join(e.flags)}"))
        sub(ev.ShiftCompleted, lambda e: self._to_business(e.business_id, "SAAT_ONAYI", "Tamamlanan vardiya saat onayınızı bekliyor."))
        sub(ev.HoursApproved, lambda e: self._notify(e.worker_id, "SAAT_ONAYI", f"Çalışma süreniz onaylandı: {e.approved_minutes / 60:.2f} saat."))
        sub(ev.HoursDisputed, lambda e: self._to_admins("UYUSMAZLIK", f"Saat uyuşmazlığı açıldı (atama {e.assignment_id})."))
        sub(ev.PaymentRecordCreated, lambda e: self._notify(e.worker_id, "ODEME", f"Günlük ödeme kaydınız oluşturuldu: {e.worker_amount} TL."))
        sub(ev.PaymentStatusChanged, lambda e: self._notify(e.worker_id, "ODEME", PAYMENT_TEXT.get(e.status, f"Ödeme durumu: {e.status}")))
        sub(ev.BackupOfferSent, lambda e: self._notify(e.worker_id, "YEDEK_TEKLIF", f"Acil vardiya teklifi: {self._title(e.shift_id)}. Son yanıt: {e.expires_at:%H:%M}"))
        sub(ev.BackupOfferAccepted, lambda e: self._to_business(self.store.shifts.get(e.shift_id).business_id, "YEDEK_TEKLIF", "Boş kontenjan yedek çalışan ile dolduruldu."))
        sub(ev.BackupSearchExhausted, lambda e: self._to_business(e.business_id, "YEDEK_TEKLIF", "Uygun yedek çalışan bulunamadı."))
        sub(ev.NoShowRecorded, lambda e: self._to_business(e.business_id, "GIRIS_CIKIS", "Gelmeme kaydı açıldı; yedek çalışan süreci başlatıldı."))
        sub(ev.DocumentReviewed, lambda e: self._notify(e.worker_id, "BELGE", "Belgeniz onaylandı." if e.approved else "Belgeniz reddedildi."))
        sub(ev.DocumentExpiringSoon, lambda e: self._notify(e.worker_id, "BELGE", f"{e.doc_type} belgenizin süresi {e.days_left} gün içinde doluyor."))

    def _title(self, shift_id: str) -> str:
        return self.store.shifts.get(shift_id).title

    def _notify(self, user_id: str, type_: str, message: str) -> None:
        n = self.store.notifications.add(Notification(user_id, type_, message, self.clock.now()))
        for ch in self.channels:
            ch.send(n)

    def _to_business(self, business_id: str, type_: str, message: str) -> None:
        for u in self.store.users.list(lambda u: u.business_id == business_id):
            self._notify(u.id, type_, message)

    def _to_admins(self, type_: str, message: str) -> None:
        for u in self.store.users.list(lambda u: u.role == Role.PLATFORM_ADMIN):
            self._notify(u.id, type_, message)

    def _new_listing(self, e: ev.ShiftPublished) -> None:
        """Yeni ilan: becerisi uyan ve aynı ildeki çalışanlara bildirim."""
        shift = self.store.shifts.get(e.shift_id)
        city = self.store.businesses.get(shift.business_id).locations[shift.location_id].city
        for p in self.store.workers.list(lambda p: p.city.lower() == city.lower()
                                          and shift.required_skills <= p.skills):
            self._notify(p.user_id, "YENI_ILAN", f"Size uygun yeni ilan: {shift.title} ({shift.start_at:%d.%m %H:%M})")

    def _shift_changed(self, e: ev.ShiftUpdated) -> None:
        for a in self.store.assignments_of_shift(e.shift_id):
            if not a.is_terminal:
                self._notify(a.worker_id, "DEGISIKLIK", f"{self._title(e.shift_id)} ilanında değişiklik: {', '.join(e.changes)}")

    def _shift_cancelled(self, e: ev.ShiftCancelled) -> None:
        for a in self.store.assignments_of_shift(e.shift_id):
            self._notify(a.worker_id, "DEGISIKLIK", f"{self._title(e.shift_id)} vardiyası işletme tarafından iptal edildi.")

    def inbox(self, actor: User, unread_only: bool = False) -> list[Notification]:
        items = self.store.notifications.list(lambda n: n.user_id == actor.id and (not unread_only or not n.read))
        return sorted(items, key=lambda n: n.created_at, reverse=True)

    def mark_read(self, actor: User, notification_id: str) -> Notification:
        n = self.store.notifications.get(notification_id)
        self.require_self(actor, n.user_id)
        n.read = True
        return n
