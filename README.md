# GigWork – Günlük ve Vardiyalık Esnek İş ve Personel Yönetim Platformu

**Hazırlayan:** Sabina Gasimova  |  **Öğrenci No:** 202303011138

**YM 341 Yazılım Tasarımı ve Mimarisi – Dönem Projesi** · Doğuş Üniversitesi Yazılım Mühendisliği · Danışman: Dr. Öğr. Üyesi Ertuğrul Kıraç

Etkinlik, depo ve perakende işletmelerinin günlük/vardiyalık personel ihtiyacını uçtan uca yöneten platform: vardiya ilanı → başvuru ve uygunluk kontrolü → personel seçimi → **konumla giriş–çıkış** → **işletme saat onayı** → **olay güdümlü ücret hesabı** → **günlük ödeme kaydı** → karşılıklı puanlama; gelmeme durumunda **otomatik yedek çalışan teklifi**.

![Mimari](docs/diagrams/architecture.png)

## Öne çıkanlar

| Beklenti (proje tanımı) | Karşılığı | Kod |
|---|---|---|
| Olay güdümlü mimari, `ShiftCompleted → HoursApproved → EarningsCalculated → PaymentRecordCreated` | Süreç içi EventBus + olay günlüğü (bellek içi); PostgreSQL outbox şeması tasarımı; idempotent işleyiciler | `app/infrastructure/event_bus.py`, `app/application/payroll_service.py` |
| **State** – vardiya ve başvuru durumları | Her durum ayrı sınıf; geçersiz geçiş = `409` | `app/domain/states.py` |
| **Specification** – çalışanın vardiyaya uygunluğu | `&`, `|`, `~` ile birleşen kurallar, tüm ret nedenleri | `app/domain/specifications.py` |
| **Observer** – olaylarla bildirim/ödeme tetikleme | Payroll, Backup, Notification servisleri abone | `app/application/*_service.py` |
| **Strategy** – normal / gece / hafta sonu ücret | Her kalem ayrı strateji ve ayrı satır; sürümlü kural | `app/domain/pricing.py` |
| Konum doğrulaması tek başına ücret onayı sayılmaz | Check-out yalnızca `ShiftCompleted`; ücret yalnızca onaylı dakikadan | ADR-0002 |
| Tek kontenjana yalnızca bir yedek çalışan | Kilit + DB kısmi unique index; thread'li eşzamanlılık testi | ADR-0003 |
| İşletme verileri birbirinden ayrı | Her serviste kiracı (tenant) kontrolü | `app/application/base.py` |
| Kritik durumlar için testler | **68 otomatik test** (PDF'teki 5 senaryonun tamamı dahil) | `backend/tests/` |
| API dokümantasyonu | OpenAPI/Swagger (`/docs`) + `docs/api.md` (52 uç nokta) | `app/api/` |

## Hızlı başlangıç

```bash
cd backend
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
pytest                                                 # 68 test
uvicorn app.main:app --reload                          # http://localhost:8000/docs
```

Demo verisi otomatik yüklenir (`GIGWORK_SEED=0` ile kapatılır). Tüm demo şifreleri: `Demo12345!`

| Rol | E-posta |
|---|---|
| Platform yöneticisi | `admin@gigwork.local` |
| İşletme (EtkinlikPro) | `ik@etkinlikpro.local` |
| İşletme (HızlıDepo) | `ops@hizlidepo.local` |
| Çalışanlar | `calisan1@gigwork.local` … `calisan8@gigwork.local` |

Veritabanı şeması (PostgreSQL 16): `psql -f db/schema.sql`

## Klasör yapısı

```
backend/
  app/
    domain/          # saf iş kuralları: entity, State, Specification, Strategy, olaylar, geo
    application/     # use case servisleri + olay işleyicileri (Observer)
    infrastructure/  # EventBus, Repository/Unit of Work, Clock
    api/             # FastAPI router'ları, şemalar, bağımlılıklar
    container.py     # composition root (bağımlılık enjeksiyonu)
    seed.py          # PDF'teki örnek ilanlarla demo verisi
  tests/             # birim + senaryo + eşzamanlılık + API testleri
db/schema.sql        # PostgreSQL şeması (exclusion/unique kısıtlar, outbox)
docs/
  diagrams/          # UML (use case, sınıf ×3, sıra ×2, durum ×2, bileşen, dağıtım), ER, mimari, Gantt
  ui/                # arayüz prototip ekranları
  adr/               # mimari karar kayıtları
  api.md · test-report.md
frontend/prototype/  # mobil + web panel yüksek doğruluklu HTML prototip
scripts/             # GitHub issue/etiket/kilometre taşı kurulumu
```

## Modül haritası (PDF §3)

| Modül | Servis | API |
|---|---|---|
| A Kayıt/Profil · D Belge | `AccountService` | `routers/auth.py` |
| B İlan · C Arama | `ShiftService` | `routers/shifts.py` |
| E Başvuru/Seçim | `ApplicationService` | `routers/applications.py` |
| F Durum · G Giriş–Çıkış | `AttendanceService` + `states.py` | `routers/attendance.py` |
| H Ücret · I Ödeme | `PayrollService` + `pricing.py` | `routers/payments.py` |
| J Puanlama · L Bildirim · M Rapor | `RatingService`, `NotificationService`, `ReportingService` | `routers/engagement.py` |
| K Yedek Çalışan | `BackupService` | `routers/backups.py` |
| N Platform Yönetimi | `AdminService` | `routers/admin.py` |

## Geliştirici

**Sabina Gasimova** – tek kişilik proje (Doğuş Üniversitesi Yazılım Mühendisliği). Görevler GitHub Issues + Projects panosunda iş paketlerine (İP-1…İP-5) göre izlenir; her paket kendi dalında geliştirilir ve CI'dan geçen Pull Request ile `develop`'a birleşir (bkz. [CONTRIBUTING.md](CONTRIBUTING.md)).

| İş paketi | Kapsam |
|---|---|
| İP-1 | Mimari çekirdek, olay altyapısı, State, bildirim, UML, dokümantasyon |
| İP-2 | Kimlik, profil, belge, RBAC, platform yönetimi |
| İP-3 | İlan, arama, başvuru, Specification, yedek çalışan, ER/DB |
| İP-4 | Giriş–çıkış, Strategy ücret, ödeme, puanlama, raporlama, senaryo testleri |
| İP-5 | Entegrasyon, CI, rapor, teslim |

Geliştirmede bir yapay zekâ asistanından destek alınmıştır (ayrıntı: proje raporu Bölüm 7.7).

> Ücretler temsili olup yasal ücret ve çalışma koşullarının yerine geçmez; hesaplamalar vergi, SGK ve bordro yükümlülüklerini içermez. Gerçek para transferi yapılmaz, ödeme kaydı ve durum simülasyonu tutulur.


## Teslim doğruluğu ve doğrulanmamış GitHub geçmişi

- Bu dağıtım paketi mevcut kaynak kodu üzerinden hazırlanmıştır; **`.git` dizini verilmemiştir**. Bu nedenle geçmiş commit tarihleri, PR, code review, branch protection ve Issues panosunun gerçekleştiği kanıtlanamaz. `scripts/issues.json` GitHub'da gerçekten oluşturulmuş 32 Issue değil, **görev taslağıdır**.
- Yerel test ortamında 68/68 test geçti, satır kapsamı %89 (10.11.2026; `pytest --cov=app`). 52 işlevsel `/api/v1` işlemi vardır; buna ek `/health` uç noktası bulunur. GitHub Actions CI **gerçekten çalıştırılmış değildir**.
- PostgreSQL şeması tasarlanmıştır; referans demo **bellek içi repository** kullanır. Kalıcı PostgreSQL adapteri ve gerçek ödeme entegrasyonu henüz yapılmamıştır.
- Yerel demo için varsayılan `GIGWORK_SECRET` ve örnek kullanıcı parolaları vardır; internetten erişilen üretim ortamında **kullanılmamalıdır**.
- Teslim bağlantıları için bkz. `docs/TESLIM_KANIT_KONTROLU.md`.
