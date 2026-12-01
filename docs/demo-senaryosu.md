# Canlı Sunum Senaryosu (≈ 10 dakika)

Hazırlık: `cd backend && uvicorn app.main:app` → tarayıcıda **http://localhost:8000**. Sunuma başlamadan önce üst şeritteki **Veriyi sıfırla** düğmesine bas. Tüm demo şifreleri `Demo12345!`.

Üst şeritteki **demo saati**, zamana bağlı kuralları (giriş penceresi, geç kalma, gelmeme, teklif süresi) canlı gösterebilmek için platform saatini ileri alır. Saat değişince zamanlanmış işler (vardiya başlatma, gelmeme taraması, teklif süresi, vardiya tamamlama) hemen çalışır.

| # | Kim | Ekran | Ne gösterilir | Anlatılacak mimari nokta |
|---|---|---|---|---|
| 1 | — | Giriş | Rol bazlı demo hesapları | RBAC, imzalı token |
| 2 | Ali (çalışan) | İş Ara | İl, kategori, ücret, mesafe filtreleri | Modül C |
| 3 | Ali | *Mağaza sayımı* detayı | “Eksik beceri: sayim” → başvuru kapalı | **Specification**: tüm ret nedenleri toplanır |
| 4 | Ali | *Fuar görevlisi* detayı | Tahmini kazanç kalemleri, uygunluk listesi, coğrafi sınır | **Strategy** (tahmin), Modül D/E |
| 5 | Ali | Vardiyalarım → *Kongre karşılama* → **Demo: başlangıca git** → **Giriş yap** → *Demo: iş yerindeyim* | Sınır içinde, 48 m | Modül G, **State**: ACCEPTED → CHECKED_IN |
| 6 | Şerit | Saati **+41 dk** ileri al (veya tarih/saat seç) | Toast: “1 gelmeme kaydı → yedek teklifleri gönderildi” | Zeynep gelmedi → `NoShowRecorded` → **Observer** → BackupService |
| 7 | Emre (`calisan7@gigwork.local`) | Yedek Teklifler → **Kabul et** | Süreli teklif, sayaç | Tek kontenjan = tek çalışan (kilit + kısmi unique index) |
| 8 | Emre → Ali | Vardiyalarım → **Demo: bitişe git** → **Çıkış yap** (Ali: *Demo: 2 km uzaktayım*) | Ali’nin kaydı “Sınır dışı” | Check-out yalnızca `ShiftCompleted` üretir – **ücret hesaplanmaz** |
| 9 | Ayşe (işletme) | Saat Onayı | Önerilen süreler, uyarı rozetleri; açıklamasız onay engeli | Konum doğrulaması ≠ ücret onayı (ADR-0002) |
| 10 | Ayşe | **Onayla** | Toast: çalışan kazancı + hizmet bedeli + toplam | `HoursApproved → EarningsCalculated → PaymentRecordCreated` |
| 11 | Ali | Vardiyalarım → Geçmiş → **Ücret dökümü** | Temel ücret + hafta sonu/gece farkı ayrı kalem | **Strategy**, kural sürümü |
| 12 | Ayşe | Genel Bakış / İlan yönetimi | Karşılanma oranı, gelmeme, maliyet; Zeynep “Gelmedi”, Emre “Yedek” | Modül M |
| 13 | Yönetici | İşlem Kayıtları | Olay zinciri sırasıyla görünür | Append-only event log / outbox |
| 14 | Yönetici | Uyuşmazlıklar → **Kararı uygula** | Ödeme kaydı otomatik oluşur | Aynı olay zinciri yeniden kullanılır |
| 15 | Yönetici | Ücret Kuralları | Gece farkını değiştir → yeni sürüm | OCP + sürümlü kurallar |
| 16 | — | Tarayıcıyı daralt / telefonda aç | Mobil alt menü | Duyarlı arayüz |

**Olası soru:** “Bu saat ileri alma üretimde de var mı?” → Hayır; `GIGWORK_DEMO=0` ile kapanır. Üretimde zamanlanmış işleri bir zamanlayıcı (ör. her 5 dk) `run_scheduled_jobs()` ile çalıştırır.

**Yedek plan:** İnternet gerekmez; tüm arayüz ve API yerel çalışır. Sunucu açılmazsa `docs/ui/app/` altındaki ekran görüntüleriyle aynı akış anlatılabilir.
