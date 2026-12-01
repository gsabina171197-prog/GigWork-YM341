# Test Raporu

Komut: `cd backend && pytest -v` · Ortam: Python 3.13, bağımlılıksız domain + servis katmanı.

| Test dosyası | Kapsam | Test sayısı |
|---|---|---|
| test_pricing_strategy.py | Strategy: PDF örneği (2.160 TL), gece vardiyası, hafta sonu, gece yarısını geçen vardiya, mola, prim birikimi, yeni kural ekleme (OCP) | 9 |
| test_state_pattern.py | State: mutlu yol, geçersiz geçişler, uyuşmazlık, gelmeme, vardiya yaşam döngüsü, değişmezler | 16 (parametrik dahil) |
| test_specification_pattern.py | Specification: beceri, belge, belge süresi, çakışma, son başvuru, müsaitlik (gece yarısı), bileşik kurallar, tüm nedenlerin toplanması | 9 |
| test_scenarios.py | PDF §4 Senaryo 1–5 uçtan uca; geofence ve manuel inceleme; eksik çıkış taraması; uyuşmazlık; yedek teklif dalgaları; **eşzamanlı kabul (thread)**; işletme veri izolasyonu; RBAC; kontenjan; puanlama; raporlar; denetim kaydı; ücret kuralı sürümü; arama/filtre; belge süresi; ödeme durum geçişleri, başlangıçtan sonra atanan yedeğin gelmeme süresi | 26 |
| test_security.py | Parola özeti, token imzası, rol yükseltme denemesi, süre dolumu, giriş | 5 |
| test_api.py | HTTP katmanı (FastAPI TestClient): 401, uçtan uca akış, hata→HTTP eşleme, OpenAPI | 4 (fastapi kuruluysa) |

**Sonuç:** 65 geçti, 0 başarısız (API testleri FastAPI kurulu ortamda/CI'da çalışır).

## Kritik senaryoların beklenen–gerçekleşen tablosu

| # | Senaryo | Beklenen | Gerçekleşen |
|---|---|---|---|
| T1 | 8 sa × 250 TL, 20 TL/sa hizmet bedeli | Çalışan 2.000 TL, işletme 2.160 TL | ✔ 2.000,00 / 2.160,00 |
| T2 | 22:00–06:00, 300 TL | Temel 2.400 + gece farkı 600 + bedel 160 ayrı kalem | ✔ |
| T3 | Check-out sonrası | ShiftCompleted var, EarningsCalculated yok | ✔ |
| T4 | Saat onayı | Olay sırası ShiftCompleted → HoursApproved → EarningsCalculated → PaymentRecordCreated | ✔ |
| T5 | HoursApproved iki kez teslim | Tek kazanç + tek ödeme kaydı | ✔ |
| T6 | Sınır dışı giriş | OUTSIDE_GEOFENCE bayrağı; açıklamasız onay reddedilir | ✔ |
| T7 | Gelmeme | Yalnızca uygun adaylara 3 süreli teklif; gelmeyen çalışana teklif yok | ✔ |
| T8 | 3 aday aynı anda kabul | 1 atama, 2 × 409 CONFLICT | ✔ |
| T9 | Başka işletmenin verisi | 403 ACCESS_DENIED | ✔ |
| T10 | Tamamlanmamış vardiyaya puan | Reddedilir | ✔ |

## Arayüz uçtan uca testi (tarayıcı)

Playwright ile tam sunum akışı koşuldu: başvuru → kabul → konumla giriş → demo saatini ileri alma → gelmeme → yedek teklif kabulü → çıkış (sınır dışı) → saat onayı (açıklama zorunluluğu) → ücret dökümü → yönetici olay kayıtları; ayrıca 25 ekranın tamamı ve 390 px mobil görünüm. Konsol hatası ve beklenmeyen 4xx/5xx yanıtı görülmedi. Ekran görüntüleri: `docs/ui/app/`.
