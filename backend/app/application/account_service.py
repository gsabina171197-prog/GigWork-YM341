"""Modül A (kayıt, profil, giriş) ve Modül D (belge doğrulama)."""
from __future__ import annotations

from datetime import date, timedelta

from ..domain.entities import (
    AvailabilityWindow,
    Business,
    Document,
    User,
    WorkerProfile,
    WorkLocation,
)
from ..domain.enums import AccountStatus, DocumentStatus, Role
from ..domain.errors import AccessDenied, ValidationError
from ..domain.events import DocumentExpiringSoon, DocumentReviewed
from ..domain.geo import Geofence, GeoPoint
from ..security import create_token, hash_password, verify_password
from .base import Service


class AccountService(Service):
    # ------------------------------ registration ------------------------------ #
    def _new_user(self, email: str, password: str, role: Role, full_name: str, phone: str,
                  status: AccountStatus) -> User:
        email = email.strip().lower()
        if "@" not in email:
            raise ValidationError("Geçerli bir e-posta giriniz")
        if self.store.user_by_email(email):
            raise ValidationError("Bu e-posta ile kayıtlı bir hesap var")
        return self.store.users.add(User(email, hash_password(password), role, full_name, phone, status))

    def register_worker(self, *, email: str, password: str, full_name: str, phone: str,
                        city: str, district: str, home: GeoPoint, experience_years: int = 0,
                        skills: set[str] | None = None,
                        availability: list[AvailabilityWindow] | None = None,
                        max_travel_km: float = 15.0) -> User:
        user = self._new_user(email, password, Role.WORKER, full_name, phone, AccountStatus.ACTIVE)
        self.store.workers.add(WorkerProfile(user.id, city, district, home, experience_years,
                                             set(skills or ()), list(availability or ()), max_travel_km))
        return user

    def register_business(self, *, email: str, password: str, full_name: str, phone: str,
                          business_name: str, sector: str) -> User:
        """İşletme hesapları platform yöneticisi denetiminden sonra aktifleşir."""
        user = self._new_user(email, password, Role.BUSINESS_ADMIN, full_name, phone,
                              AccountStatus.PENDING_REVIEW)
        biz = self.store.businesses.add(Business(business_name, sector, full_name,
                                                 status=AccountStatus.PENDING_REVIEW))
        user.business_id = biz.id
        return user

    def create_platform_admin(self, *, email: str, password: str, full_name: str) -> User:
        return self._new_user(email, password, Role.PLATFORM_ADMIN, full_name, "", AccountStatus.ACTIVE)

    def login(self, email: str, password: str) -> str:
        user = self.store.user_by_email(email)
        if not user or not verify_password(password, user.password_hash):
            raise AccessDenied("E-posta veya şifre hatalı")
        if user.status == AccountStatus.SUSPENDED:
            raise AccessDenied("Hesap askıya alınmış")
        return create_token(user.id, user.role.value, user.business_id)

    # ------------------------------ profiles ---------------------------------- #
    def update_worker_profile(self, actor: User, worker_id: str, **fields) -> WorkerProfile:
        self.require_self(actor, worker_id)
        profile = self.store.workers.get(worker_id)
        allowed = {"city", "district", "home", "experience_years", "skills", "availability", "max_travel_km"}
        unknown = set(fields) - allowed
        if unknown:
            raise ValidationError(f"Güncellenemeyen alan: {', '.join(sorted(unknown))}")
        if "experience_years" in fields and not 0 <= fields["experience_years"] <= 60:
            raise ValidationError("Deneyim 0–60 yıl arasında olmalıdır")
        if "max_travel_km" in fields and not 0 < fields["max_travel_km"] <= 200:
            raise ValidationError("Azami yolculuk mesafesi 0–200 km arasında olmalıdır")
        if "skills" in fields:
            fields["skills"] = {s.strip().lower() for s in fields["skills"] if s.strip()}
        for k, v in fields.items():
            setattr(profile, k, v)
        return profile

    def add_location(self, actor: User, business_id: str, *, name: str, address: str, city: str,
                     district: str, center: GeoPoint, radius_m: float = 150.0) -> WorkLocation:
        self.require_business(actor, business_id)
        if not 30 <= radius_m <= 2000:
            raise ValidationError("Coğrafi sınır yarıçapı 30–2000 m arasında olmalıdır")
        biz = self.store.businesses.get(business_id)
        return biz.add_location(WorkLocation(name, address, city, district, Geofence(center, radius_m)))

    def worker_history(self, actor: User, worker_id: str) -> list[dict]:
        """Geçmiş işler (çalışan profili)."""
        if actor.role == Role.WORKER:
            self.require_self(actor, worker_id)
        out = []
        for a, s in self.store.worker_assignments(worker_id):
            if actor.role == Role.BUSINESS_ADMIN and s.business_id != actor.business_id:
                continue
            out.append({"assignment_id": a.id, "shift": s.title, "date": s.start_at.date().isoformat(),
                        "status": a.status.value})
        return sorted(out, key=lambda x: x["date"], reverse=True)

    # ------------------------------ documents (D) ----------------------------- #
    def upload_document(self, actor: User, *, doc_type: str, file_ref: str,
                        expires_at: date | None) -> Document:
        self.require_role(actor, Role.WORKER)
        today = self.clock.now().date()
        if expires_at is not None and expires_at < today:
            raise ValidationError("Süresi dolmuş belge yüklenemez")
        return self.store.documents.add(Document(actor.id, doc_type.upper(), file_ref, expires_at))

    def review_document(self, actor: User, document_id: str, approve: bool, note: str = "") -> Document:
        self.require_role(actor, Role.PLATFORM_ADMIN)
        doc = self.store.documents.get(document_id)
        if doc.status != DocumentStatus.PENDING:
            raise ValidationError("Belge zaten incelenmiş")
        doc.status = DocumentStatus.APPROVED if approve else DocumentStatus.REJECTED
        doc.reviewed_by, doc.review_note = actor.id, note
        self.bus.publish(DocumentReviewed(occurred_at=self.clock.now(), document_id=doc.id,
                                          worker_id=doc.worker_id, approved=approve))
        return doc

    def scan_expiring_documents(self, within_days: int = 14) -> list[Document]:
        """Günlük zamanlanmış iş: süresi yaklaşan onaylı belgeler için bildirim üretir."""
        today = self.clock.now().date()
        limit = today + timedelta(days=within_days)
        found = self.store.documents.list(
            lambda d: d.status == DocumentStatus.APPROVED and d.expires_at is not None
            and today <= d.expires_at <= limit and not d.expiry_notice_sent)
        for d in found:
            d.expiry_notice_sent = True
            self.bus.publish(DocumentExpiringSoon(occurred_at=self.clock.now(), document_id=d.id,
                                                  worker_id=d.worker_id, doc_type=d.doc_type,
                                                  days_left=(d.expires_at - today).days))
        return found
