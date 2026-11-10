# ADR-0002: Ücret yalnızca onaylanan saatten hesaplanır

**Durum:** Kabul edildi · **Tarih:** 2026-10-23

## Karar
`ShiftCompleted` olayına ücret modülü **abone olmaz**. Kazanç yalnızca `HoursApproved` olayıyla, işletmenin (veya uyuşmazlıkta platform yöneticisinin) onayladığı dakika üzerinden hesaplanır. Konum doğrulaması (geofence) tek başına onay sayılmaz; sınır dışı / düşük doğruluk / eksik çıkış kayıtları açıklama girilmeden onaylanamaz.

## Gerekçe
PDF §3-G ve §6: "Vardiyanın tamamlanması tek başına kesin ücret hesabı oluşturmayacak". Hatalı GPS veya erken ayrılma ücrete otomatik yansımamalıdır.

## Doğrulama
`test_scenario2_and_5_location_checkin_approval_and_daily_payment` – check-out sonrası `EarningsCalculated` yoktur; onaydan sonra olay sırası birebir doğrulanır.
