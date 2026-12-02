# GigWork REST API (v1)

Web arayüzü: `/` (aynı sunucu) · Taban adres: `/api/v1` · Kimlik doğrulama: `Authorization: Bearer <token>` · Canlı, etkileşimli dokümantasyon: `/docs` (Swagger UI), `/redoc`, `/openapi.json` (FastAPI tarafından Pydantic şemalarından otomatik üretilir).

## Hata biçimi

```json
{"code": "NOT_ELIGIBLE", "message": "Bu vardiyaya başvuru koşullarını sağlamıyorsunuz", "details": ["Eksik beceri: karsilama"]}
```

| Kod | HTTP | Anlam |
|---|---|---|
| NOT_FOUND | 404 | Kayıt yok |
| ACCESS_DENIED | 403 | Rol / işletme izolasyonu ihlali |
| INVALID_STATE_TRANSITION | 409 | State deseni geçişe izin vermiyor |
| CONFLICT | 409 | Eşzamanlı işlem kaynağı tüketti (ör. yedek kontenjan) |
| NOT_ELIGIBLE | 422 | Specification kuralları sağlanmadı (nedenler `details` içinde) |
| VALIDATION_ERROR | 422 | İş kuralı / girdi hatası |

## Uç noktalar

| Metot | Yol | Rol | Açıklama | Modül |
|---|---|---|---|---|
| POST | `/auth/register/worker` | Herkes | Çalışan kaydı (profil, beceri, müsaitlik) | A |
| POST | `/auth/register/business` | Herkes | İşletme kaydı (yönetici onayı bekler) | A |
| POST | `/auth/login` | Herkes | Giriş; imzalı erişim token'ı döner | A |
| GET | `/me` | Tümü | Oturumdaki kullanıcı ve profil | A |
| PATCH | `/workers/{id}/profile` | Çalışan | Profil, beceri, müsaitlik ve mesafe güncelleme | A |
| GET | `/workers/{id}/history` | Çalışan/Admin | Geçmiş işler | A |
| POST | `/businesses/{id}/locations` | İşletme | Çalışma konumu + coğrafi sınır | A, G |
| POST | `/documents` | Çalışan | Belge yükleme (tür, geçerlilik) | D |
| GET | `/documents` | Çalışan | Kendi belgeleri | D |
| POST | `/admin/documents/{id}/review` | Platform yön. | Belge onay/ret | D, N |
| POST | `/businesses/{id}/shifts` | İşletme | Vardiya ilanı oluştur (taslak/yayında) | B |
| GET | `/businesses/{id}/shifts` | İşletme | İşletmenin ilanları | B |
| PATCH | `/shifts/{id}` | İşletme | İlan düzenle (State: DRAFT/OPEN) | B |
| POST | `/shifts/{id}/publish` | İşletme | İlanı yayımla → ShiftPublished | B, L |
| POST | `/shifts/{id}/cancel` | İşletme | İlanı iptal et | B, F |
| GET | `/shifts/search` | Tümü | İl/ilçe, kategori, tarih, saat, ücret, beceri, puan, mesafe filtresi | C |
| GET | `/shifts/{id}` | Tümü | İlan detayı, tahmini kazanç, gerekli belgeler | C |
| GET | `/shifts/{id}/eligibility` | Çalışan | Uygunluk sonucu ve nedenleri (Specification) | E |
| POST | `/shifts/{id}/applications` | Çalışan | Başvuru | E |
| GET | `/shifts/{id}/applications` | İşletme | Aday listesi (puan, güvenilirlik) | E |
| POST | `/applications/{id}/accept` | İşletme | Kabul; kontenjan dolunca FULL | E, F |
| POST | `/applications/{id}/reject` | İşletme | Ret | E |
| POST | `/applications/{id}/withdraw` | Çalışan | Başvuruyu geri çek | E |
| POST | `/assignments/{id}/cancel` | Çalışan/İşletme | Onaylı vardiya iptali → yedek süreci | F, K |
| GET | `/workers/{id}/calendar` | Çalışan | Vardiya takvimi | E |
| POST | `/assignments/{id}/check-in` | Çalışan | Konumla giriş (sınır, doğruluk, geç kalma) | G |
| POST | `/assignments/{id}/check-out` | Çalışan | Konumla çıkış → ShiftCompleted | G |
| POST | `/assignments/{id}/no-show` | İşletme | Gelmeme kaydı → NoShowRecorded | F, K |
| GET | `/businesses/{id}/pending-approvals` | İşletme | Onay bekleyen saatler, uyarılar | F, G |
| POST | `/assignments/{id}/approve-hours` | İşletme | Saat onayı → HoursApproved | F, H |
| POST | `/assignments/{id}/dispute` | Çalışan/İşletme | Uyuşmazlık aç | F |
| POST | `/admin/assignments/{id}/resolve-dispute` | Platform yön. | Uyuşmazlık kararı → HoursApproved | F, N |
| GET | `/assignments/{id}/earnings` | Çalışan/İşletme | Ücret kalemleri (çalışan hizmet bedelini görmez) | H |
| GET | `/workers/{id}/earnings` | Çalışan | Günlük kazanç, onay bekleyen saat, ödeme geçmişi | I |
| GET | `/businesses/{id}/service-fees` | İşletme | Günlük personel maliyeti ve hizmet bedeli | I, M |
| POST | `/admin/payments/{id}/status` | Platform yön. | Ödeme durumu simülasyonu | I |
| GET | `/backup-offers` | Çalışan | Bekleyen yedek teklifleri | K |
| POST | `/backup-offers/{id}/accept` | Çalışan | Teklifi kabul (tek kontenjan → tek çalışan) | K |
| POST | `/backup-offers/{id}/decline` | Çalışan | Teklifi reddet → sonraki dalga | K |
| POST | `/assignments/{id}/ratings` | Çalışan/İşletme | 1–5 yıldız + ölçütler + yorum | J |
| GET | `/ratings/{ratee_id}` | Tümü | Değerlendirmeler | J |
| GET | `/notifications` | Tümü | Bildirim kutusu | L |
| POST | `/notifications/{id}/read` | Tümü | Okundu işaretle | L |
| GET | `/businesses/{id}/reports` | İşletme | Karşılanma oranı, saat, gelmeme, maliyet | M |
| POST | `/admin/businesses/{id}/review` | Platform yön. | İşletme hesabı denetimi | N |
| POST | `/admin/users/{id}/status` | Platform yön. | Hesap askıya alma/aktifleştirme | N |
| GET | `/admin/pay-rules` | Platform yön. | Geçerli ücret kuralları | N, H |
| PUT | `/admin/pay-rules` | Platform yön. | Ücret kuralı yeni sürüm | N, H |
| POST | `/complaints` | Tümü | Şikâyet/itiraz | N |
| POST | `/admin/complaints/{id}/resolve` | Platform yön. | Şikâyet sonuçlandır | N |
| GET | `/admin/stats` | Platform yön. | Platform vardiya/gelir istatistikleri | N |
| GET | `/admin/audit-log` | Platform yön. | İşlem kayıtları (olay günlüğü) | N |
| POST | `/admin/jobs/run` | Platform yön. | Zamanlanmış işleri tetikle | F, G, K, D |
| GET | `/workers/{id}/assignments` | Çalışan | Tüm başvuru/atamalar: vardiya, kazanç, ödeme ve değerlendirme durumu | E, I |
| GET | `/admin/documents` | Platform yön. | Belge onay kuyruğu (durum filtresi) | D, N |
| GET | `/admin/businesses` | Platform yön. | İşletme listesi ve denetim durumu | N |
| GET | `/admin/users` | Platform yön. | Kullanıcı listesi | N |
| GET | `/admin/payments` | Platform yön. | Tüm günlük ödeme kayıtları | I, N |
| GET | `/admin/disputes` | Platform yön. | Açık saat uyuşmazlıkları | F, N |
| GET | `/admin/complaints` | Platform yön. | Şikâyet listesi | N |
| GET | `/demo/status` | Herkes | Demo modu ve platform saati | Demo |
| POST | `/demo/clock` | Herkes (yalnız demo) | Platform saatini ayarla/ileri al; zamanlanmış işleri çalıştır | Demo |
| POST | `/demo/reset` | Herkes (yalnız demo) | Demo verisini yeniden yükle | Demo |

> Demo uç noktaları yalnızca `GIGWORK_DEMO=1` (varsayılan) iken açıktır; üretimde `GIGWORK_DEMO=0` ile kapatılır.

## Örnek: uçtan uca akış

```bash
TOKEN=$(curl -s -X POST localhost:8000/api/v1/auth/login -H "Content-Type: application/json" \
  -d '{"email":"calisan1@gigwork.local","password":"Demo12345!"}' | jq -r .access_token)
curl -s "localhost:8000/api/v1/shifts/search?city=İstanbul&category=etkinlik&sort=rate" -H "Authorization: Bearer $TOKEN"
curl -s -X POST localhost:8000/api/v1/shifts/<SHIFT_ID>/applications -H "Authorization: Bearer $TOKEN"
curl -s -X POST localhost:8000/api/v1/assignments/<ID>/check-in -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" -d '{"lat":40.9937,"lng":28.8,"accuracy_m":8}'
```
