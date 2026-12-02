"""GigWork REST API – FastAPI uygulaması.

Çalıştırma:  uvicorn app.main:app --reload
Dokümantasyon: http://localhost:8000/docs (Swagger UI), /redoc, /openapi.json
"""
from pathlib import Path
import os

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .api.persistence import PersistenceMiddleware
from .api.routers import (
    admin,
    applications,
    attendance,
    auth,
    backups,
    demo,
    engagement,
    payments,
    shifts,
)
from .domain.errors import (
    AccessDenied,
    ConflictError,
    DomainError,
    EligibilityError,
    InvalidStateTransition,
    NotFound,
    ValidationError,
)
app = FastAPI(
    title="GigWork API",
    version="1.3.0",
    description="Günlük ve vardiyalık esnek iş ve personel yönetim platformu – YM 341 projesi. "
                "Olay güdümlü mimari: ShiftCompleted → HoursApproved → EarningsCalculated → PaymentRecordCreated.",
)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:19006"],
                   allow_methods=["*"], allow_headers=["*"])

app.add_middleware(PersistenceMiddleware)

STATUS = {
    NotFound: 404, AccessDenied: 403, InvalidStateTransition: 409, ConflictError: 409,
    EligibilityError: 422, ValidationError: 422,
}


@app.exception_handler(DomainError)
async def domain_error_handler(_: Request, exc: DomainError):
    code = next((v for k, v in STATUS.items() if isinstance(exc, k)), 400)
    return JSONResponse(status_code=code, content={"code": exc.code, "message": exc.message, "details": exc.details})


for r in (auth, shifts, applications, attendance, payments, backups, engagement, admin, demo):
    app.include_router(r.router, prefix="/api/v1")


@app.get("/api/health", tags=["Sistem"])
def health():
    return {"status": "ok", "storage": "postgresql"} if os.environ.get("GIGWORK_DATABASE_URL") else {"status": "ok"}


# Web arayüzü (frontend/web) aynı sunucudan servis edilir: http://localhost:8000/
WEB_DIR = Path(__file__).resolve().parents[2] / "frontend" / "web"
if WEB_DIR.is_dir():
    app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
