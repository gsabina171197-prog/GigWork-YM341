"""Demo verisi – PDF'teki örnek vardiya ilanları ile (temsili ücretler)."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta
from decimal import Decimal

from .container import Container
from .domain.entities import AvailabilityWindow
from .domain.geo import GeoPoint

PASSWORD = "Demo12345!"

# İstanbul'da temsili koordinatlar
FUAR = GeoPoint(40.9937, 28.8000)      # Yeşilköy fuar alanı
DEPO = GeoPoint(41.0700, 28.6600)      # Esenyurt depo
AVM = GeoPoint(41.0766, 29.0140)       # Levent mağaza
SALON = GeoPoint(41.0422, 29.0083)     # Beşiktaş etkinlik salonu


def next_weekday(base: date, weekday: int) -> date:
    return base + timedelta(days=(weekday - base.weekday()) % 7 or 7)


def seed(c: Container) -> dict:
    acc, sh = c.accounts, c.shifts
    admin = acc.create_platform_admin(email="admin@gigwork.local", password=PASSWORD, full_name="Platform Yöneticisi")

    etk = acc.register_business(email="ik@etkinlikpro.local", password=PASSWORD, full_name="Ayşe Demir",
                                phone="05550000001", business_name="EtkinlikPro Organizasyon", sector="Etkinlik")
    lojistik = acc.register_business(email="ops@hizlidepo.local", password=PASSWORD, full_name="Mehmet Kaya",
                                     phone="05550000002", business_name="HızlıDepo Lojistik", sector="Depo")
    for u in (etk, lojistik):
        c.admin.review_business(admin, u.business_id, approve=True)

    fuar = acc.add_location(etk, etk.business_id, name="Fuar Alanı", address="Yeşilköy, Bakırköy",
                            city="İstanbul", district="Bakırköy", center=FUAR, radius_m=300)
    salon = acc.add_location(etk, etk.business_id, name="Etkinlik Salonu", address="Beşiktaş",
                             city="İstanbul", district="Beşiktaş", center=SALON, radius_m=150)
    depo = acc.add_location(lojistik, lojistik.business_id, name="Esenyurt Depo", address="Esenyurt",
                            city="İstanbul", district="Esenyurt", center=DEPO, radius_m=250)
    avm = acc.add_location(lojistik, lojistik.business_id, name="Levent Mağaza", address="Levent",
                           city="İstanbul", district="Beşiktaş", center=AVM, radius_m=200)

    workers = []
    specs = [
        ("Ali Yılmaz", {"karsilama", "iletisim"}, GeoPoint(41.0430, 29.0050)),
        ("Zeynep Arslan", {"karsilama", "iletisim", "ingilizce"}, GeoPoint(41.0500, 29.0100)),
        ("Can Öztürk", {"paketleme", "forklift"}, GeoPoint(41.0300, 28.6800)),
        ("Elif Şahin", {"paketleme", "sayim"}, GeoPoint(41.0600, 28.7000)),
        ("Burak Çelik", {"sayim", "paketleme"}, GeoPoint(41.0700, 29.0000)),
        ("Selin Aydın", {"karsilama", "iletisim"}, GeoPoint(41.0100, 28.8200)),
        ("Emre Koç", {"karsilama", "iletisim"}, GeoPoint(41.0450, 29.0000)),
        ("Deniz Kurt", {"sayim"}, GeoPoint(41.0800, 29.0200)),
    ]
    for i, (name, skills, home) in enumerate(specs, start=1):
        u = acc.register_worker(email=f"calisan{i}@gigwork.local", password=PASSWORD, full_name=name,
                                phone=f"0555100000{i}", city="İstanbul", district="—", home=home,
                                experience_years=i % 4, skills=skills, max_travel_km=40)
        workers.append(u)
        d = acc.upload_document(u, doc_type="KIMLIK", file_ref=f"s3://docs/{u.id}/kimlik.pdf", expires_at=None)
        acc.review_document(admin, d.id, approve=True)
        if "forklift" in skills:
            d = acc.upload_document(u, doc_type="FORKLIFT_EHLIYETI", file_ref=f"s3://docs/{u.id}/forklift.pdf",
                                    expires_at=c.clock.now().date() + timedelta(days=365))
            acc.review_document(admin, d.id, approve=True)

    today = c.clock.now().date()
    sat = next_weekday(today, 5)
    wed = next_weekday(today, 2)
    at = lambda d, h, m=0: datetime.combine(d, time(h, m))  # noqa: E731
    shifts = [
        sh.create_shift(etk, etk.business_id, location_id=fuar.id, title="Fuar görevlisi", category="etkinlik",
                        description="Stant yönlendirme ve ziyaretçi karşılama", start_at=at(wed, 9),
                        end_at=at(wed, 18), headcount=8, hourly_rate=Decimal("250"), break_minutes=60,
                        required_skills={"karsilama"}, required_documents={"KIMLIK"}, publish=True),
        sh.create_shift(lojistik, lojistik.business_id, location_id=depo.id, title="Depo paketleme",
                        category="depo", description="E-ticaret sipariş paketleme", start_at=at(wed, 8),
                        end_at=at(wed, 16), headcount=5, hourly_rate=Decimal("220"), break_minutes=30,
                        required_skills={"paketleme"}, required_documents={"KIMLIK"}, publish=True),
        sh.create_shift(lojistik, lojistik.business_id, location_id=avm.id, title="Mağaza sayımı",
                        category="perakende", description="Gece envanter sayımı", start_at=at(wed, 22),
                        end_at=at(wed + timedelta(days=1), 6), headcount=10, hourly_rate=Decimal("300"),
                        required_skills={"sayim"}, required_documents={"KIMLIK"}, publish=True),
        sh.create_shift(etk, etk.business_id, location_id=salon.id, title="Etkinlik karşılama",
                        category="etkinlik", description="Davetli karşılama ve vestiyer", start_at=at(sat, 17),
                        end_at=at(sat, 23), headcount=4, hourly_rate=Decimal("260"),
                        required_skills={"karsilama"}, required_documents={"KIMLIK"}, publish=True),
    ]
    return {"admin": admin, "businesses": [etk, lojistik], "workers": workers, "shifts": shifts,
            "locations": [fuar, salon, depo, avm]}
