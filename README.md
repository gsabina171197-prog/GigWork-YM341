> **v1.3.0 | PostgreSQL kalıcılık adaptörü.** 111 yerel test başarılı, 3 gerçek PostgreSQL testi atlandı. [Kurulum, kanıt ve sınırlılıklar](docs/POSTGRESQL_v1_3.md). Önceki PDF rapor/sunum v1.2.0 tarihsel sürümdür; güncel durum için bu eki kullanın.

# GigWork – Günlük ve Vardiyalık Esnek İş ve Personel Yönetim Platformu

**YM 341 Yazılım Tasarımı ve Mimarisi – Dönem Projesi** · Doğuş Üniversitesi Yazılım Mühendisliği · Danışman: Dr. Öğr. Üyesi Ertuğrul Kıraç

**Hazırlayan:** Sabina Gasimova · **Öğrenci No:** 202303011138

Etkinlik, depo ve perakende işletmelerinin günlük/vardiyalık personel ihtiyacını uçtan uca yöneten platform: vardiya ilanı → başvuru ve uygunluk kontrolü → personel seçimi → **konumla giriş–çıkış** → **işletme saat onayı** → **olay güdümlü ücret hesabı** → **günlük ödeme kaydı** → karşılıklı puanlama; gelmeme durumunda **otomatik yedek çalışan teklifi**.

![Tanıtım sayfası](docs/ui/app/00-tanitim-sayfasi.png)

![İşletme paneli](docs/ui/app/09-isletme-genel-bakis.png)

| Çalışan – konumla giriş | İşletme – saat onayı | Yönetici – olay kayıtları |
|---|---|---|
| ![](docs/ui/app/05-konumla-giris.png) | ![](docs/ui/app/07-saat-onayi.png) | ![](docs/ui/app/19-islem-kayitlari.png) |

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
| Kritik durumlar için testler | 111 yerel başarılı + 3 gerçek PostgreSQL koşullu test | `backend/tests/` |
| UML diyagramları kodla tutarlı | Her push'ta `scripts/check_uml_consistency.py` sınıf/metot/durum/tablo adlarını kodla karşılaştırır | CI `uml` işi |
| Mimari kararlar | 8 ADR: seçenekler, gerekçe, sonuçlar, kodda karşılığı, doğrulayan testler | `docs/adr/` |
| API dokümantasyonu | OpenAPI/Swagger (`/docs`) + `docs/api.md` (63 uç nokta) | `app/api/` |
| Çalışan ürün arayüzü | Herkese açık tanıtım sayfası + çalışan, işletme ve yönetici panelleri; mobil uyumlu; derleme gerektirmez | `frontend/web/` |
| Ürün / iş modeli | Kaynaklı pazar verisi, rakipler, gelir modeli (varsayımlar işaretli), yol haritası, riskler | `docs/IS_MODELI.md` |
| Sunum | 15 slaytlık proje sunumu (PDF) | `docs/GigWork_YM341_Sunum.pdf` |

## Hızlı başlangıç

**Windows:** `KURULUM_WINDOWS.bat` (bir kez) → `START_GIGWORK_WINDOWS.bat` · **macOS/Linux:** `./start.sh` → tarayıcı http://localhost:8000 açılır.

Elle kurulum:

```bash
cd backend
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
pytest                                                 # 111 yerel + 3 PostgreSQL bağlantılı test
uvicorn app.main:app --reload
```

- **Web arayüzü:** http://localhost:8000
- **API dokümantasyonu (Swagger):** http://localhost:8000/docs

Başlatıcılar GIGWORK_DEMO=1 ve GIGWORK_SEED=1 ayarlayarak demo verisini yükler: yaklaşan ilanlar, geçmiş 10 güne ait tamamlanmış ve ödenmiş vardiyalar, yarın için Ali ve Zeynep'in onaylı olduğu bir “Kongre karşılama” vardiyası, örnek uyuşmazlık, bekleyen belge ve işletme başvurusu (`GIGWORK_SEED=0` ile kapatılır). Tüm demo şifreleri: `Demo12345!`. Üst şeritteki **demo saati** ile zamana bağlı kurallar canlı gösterilebilir (`GIGWORK_DEMO=0` ile kapatılır). Adım adım sunum akışı: [docs/demo-senaryosu.md](docs/demo-senaryosu.md).

| Rol | E-posta |
|---|---|
| Platform yöneticisi | `admin@gigwork.local` |
| İşletme (EtkinlikPro) | `ik@etkinlikpro.local` |
| İşletme (HızlıDepo) | `ops@hizlidepo.local` |
| Çalışanlar | `calisan1@gigwork.local` … `calisan8@gigwork.local` |

**PostgreSQL 16 kalıcı mod:** Docker Desktop → `START_POSTGRES_WINDOWS.bat`. Gerçek çalışma tablosu `db/runtime_schema.sql`; `db/schema.sql` normalleştirilmiş hedef şemadır. [Ayrıntılı kurulum](docs/POSTGRESQL_v1_3.md).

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
  ui/app/            # çalışan uygulamadan ekran görüntüleri
  demo-senaryosu.md  # 7–8 dakikalık canlı sunum akışı
  adr/               # 9 mimari karar kaydı (dizin: docs/adr/README.md)
  api.md · test-report.md
  IS_MODELI.md       # pazar, rakipler, gelir modeli, yol haritası
  GigWork_YM341_Proje_Raporu.pdf · GigWork_YM341_Sunum.pdf
frontend/web/        # çalışan ürün arayüzü (SPA, saf JS – bkz. frontend/web/README.md)
frontend/prototype/  # tasarım aşamasındaki HTML prototip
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

**Sabina Gasimova** – tek kişilik proje (Doğuş Üniversitesi Yazılım Mühendisliği). Görev ve PR şablonları iş paketlerine (İP-1…İP-5) göre hazırlanmıştır; gerçek GitHub Issues/Projects ve PR geçmişi ayrıca doğrulanmalıdır (bkz. [CONTRIBUTING.md](CONTRIBUTING.md)).

| İş paketi | Kapsam |
|---|---|
| İP-1 | Mimari çekirdek, olay altyapısı, State, bildirim, UML, dokümantasyon |
| İP-2 | Kimlik, profil, belge, RBAC, platform yönetimi |
| İP-3 | İlan, arama, başvuru, Specification, yedek çalışan, ER/DB |
| İP-4 | Giriş–çıkış, Strategy ücret, ödeme, puanlama, raporlama, senaryo testleri |
| İP-5 | Entegrasyon, CI, rapor, teslim |

Geliştirmede bir yapay zekâ asistanından destek alınmıştır (ayrıntı: proje raporu Bölüm 7.8).

## Proje durumu ve sınırlılıklar

| Durum | Bileşen |
|---|---|
| ✅ Çalışıyor | REST API (63 `/api/v1` işlemi + `/api/health`), web arayüzü (3 rol, mobil uyumlu), olay zinciri, 4 tasarım deseni, 111 yerel test başarılı, demo verisi ve demo saati |
| 🟡 Kodda uygulandı, DB testi bekliyor | İsteğe bağlı JSONB PostgreSQL transaction adaptörü (`db/runtime_schema.sql`); `START_POSTGRES_WINDOWS.bat`. |
| 🟡 Tasarlandı, uygulanmadı | Normalleştirilmiş PostgreSQL repository eşlemesi ve outbox yayıncısı + mesaj kuyruğu; `db/schema.sql` hedef şema |
| ⛔ Kapsam dışı | Gerçek para transferi (ödeme kaydı ve durum simülasyonu tutulur), vergi/SGK/bordro, yerel (native) mobil uygulama ve push bildirimleri, API yük testi |

Güvenlik notu: demo ve seed varsayılan kapalıdır. Saat/reset yalnız loopback isteklerine açıktır. GIGWORK_SECRET yoksa süreç başına rastgele anahtar oluşturulur; yeniden başlatmada tokenlar geçersizleşir. Gerçek dağıtım için yönetilen güçlü sır, HTTPS, kalıcı depo ve güvenlik testleri gerekir. Demo şifreleri yalnız yerel örnek verilere aittir.

> Ücretler temsili olup yasal ücret ve çalışma koşullarının yerine geçmez; hesaplamalar vergi, SGK ve bordro yükümlülüklerini içermez. Gerçek para transferi yapılmaz, ödeme kaydı ve durum simülasyonu tutulur.
