import pytest

from app.security import (
    InvalidToken,
    create_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_password_hash_roundtrip():
    h = hash_password("GucluSifre123")
    assert verify_password("GucluSifre123", h)
    assert not verify_password("yanlis-sifre", h)
    assert h != hash_password("GucluSifre123")   # salt


def test_short_password_rejected():
    with pytest.raises(ValueError):
        hash_password("kisa")


def test_token_roundtrip_and_tamper_detection():
    t = create_token("u1", "WORKER")
    assert decode_token(t)["role"] == "WORKER"
    header, payload, sig = t.split(".")
    forged = create_token("u1", "PLATFORM_ADMIN").split(".")[1]
    with pytest.raises(InvalidToken):
        decode_token(f"{header}.{forged}.{sig}")     # rol yükseltme denemesi


def test_token_expiry():
    t = create_token("u1", "WORKER", ttl=10, now=1000)
    with pytest.raises(InvalidToken):
        decode_token(t, now=2000)


def test_login(world):
    c = world["c"]
    token = c.accounts.login("calisan1@gigwork.local", "Demo12345!")
    assert decode_token(token)["role"] == "WORKER"
    from app.domain.errors import AccessDenied
    with pytest.raises(AccessDenied):
        c.accounts.login("calisan1@gigwork.local", "yanlis")
