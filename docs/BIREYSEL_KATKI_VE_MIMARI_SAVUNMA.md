# Sabina Gasimova — teknik katkı ve mimari savunma

**Tek kişilik proje.** Proje grup çalışması olarak başlamış, dönem içinde tek kişilik projeye dönüşmüştür. Geliştirmede yapay zekâ asistanından destek alınmıştır (rapor Bölüm 7.8). Bu dosya depodaki teknik kapsamı ve savunmada açıklanacak kararları özetler; GitHub'da gerçekleşmemiş commit/PR/review geçmişi iddia etmez.

## İş paketleri ve dosyalar

| İP | Kapsam | Ana dosyalar |
|---|---|---|
| İP-1 | Analiz, domain çekirdeği, State, olay altyapısı, bildirim, UML | `domain/states.py`, `entities.py`, `events.py`, `infrastructure/event_bus.py`, `application/notification_service.py`, `container.py`, `docs/adr/`, `docs/diagrams/` |
| İP-2 | Kimlik, güvenlik, RBAC, belge, platform yönetimi | `security.py`, `application/base.py`, `account_service.py`, `reporting_service.py` (AdminService), `api/routers/auth.py`, `admin.py` |
| İP-3 | İlan, arama, başvuru, Specification, yedek çalışan, DB şeması | `application/shift_service.py`, `application_service.py`, `backup_service.py`, `domain/specifications.py`, `db/schema.sql` |
| İP-4 | Giriş–çıkış, Strategy ücret, ödeme, puanlama, rapor | `application/attendance_service.py`, `payroll_service.py`, `rating_service.py`, `domain/geo.py`, `domain/pricing.py` |
| İP-5 | Web arayüzü, demo saati, entegrasyon, test, CI | `frontend/web/`, `api/routers/demo.py`, `backend/tests/`, `.github/workflows/ci.yml` |

## Dört mimari karar (alternatif → gerekçe)

- **ADR-0001 Modüler monolit + olaylar:** Mikroservis yerine tek dağıtım birimi; tek geliştirici ve tek veritabanı için düşük işletim maliyeti. Olay sözleşmeleri sayesinde ileride outbox + kuyrukla servisleşme mümkün.
- **ADR-0002 Check-out ücret üretmez:** `ShiftCompleted` yalnızca iş akışı olayıdır; ücret `HoursApproved` ile başlar. GPS hatası ücrete otomatik yansımaz, uyarılı kayıtlar açıklamasız onaylanamaz.
- **ADR-0003 Tek kontenjan → tek çalışan:** Uygulamada `RLock` ile kritik bölge ve kontenjanın yeniden sayılması; şemada kısmi unique index ikinci güvence olarak tasarlandı (çalışan DB adaptörü henüz yok).
- **ADR-0004 Strategy + sürümlü ücret kuralı:** Her ücret kalemi ayrı strateji; yeni prim hesaplayıcıyı değiştirmeden eklenir; geçmiş kayıtlar kendi kural sürümünü saklar.
- **ADR-0005 Repository + bellek içi referans:** Servisler depo arayüzüne bağımlı; testler DB'siz koşar. Sınırlılık: veri kalıcı değil, PostgreSQL adaptörü Faz 4.
- **ADR-0006 Kimlik doğrulama:** PBKDF2 parola özeti + HMAC imzalı 8 saatlik token; rol, işletme yalıtımı ve "yalnızca kendi kaydın" kontrolleri servis katmanında.
- **ADR-0007 Enjekte edilebilir saat:** Tüm zaman kuralları `Clock` üzerinden; zamanlanmış işler `run_scheduled_jobs()` içinde. Testler belirlenimci, demo saatiyle canlı gösterilebilir.
- **ADR-0008 Derlemesiz web arayüzü:** Saf JS + ES modülleri, FastAPI aynı sunucudan sunar; npm/derleme yok, CORS yok, tek tıkla çalışır.

## Savunmada gösterilecekler

- **State:** `Assignment.check_in()` mevcut durum nesnesine devreder; geçersiz geçiş → 409.
- **Specification:** `application_eligibility()` tüm ret nedenlerini döndürür; arayüzde ilan detayında listelenir.
- **Observer:** `EventBus.publish` kuyrukla abonelere dağıtır; ödeme, yedek ve bildirim aboneleri birbirinden bağımsız.
- **Strategy:** `PayCalculator` temel / gece / hafta sonu / hizmet bedeli kalemlerini ayrı nesnelerden üretir.
- **Canlı:** `docs/demo-senaryosu.md` akışı (arayüzde) ve `pytest -k scenario2 -v` (terminalde).

## Açık sınırlılıklar

Bellek içi depo (sunucu kapanınca veri sıfırlanır), PostgreSQL adaptörü yok, gerçek ödeme/SGK/vergi yok, yerel mobil uygulama yok, API yük testi yapılmadı, demo şifreleri yalnızca yerel sunum içindir.
