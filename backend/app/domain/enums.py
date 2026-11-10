from enum import Enum


class Role(str, Enum):
    WORKER = "WORKER"
    BUSINESS_ADMIN = "BUSINESS_ADMIN"
    PLATFORM_ADMIN = "PLATFORM_ADMIN"


class AccountStatus(str, Enum):
    PENDING_REVIEW = "PENDING_REVIEW"
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"


class ShiftStatus(str, Enum):
    DRAFT = "DRAFT"
    OPEN = "OPEN"              # ilan açık, başvuru alıyor
    FULL = "FULL"              # kontenjan doldu
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class AssignmentStatus(str, Enum):
    """Life cycle of one worker on one shift (başvuru → ödeme kaydı)."""

    APPLIED = "APPLIED"
    ACCEPTED = "ACCEPTED"                  # personel onayı
    CHECKED_IN = "CHECKED_IN"              # çalışma başladı
    COMPLETED = "COMPLETED"                # çıkış yapıldı / vardiya tamamlandı
    HOURS_APPROVED = "HOURS_APPROVED"      # işletme saat onayı
    PAYMENT_RECORDED = "PAYMENT_RECORDED"  # günlük ödeme kaydı
    # alternatif durumlar
    REJECTED = "REJECTED"
    WITHDRAWN = "WITHDRAWN"
    CANCELLED = "CANCELLED"
    NO_SHOW = "NO_SHOW"
    DISPUTED = "DISPUTED"


class DocumentStatus(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class AttendanceFlag(str, Enum):
    OUTSIDE_GEOFENCE = "OUTSIDE_GEOFENCE"
    LOW_GPS_ACCURACY = "LOW_GPS_ACCURACY"
    LATE_ARRIVAL = "LATE_ARRIVAL"
    EARLY_LEAVE = "EARLY_LEAVE"
    MISSING_CHECK_OUT = "MISSING_CHECK_OUT"


class LineItemType(str, Enum):
    BASE_PAY = "BASE_PAY"
    NIGHT_PREMIUM = "NIGHT_PREMIUM"
    WEEKEND_PREMIUM = "WEEKEND_PREMIUM"
    PLATFORM_FEE = "PLATFORM_FEE"


class PaymentStatus(str, Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    PAID = "PAID"
    FAILED = "FAILED"


class OfferStatus(str, Enum):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    DECLINED = "DECLINED"
    EXPIRED = "EXPIRED"
    SUPERSEDED = "SUPERSEDED"   # başka bir aday kontenjanı aldı


class RatingDirection(str, Enum):
    BUSINESS_TO_WORKER = "BUSINESS_TO_WORKER"
    WORKER_TO_BUSINESS = "WORKER_TO_BUSINESS"


class ComplaintStatus(str, Enum):
    OPEN = "OPEN"
    RESOLVED = "RESOLVED"
    REJECTED = "REJECTED"
