"""Modül K – yedek çalışan teklifleri."""
from fastapi import APIRouter, Depends

from ..deps import current_user, get_container, plain

router = APIRouter(tags=["Yedek Çalışan"])


@router.get("/backup-offers")
def my_offers(user=Depends(current_user), c=Depends(get_container)):
    return plain(c.backups.my_offers(user))


@router.post("/backup-offers/{offer_id}/accept")
def accept_offer(offer_id: str, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.backups.accept_offer(user, offer_id))


@router.post("/backup-offers/{offer_id}/decline")
def decline_offer(offer_id: str, user=Depends(current_user), c=Depends(get_container)):
    return plain(c.backups.decline_offer(user, offer_id))
