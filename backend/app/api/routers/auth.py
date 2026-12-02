"""Modül A – kayıt, giriş, profil, çalışma konumları, belgeler (D)."""
from fastapi import APIRouter, Depends, status

from ...domain.entities import AvailabilityWindow
from ...domain.geo import GeoPoint
from ..deps import current_user, get_container, plain
from ..schemas import (
    BusinessRegisterIn,
    DocumentIn,
    LocationIn,
    LoginIn,
    ReviewIn,
    TokenOut,
    WorkerProfilePatch,
    WorkerRegisterIn,
)

router = APIRouter(tags=["Kimlik ve Profil"])


@router.post("/auth/register/worker", status_code=status.HTTP_201_CREATED)
def register_worker(body: WorkerRegisterIn, c=Depends(get_container)):
    u = c.accounts.register_worker(
        email=body.email, password=body.password, full_name=body.full_name, phone=body.phone,
        city=body.city, district=body.district, home=GeoPoint(body.home.lat, body.home.lng),
        experience_years=body.experience_years, skills={s.lower() for s in body.skills},
        availability=[AvailabilityWindow(a.weekday, a.start, a.end) for a in body.availability],
        max_travel_km=body.max_travel_km)
    return plain(u)


@router.post("/auth/register/business", status_code=status.HTTP_201_CREATED)
def register_business(body: BusinessRegisterIn, c=Depends(get_container)):
    return plain(c.accounts.register_business(**body.model_dump()))


@router.post("/auth/login", response_model=TokenOut)
def login(body: LoginIn, c=Depends(get_container)):
    return TokenOut(access_token=c.accounts.login(body.email, body.password))


@router.get("/me")
def me(user=Depends(current_user), c=Depends(get_container)):
    out = plain(user)
    if user.role.value == "WORKER":
        out["profile"] = plain(c.store.workers.get(user.id))
    elif user.business_id:
        out["business"] = plain(c.store.businesses.get(user.business_id))
    return out


@router.patch("/workers/{worker_id}/profile")
def update_profile(worker_id: str, body: WorkerProfilePatch, user=Depends(current_user), c=Depends(get_container)):
    changes = body.model_dump(exclude_none=True)
    if body.home is not None:
        changes["home"] = GeoPoint(body.home.lat, body.home.lng)
    if body.availability is not None:
        changes["availability"] = [AvailabilityWindow(a.weekday, a.start, a.end) for a in body.availability]
    return plain(c.accounts.update_worker_profile(user, worker_id, **changes))


@router.get("/workers/{worker_id}/history")
def worker_history(worker_id: str, user=Depends(current_user), c=Depends(get_container)):
    return c.accounts.worker_history(user, worker_id)


@router.post("/businesses/{business_id}/locations", status_code=status.HTTP_201_CREATED)
def add_location(business_id: str, body: LocationIn, user=Depends(current_user), c=Depends(get_container)):
    loc = c.accounts.add_location(user, business_id, name=body.name, address=body.address, city=body.city,
                                  district=body.district, center=GeoPoint(body.center.lat, body.center.lng),
                                  radius_m=body.radius_m)
    return plain(loc)


@router.post("/documents", status_code=status.HTTP_201_CREATED)
def upload_document(body: DocumentIn, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.accounts.upload_document(user, **body.model_dump()))


@router.get("/documents")
def my_documents(user=Depends(current_user), c=Depends(get_container)):
    return plain(c.store.documents.list(lambda d: d.worker_id == user.id))


@router.post("/admin/documents/{document_id}/review")
def review_document(document_id: str, body: ReviewIn, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.accounts.review_document(user, document_id, body.approve, body.note))
