# GigWork – İş Modeli ve Ticarileşme Planı

> Bu belge, YM 341 dönem projesi olarak geliştirilen GigWork prototipinin ürün/iş tarafını özetler.
> **Dürüstlük notu:** GigWork şu an çalışan bir prototiptir (MVP). Henüz gerçek müşterisi, kullanıcısı veya geliri yoktur.
> Aşağıdaki pazar verileri kaynaklıdır; birim ekonomi hesapları ise **varsayıma dayalı örnek senaryolardır** ve açıkça öyle işaretlenmiştir.

## 1. Problem

Etkinlik, depo, perakende ve yiyecek-içecek işletmeleri yoğun günlerde kısa süreli (günlük/vardiyalık) personele ihtiyaç duyar. Bugün bu süreç çoğunlukla telefon, mesaj grupları ve elle tutulan puantajla yürür:

- **Son dakika iptali / gelmeme:** Yerine kimin geleceği telefonla aranarak bulunur.
- **Yoklama belirsizliği:** Çalışanın gerçekten iş yerinde olup olmadığı ve kaç saat çalıştığı tartışmalıdır.
- **Ücret anlaşmazlığı:** Gece/hafta sonu primi, mola ve fazla mesai elle hesaplanır; itiraz kaydı yoktur.
- **Uygunluk riski:** Hijyen belgesi, forklift ehliyeti gibi zorunlu belgelerin süresi kontrol edilmeden kişi sahaya çıkabilir.

## 2. Pazar (kaynaklı veriler)

| Gösterge | Değer | Kaynak |
|---|---|---|
| Araştırma kapsamındaki toplam çalışan | 17.304.307 | İŞKUR, 2025 İşgücü Piyasası Araştırması |
| Açık iş sayısı | 295.503 | İŞKUR, 2025 İPA |
| İşverenin temininde güçlük çektiği kişi sayısı | 398.618 | İŞKUR, 2025 İPA |
| Kısmi süreli çalışma yapan işyeri oranı | %12,3 | İŞKUR, 2025 İPA |
| Türkiye'de yarı zamanlı çalışma oranı | %6,5 (OECD ortalaması ≈ %18) | Milliyet Uzmanpara, 27.03.2026 |
| Esnek saatli ilanlara gelen başvuru farkı | ≈ %50 daha fazla talep | Milliyet Uzmanpara, 27.03.2026 |
| Türkiye'de esnek çalışmayı tercih edenler | 2019: %6 → 2023: %12 | Ekonomist |
| Küresel gig ekonomisi büyüklüğü (2024) | ≈ 557 milyar $ | Ekonomist |

**Yorum:** Türkiye'de yarı zamanlı/esnek çalışma oranı OECD ortalamasının belirgin şekilde altındadır; buna karşın esnek çalışma talebi artmaktadır. İşverenlerin personel temininde güçlük çektiği yüz binlerce pozisyon vardır. Bu iki eğilim, güvenilir ve denetlenebilir bir vardiya eşleştirme altyapısı için fırsat oluşturur.

**İlk hedef segment (başlangıç pazarı):** İstanbul'da etkinlik/organizasyon ve depo-lojistik işletmeleri (tekrarlayan, öngörülebilir vardiya ihtiyacı; konum doğrulamasının değer yarattığı sahalar).

## 3. Çözüm ve farklılaşma

GigWork, ilandan ödemeye kadar tüm akışı tek platformda birleştirir:

1. **Uygunluk kontrolü:** Belge süresi, beceri, puan ve takvim çakışması başvuru anında kontrol edilir (Specification deseni).
2. **Konum doğrulamalı giriş–çıkış:** Coğrafi alan (30–2000 m), GPS doğruluk uyarısı, geç kalma toleransı.
3. **Onaya dayalı ücret:** Çıkış işlemi ücret hesaplamaz; ücret yalnızca işletmenin onayladığı saatten doğar. Gece/hafta sonu primi ve hizmet bedeli kalem kalem gösterilir (Strategy deseni, sürümlü kural).
4. **Otomatik yedek çalışan:** Gelmeme tespit edildiğinde en uygun 3 aday dalgalar halinde 15 dk süreli teklif alır.
5. **Denetim kaydı ve itiraz:** Her kritik işlem olay kaydına yazılır; çalışan onaylanan saate itiraz edebilir.

## 4. Rakipler ve alternatifler

| Alternatif | Güçlü yanı | GigWork'ün farkı |
|---|---|---|
| Telefon / mesaj grupları | Ücretsiz, alışkanlık | Yoklama, ücret ve yedek süreci kayıtlı ve otomatik |
| İşin Olsun (Kariyer.net) | Konum bazlı, geniş ilan havuzu | İlan sonrası operasyon: giriş–çıkış, saat onayı, ödeme kaydı |
| 24 Saatte İş | Büyük aday ve şirket tabanı | Vardiya bazlı uygunluk kontrolü ve otomatik yedek |
| Günlükbiriş | Günlük iş odağı | Onaya dayalı kalem bazlı ücret, itiraz ve denetim kaydı |
| Shiftbox | QR ile giriş–çıkış, puantaj | Personel bulma + yoklama + ödeme kaydı aynı akışta |

> Rakip bilgileri kamuya açık tanıtım sayfalarından derlenmiştir; özellik karşılaştırması genel düzeydedir ve rakiplerin tüm özellikleri doğrulanmamıştır.

## 5. Gelir modeli

- **İşletme tarafı – kullanım bazlı hizmet bedeli:** Onaylanan her çalışma saati için sabit bedel (varsayılan **20 TL/saat**; platform yöneticisi tarafından sürümlü kural olarak değiştirilebilir).
- **Çalışan tarafı:** Ücretsiz (ağ etkisini büyütmek için).
- **İleride (yol haritası):** Kurumsal paket (çoklu lokasyon, API/puantaj entegrasyonu), acil/aynı gün ilan için öncelik ücreti.

### Birim ekonomi – örnek senaryo (VARSAYIM)

| Kalem | Değer |
|---|---|
| Bir etkinlik vardiyası | 5 çalışan × 6 saat = 30 onaylı saat |
| Platform geliri (20 TL/saat) | 600 TL / vardiya |
| Ayda 20 vardiya açan bir işletme | 12.000 TL / ay |

Bu tablo yalnızca modelin nasıl ölçeklendiğini göstermek içindir; gerçek talep, fiyat duyarlılığı ve maliyetler pilot ile doğrulanmalıdır.

## 6. Pazara giriş (go-to-market)

1. **Pilot (0–3 ay):** İstanbul'da 3–5 etkinlik/depo işletmesi ile ücretsiz pilot; üniversite kariyer merkezleri üzerinden öğrenci çalışan havuzu.
2. **Doğrulama:** Pilotta ölçülecek KPI'lar (aşağıda) ile fiyat ve ürün-pazar uyumunun test edilmesi.
3. **Büyüme:** Sektör derneği/etkinlik ajansları ile ortaklık, referans tabanlı satış.
4. **Destek programları:** Üniversite teknoparkı / kuluçka programlarına başvuru (pilot sonuçlarıyla).

## 7. Ölçülecek temel göstergeler (KPI)

Sistem bu göstergelerin çoğunu zaten raporlamaktadır (İşletme → Raporlar, Platform Özeti):

- Doluluk oranı (dolan kontenjan / toplam kontenjan)
- Gelmeme (no-show) oranı ve yedekle kurtarılan vardiya oranı
- İlan açılışından ilk kabule kadar geçen süre
- Onay süresi ve itiraz oranı
- Tekrar ilan açan işletme oranı (elde tutma)

## 8. Yol haritası

| Faz | İçerik |
|---|---|
| Faz 1–3 (tamamlandı) | Alan modeli, 4 tasarım deseni, olay zinciri, REST API (63 uç nokta), web arayüzü, 102 otomatik test, CI |
| Faz 4 | PostgreSQL depo adaptörü (şema hazır: `db/schema.sql`), kalıcı olay kaydı (outbox), yük testi |
| Faz 5 | Ödeme kuruluşu entegrasyonu (gerçek para transferi), e-imza/KVKK süreçleri |
| Faz 6 | Yerel mobil uygulama (push bildirim, arka planda konum yok – yalnızca giriş–çıkış anında) |

## 9. Riskler ve önlemler

| Risk | Önlem |
|---|---|
| İki taraflı pazar "tavuk-yumurta" sorunu | Tek şehir, tek segment ile başlamak; çalışan tarafını ücretsiz tutmak |
| Mevzuat (iş hukuku, SGK bildirimi, KVKK) | Hukuki danışmanlık; konum verisinin yalnızca giriş–çıkış anında işlenmesi (tasarımda mevcut) |
| GPS sahteciliği | Doğruluk eşiği, alan dışı işaretleme, işletme onayı zorunluluğu; ileride cihaz doğrulama |
| Ödeme sorumluluğu | Gerçek transfer lisanslı ödeme kuruluşu üzerinden (Faz 5) |

## 10. Mevcut durum (dürüst özet)

- ✅ Çalışan uçtan uca prototip: web arayüzü, REST API, iş kuralları, otomatik testler, CI.
- ⚠️ Veriler bellekte tutulur (kalıcı veritabanı adaptörü Faz 4).
- ⚠️ Gerçek para transferi, yerel mobil uygulama ve yük testi yoktur.
- ⚠️ Gerçek kullanıcı/müşteri verisi yoktur; tüm demo verileri örnektir.

## Kaynaklar

- İŞKUR, *2025 Türkiye İşgücü Piyasası Araştırması*: https://iskur.gov.tr/medya/wxidr505/2025.pdf
- ÇSGB, Ağustos 2025 e-bülten (işyeri ve sigortalı sayıları)
- Milliyet Uzmanpara, yarı zamanlı çalışma haberi (27.03.2026)
- Ekonomist, esnek çalışma ve gig ekonomisi haberi
- Rakiplerin kamuya açık tanıtım sayfaları (İşin Olsun, 24 Saatte İş, Günlükbiriş, Shiftbox)
