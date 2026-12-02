# ADR-0001: Katmanlı modüler monolit + süreç içi olay yolu

**Durum:** Kabul edildi · **Kayıt tarihi:** 2026-11-10

## Bağlam
Proje tek geliştirici tarafından, dönem içinde ve tek bir ilişkisel veritabanıyla geliştirilecek. Proje tanımı olay güdümlü bir akış istiyor: `ShiftCompleted → HoursApproved → EarningsCalculated → PaymentRecordCreated` adımları gevşek bağlı olmalı.

## Değerlendirilen seçenekler
1. **Mikroservisler + mesaj kuyruğu (ör. RabbitMQ)** – bağımsız ölçekleme; ancak dağıtık işlem, servis keşfi, ağ hataları ve çoklu dağıtım yükü.
2. **Klasik katmanlı monolit, doğrudan çağrılar** – basit; ancak ödeme/bildirim modülleri devam takibine sıkı bağlanır.
3. **Katmanlı modüler monolit + süreç içi olay yolu (seçilen)**.

## Karar
Tek dağıtım birimi (FastAPI). İçeride Sunum (`api/`) → Uygulama (`application/`) → Domain (`domain/`) ← Altyapı (`infrastructure/`). Modüller arası yan etkiler doğrudan çağrıyla değil, `EventBus` (Observer) üzerinden yayılır; her olay olay günlüğüne yazılır (PostgreSQL'de `event_log` tablosu – outbox).

## Gerekçe
- Bu ölçekte mikroservislerin işletim maliyeti faydasından büyük.
- Olay sözleşmeleri bugünden tanımlı olduğu için ödeme veya bildirim modülü ileride ayrı servise taşınabilir (outbox + broker).
- Domain katmanı framework'ten bağımsız; iş kuralları HTTP/DB olmadan saniyeler içinde test edilir.

## Sonuçlar
(+) Yönetilebilir karmaşıklık, tek veritabanı işlemiyle güçlü tutarlılık, basit dağıtım.
(−) Tek süreç ölçeklemesi; yatay ölçek için durumsuz API kopyaları + veritabanı kısıtları gerekir. Olay yolu süreç içidir; süreç çökerse işlenmemiş olaylar outbox'tan yeniden yayımlanmalıdır (Faz 4).

## Kodda karşılığı
`backend/app/container.py` (composition root), `backend/app/infrastructure/event_bus.py`, `backend/app/application/*_service.py` (abone işleyiciler).

## Doğrulama
`test_scenario2_and_5_location_checkin_approval_and_daily_payment` (olay sırası), `test_audit_log_records_events`.
