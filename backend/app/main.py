"""GigWork REST API – FastAPI uygulaması.

Çalıştırma:  uvicorn app.main:app --reload
Dokümantasyon: http://localhost:8000/docs (Swagger UI), /redoc, /openapi.json
"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api.routers import admin, applications, attendance, auth, backups, engagement, payments, shifts
from .domain.errors import (
    AccessDenied, ConflictError, DomainError, EligibilityError, InvalidStateTransition, NotFound,
    ValidationError,
)

app = FastAPI(
    title="GigWork API",
    version="1.0.0",
    description="Günlük ve vardiyalık esnek iş ve personel yönetim platformu – YM 341 projesi. "
                "Olay güdümlü mimari: ShiftCompleted → HoursApproved → EarningsCalculated → PaymentRecordCreated.",
)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://localhost:19006"],
                   allow_methods=["*"], allow_headers=["*"])

STATUS = {
    NotFound: 404, AccessDenied: 403, InvalidStateTransition: 409, ConflictError: 409,
    EligibilityError: 422, ValidationError: 422,
}


@app.exception_handler(DomainError)
async def domain_error_handler(_: Request, exc: DomainError):
    code = next((v for k, v in STATUS.items() if isinstance(exc, k)), 400)
    return JSONResponse(status_code=code, content={"code": exc.code, "message": exc.message, "details": exc.details})


for r in (auth, shifts, applications, attendance, payments, backups, engagement, admin):
    app.include_router(r.router, prefix="/api/v1")


@app.get("/health", tags=["Sistem"])
def health():
    return {"status": "ok"}
