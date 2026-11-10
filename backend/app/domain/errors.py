"""Domain-level exceptions. The API layer maps them to HTTP status codes."""


class DomainError(Exception):
    """Base class for all business rule violations."""

    code = "DOMAIN_ERROR"

    def __init__(self, message: str, *, details: list[str] | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or []


class InvalidStateTransition(DomainError):
    code = "INVALID_STATE_TRANSITION"


class EligibilityError(DomainError):
    code = "NOT_ELIGIBLE"


class NotFound(DomainError):
    code = "NOT_FOUND"


class AccessDenied(DomainError):
    code = "ACCESS_DENIED"


class ConflictError(DomainError):
    """Raised when a concurrent operation already consumed the resource (e.g. a backup slot)."""

    code = "CONFLICT"


class ValidationError(DomainError):
    code = "VALIDATION_ERROR"
