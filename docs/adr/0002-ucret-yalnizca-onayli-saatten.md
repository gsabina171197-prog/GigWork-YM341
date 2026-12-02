# ADR-0002: Ücret yalnızca onaylanmış saatten hesaplanır

**Durum:** Kabul edildi · **Kayıt tarihi:** 2026-11-10

## Bağlam
Proje tanımı: "Vardiyanın tamamlanması tek başına kesin ücret hesabı oluşturmayacak." GPS hatası, erken ayrılma veya eksik çıkış kaydı ücrete otomatik yansımamalı.

## Değerlendirilen seçenekler
1. **Check-out anında ücret hesapla, sonra düzelt** – hızlı; ancak hatalı tutarlar ödeme kaydına girer, geri alma gerekir.
2. **Gece toplu hesaplama (batch)** – basit; ancak onay süreci ve itiraz ile bağlantısız.
3. **Ücreti yalnızca `HoursApproved` olayına bağla (seçilen)**.

## Karar
`ShiftCompleted` olayına ücret modülü **abone olmaz**. Kazanç yalnızca `HoursApproved` olayıyla, işletmenin (uyuşmazlıkta platform yöneticisinin) onayladığı dakika üzerinden hesaplanır. Sınır dışı, düşük GPS doğruluğu, geç giriş veya eksik çıkış bayrağı olan kayıtlar açıklama girilmeden onaylanamaz.

## Gerekçe
Konum doğrulaması bir kanıttır, onay değildir; son karar sorumluluğu işletmededir. Böylece itiraz süreci de aynı olay zincirine bağlanır.

## Sonuçlar
(+) Hatalı GPS ücrete yansımaz; her ödeme bir onaya ve denetim kaydına dayanır.
(−) İşletme onay vermezse ödeme gecikir; bunun için bekleyen onaylar ekranı ve bildirimler eklenmiştir.

## Kodda karşılığı
`AttendanceService.approve_hours`, `PayrollService.on_hours_approved`, `domain/events.py`.

## Doğrulama
`test_scenario2_and_5_location_checkin_approval_and_daily_payment`, `test_geofence_violation_requires_manual_review`, `test_check_in_outside_geofence_is_flagged_and_needs_note_to_approve` (HTTP).
