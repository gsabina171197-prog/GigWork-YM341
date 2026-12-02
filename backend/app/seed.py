"""Demo verisi – PDF'teki örnek vardiya ilanları ile (temsili ücretler)."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta
from decimal import Decimal

from .container import Container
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
    districts = {"Ali Yılmaz": "Beşiktaş", "Zeynep Arslan": "Şişli", "Can Öztürk": "Esenyurt", "Elif Şahin": "Avcılar",
                 "Burak Çelik": "Sarıyer", "Selin Aydın": "Bakırköy", "Emre Koç": "Beyoğlu", "Deniz Kurt": "Kağıthane"}
    for i, (name, skills, home) in enumerate(specs, start=1):
        u = acc.register_worker(email=f"calisan{i}@gigwork.local", password=PASSWORD, full_name=name,
                                phone=f"0555100000{i}", city="İstanbul", district=districts[name], home=home,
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


def seed_history(c: Container, d: dict) -> dict:
    """Geçmiş 10 güne ait tamamlanmış vardiyalar üretir (paneller boş görünmesin diye).

    Saat geçici olarak geçmişe alınır; her vardiya gerçek iş akışından geçer:
    ilan → başvuru → kabul → konumla giriş/çıkış → saat onayı → kazanç → ödeme → puanlama.
    Bitince saat eski hâline (gerçek zaman) döner.
    """
    saved = c.clock._fixed
    now = c.clock.now()
    etk, loj = d["businesses"]
    fuar, salon, depo, avm = d["locations"]
    w = {u.full_name: u for u in d["workers"]}
    at = lambda day, h, m=0: datetime.combine(day, time(h, m))  # noqa: E731
    base = now.date() - timedelta(days=10)

    plans = [
        # (işletme, konum, başlık, kategori, gün, başlangıç, bitiş(+gün), ücret, mola, beceri, çalışanlar, gelmeyen)
        (etk, salon, "Konser karşılama", "etkinlik", base, (18, 0), (23, 0, 0), "260", 0, {"karsilama"},
         ["Ali Yılmaz", "Zeynep Arslan", "Emre Koç"], None),
        (loj, depo, "Sabah paketleme", "depo", base + timedelta(days=2), (8, 0), (16, 0, 0), "220", 30, {"paketleme"},
         ["Can Öztürk", "Elif Şahin"], "Burak Çelik"),
        (loj, avm, "Gece envanter sayımı", "perakende", base + timedelta(days=4), (22, 0), (6, 0, 1), "300", 0, {"sayim"},
         ["Deniz Kurt", "Elif Şahin"], None),
        (etk, fuar, "Fuar kurulum desteği", "etkinlik", base + timedelta(days=6), (9, 0), (18, 0, 0), "250", 60,
         {"karsilama"}, ["Selin Aydın", "Ali Yılmaz"], None),
    ]
    stars_w = {"zamaninda_gelme": 5, "gorev_tamamlama": 5, "disiplin": 4}
    stars_b = {"calisma_kosullari": 4, "ilan_dogrulugu": 5, "iletisim": 4}
    for biz, loc, title, cat, day, (sh, sm), (eh, em, plus), rate, brk, skills, names, absent in plans:
        start, end = at(day, sh, sm), at(day + timedelta(days=plus), eh, em)
        c.clock.set(start - timedelta(days=2))
        s = c.shifts.create_shift(biz, biz.business_id, location_id=loc.id, title=title, category=cat,
                                  description="Tamamlanmış örnek vardiya", start_at=start, end_at=end,
                                  headcount=len(names) + (1 if absent else 0), hourly_rate=Decimal(rate),
                                  break_minutes=brk, required_skills=skills, required_documents={"KIMLIK"},
                                  publish=True)
        assigns = {}
        for n in names + ([absent] if absent else []):
            a = c.applications.apply(w[n], s.id)
            c.applications.accept(biz, a.id)
            assigns[n] = a
        c.clock.set(start - timedelta(minutes=7))
        center = loc.geofence.center
        for n in names:
            c.attendance.check_in(w[n], assigns[n].id, center)
        c.clock.set(start + timedelta(minutes=40))
        c.shifts.start_due_shifts()
        c.attendance.sweep()          # gelmeyen çalışan → NO_SHOW (+ yedek arama)
        c.clock.set(end + timedelta(minutes=3))
        for n in names:
            c.attendance.check_out(w[n], assigns[n].id, center)
        c.clock.set(end + timedelta(hours=2))
        for n in names:
            if title == "Fuar kurulum desteği" and n == "Selin Aydın":   # yönetici panelinde çözülecek örnek uyuşmazlık
                c.attendance.dispute(biz, assigns[n].id, "Çalışan vardiyadan yaklaşık 1 saat erken ayrıldı.")
                continue
            c.attendance.approve_hours(biz, assigns[n].id)
            c.ratings.rate(biz, assigns[n].id, stars_w, "Zamanında geldi, işini titizlikle yaptı.")
            c.ratings.rate(w[n], assigns[n].id, stars_b, "Organizasyon iyiydi.")
        c.shifts.complete_finished_shifts()
        c.clock.set(end + timedelta(hours=6))
        c.payroll.run_daily_payout_simulation(start.date())
    for o in c.store.offers.list():          # geçmişteki yedek teklifler kapanmış olsun
        if o.status.value == "PENDING":
            o.status = type(o.status)("EXPIRED")
    c.clock._fixed = saved
    # yönetici kuyrukları için örnekler: onay bekleyen belge, işletme başvurusu, şikâyet
    burak = w["Burak Çelik"]
    c.accounts.upload_document(burak, doc_type="HIJYEN_BELGESI", file_ref=f"s3://docs/{burak.id}/hijyen.pdf",
                               expires_at=c.clock.now().date() + timedelta(days=200))
    c.accounts.register_business(email="info@kampuskafe.local", password=PASSWORD, full_name="Okan Er",
                                 phone="05550000003", business_name="Kampüs Kafe", sector="Yiyecek-İçecek")
    c.admin.file_complaint(w["Zeynep Arslan"], "Ödeme gecikmesi sorusu",
                           "Geçen haftaki vardiyamın ödeme durumunu görmek istiyorum.")
    return d


def seed_demo_timeline(c: Container, d: dict) -> dict:
    """Canlı sunum için yarına ait bir vardiya: Ali ve Zeynep onaylı.

    Senaryo: Ali iş yerinde giriş yapar; Zeynep gelmez → 30 dk sonra gelmeme kaydı →
    uygun yedeklere (Selin, Emre) süreli teklif → biri kabul eder → vardiya sonunda
    çıkış → işletme saat onayı → kazanç ve günlük ödeme kaydı.
    """
    etk = d["businesses"][0]
    fuar = d["locations"][0]
    w = {u.full_name: u for u in d["workers"]}
    day = c.clock.now().date() + timedelta(days=1)
    s = c.shifts.create_shift(etk, etk.business_id, location_id=fuar.id, title="Kongre karşılama görevlisi",
                              category="etkinlik", description="Kongre girişinde yaka kartı dağıtımı ve yönlendirme",
                              start_at=datetime.combine(day, time(9, 0)), end_at=datetime.combine(day, time(14, 0)),
                              headcount=3, hourly_rate=Decimal("270"), break_minutes=30,
                              required_skills={"karsilama"}, required_documents={"KIMLIK"}, publish=True)
    for n in ("Ali Yılmaz", "Zeynep Arslan"):
        a = c.applications.apply(w[n], s.id)
        c.applications.accept(etk, a.id)
    d["demo_shift"] = s
    return d
