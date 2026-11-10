# Sabina Gasimova — bireysel teknik katkı ve mimari savunma

**Tek kişilik proje olarak sunulur.** Ortak çalışma başlangıcından kalan başka kişilerin geçmiş katkılarına dair bu arşivde kanıt yer almamaktadır; bu dosya arşivde görünen teknik kapsamı açıklar, olmayan commit sahipliği iddia etmez.

## Dosya odaklı beş iş paketi

1. **İP-1 — Analiz, çekirdek ve UML:** `app/domain/states.py`, `entities.py`, `events.py`, `infrastructure/event_bus.py`, `container.py`, `docs/adr/`. Domain iş kuralları arayüzden bağımsız tutulur.
2. **İP-2 — Kullanıcı ve güvenlik:** `security.py`, `application/account_service.py`, `api/deps.py`, `application/reporting_service.py`. RBAC/tenant ayrımı ve token imzası.
3. **İP-3 — Vardiya, başvuru, yedek:** `application/shift_service.py`, `application/application_service.py`, `domain/specifications.py`, `application/backup_service.py`. Filtreleme, uyumluluk, kontenjan ve kilit.
4. **İP-4 — Yoklama, ödeme, rapor:** `application/attendance_service.py`, `domain/geo.py`, `domain/pricing.py`, `application/payroll_service.py`. Onaylı sürenin ücret zincirini başlatması; gece/hafta sonu primi.
5. **İP-5 — Entegrasyon ve doğrulama:** `backend/tests/` (68 test), `docs/diagrams/`, `.github/workflows/ci.yml`, `frontend/prototype/`, rapor. GitHub CI dosyası tanımlı, platformda çalıştığı henüz kanıtlı değil.

## Dört mimari karar, alternatif ve gerekçe

- **ADR-0001:** Mikroservis yerine modüler monolit: yerel geliştirme ve dağıtım maliyetini azaltır, domain/uygulama/altyapı ayrımı korunur. Servisleşme ileride outbox-kuyruk ile mümkün.
- **ADR-0002:** Check-out ücret hesaplamaz. `ShiftCompleted` bir iş akışı olayıdır; `HoursApproved` olmadan `EarningsCalculated` üretilmez, manuel incelemeye olanak tanır.
- **ADR-0003:** Aynı boş kontenjanın eşzamanlı kabulü için bellek içi `RLock` kullanılır; SQL şemasında kısmi eşsiz indeks alternatif güvence olarak tasarlanmıştır, **çalışan DB adapteri yoktur**.
- **ADR-0004:** Ücrette Strategy + sürümlü `PayRuleConfig`, yeni prim kuralı için hesaplayıcıyı değiştirme gereksinimini azaltır.

## Savunmada gösterilecek kritik kod

- **State:** `Assignment.accept()` işlevi durum sınıfına devreder; geçersiz geçiş `InvalidStateTransition` ile 409 olur.
- **Specification:** uygunluk kuralları birleşir; tek başarısız kural yerine neden listesi dönebilir.
- **Observer:** `EventBus.publish` kuyrukla dinleyicileri tetikler; ödeme ve bildirim aboneleri ayrıdır.
- **Strategy:** `PayCalculator` temel, gece ve hafta sonu kalemlerini farklı nesnelerden üretir.
- **RBAC:** `require_business` işverenler arası veri ayrımı sağlar.
- **Test:** `pytest -k scenario2 -v` ile checkout sonrası kazanç oluşmadığını, saat onayı sonrası oluştuğunu göster.

## Açık sınırlamalar

- Demo saklama in-memory'dir, kapatılınca veri kaybolur; `db/schema.sql` yalnız hedef veritabanı şemasıdır.
- Varsayılan secret ve demo hesapları yalnız yerel sunum içindir, üretim güvenliğine uygun değildir.
- Gerçek ödeme/SGK/vergi entegrasyonu ve API yük testleri uygulanmış olarak sunulmaz.
- GitHub geçmişi ZIP'te yoktur: commit/PR/issue/CI bağlantıları gerçek hesabınızdan alınmalıdır.
- Yapay zekâ destekli taslak, test ve dokümantasyon kullanımı raporun 7.7 bölümünde belirtildiği şekilde şeffaf biçimde açıklanmalıdır.
