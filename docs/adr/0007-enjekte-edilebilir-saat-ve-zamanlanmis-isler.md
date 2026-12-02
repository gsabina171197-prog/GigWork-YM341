# ADR-0007: Enjekte edilebilir saat ve tek noktadan zamanlanmış işler

**Durum:** Kabul edildi · **Kayıt tarihi:** 2026-12-01

## Bağlam
Kuralların çoğu zamana bağlı: son başvuru, en erken giriş (başlangıçtan 30 dk önce), 10 dk geç kalma toleransı, 30 dk sonra gelmeme, 15 dk'lık yedek teklif süresi, vardiyanın tamamlanması. `datetime.now()` doğrudan kullanılırsa bu kurallar ne test edilebilir ne de sunumda gösterilebilir.

## Değerlendirilen seçenekler
1. **`datetime.now()` + testlerde monkeypatch** – kırılgan, global durum.
2. **Zaman dondurma kütüphanesi (freezegun vb.)** – yalnızca testte işe yarar, demo için çözüm değil.
3. **`Clock` nesnesi enjekte etmek + tüm zamanlanmış işleri tek fonksiyonda toplamak (seçilen)**.

## Karar
Tüm servisler `Clock` nesnesinden zaman okur. Zamanlanmış işler (`start_due_shifts`, `attendance.sweep`, `expire_offers`, `complete_finished_shifts`, `scan_expiring_documents`) `run_scheduled_jobs()` içinde toplanır. Üretimde bir zamanlayıcı bunu periyodik çağırır; demo modunda (`GIGWORK_DEMO=1`) arayüzdeki demo saati çubuğu saati ileri alıp aynı fonksiyonu tetikler.

## Sonuçlar
(+) Gece vardiyası, gelmeme ve teklif süresi dolumu testlerde belirlenimci (deterministic); sunumda canlı gösterilebilir.
(−) Demo uç noktaları üretimde `GIGWORK_DEMO=0` ile kapatılmalıdır.

## Kodda karşılığı
`infrastructure/repositories.py` (`Clock`), `container.py` (`run_scheduled_jobs`), `api/routers/demo.py`.

## Doğrulama
`test_backup_offers_expire_and_next_wave_is_sent`, `test_missing_check_out_is_closed_by_sweep_and_flagged`, `test_backup_worker_assigned_after_start_is_not_marked_no_show_immediately`.


## v1.2.0 doğrulama notu
Clock gerçek zamanı Europe/Istanbul ile üretir; offset-aware girişler aynı yerel saate dönüştürülür. Demo saat/reset yalnız açık demo + loopback koşulunda. Windows için tzdata bağımlılığı eklenmiştir.
