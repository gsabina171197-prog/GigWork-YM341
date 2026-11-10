# ADR-0001: Katmanlı modüler monolit + olay güdümlü iç iletişim

**Durum:** Kabul edildi · **Tarih:** 2026-10-21

## Bağlam
Proje tek geliştirici tarafından, 12 haftada ve tek bir ilişkisel veritabanı ile geliştirilecek. PDF §6 olay güdümlü mimariyi zorunlu kılıyor; ücret zinciri (ShiftCompleted → HoursApproved → EarningsCalculated → PaymentRecordCreated) gevşek bağlı olmalı.

## Karar
Tek dağıtım birimi (FastAPI), içeride Sunum → Uygulama → Domain ← Altyapı katmanları. Modüller arası yan etkiler doğrudan çağrıyla değil, süreç içi `EventBus` (Observer) üzerinden yayılır. Olaylar `event_log` tablosuna (outbox) yazılır.

## Gerekçe
- Mikroservis; dağıtık işlem, servis keşfi ve ağ hataları nedeniyle bu ölçekte gereksiz işletim yükü getirir.
- Olay sözleşmeleri bugünden tanımlandığı için ileride ödeme veya bildirim modülü ayrı servise taşınabilir (outbox + broker).
- Domain katmanı framework'ten bağımsız olduğundan iş kuralları HTTP/DB olmadan saniyeler içinde test edilir.

## Sonuçlar
(+) Tek geliştirici için yönetilebilir karmaşıklık, basit dağıtım, güçlü tutarlılık (tek veritabanı işlemi). (−) Tek süreç ölçeklemesi; yatay ölçek için durumsuz API replikaları + DB kısıtları kullanılır.
