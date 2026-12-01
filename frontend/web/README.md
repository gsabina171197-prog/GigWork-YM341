# GigWork Web Arayüzü

Çalışan, işletme yöneticisi ve platform yöneticisi için tek sayfalık (SPA) web uygulaması. **Derleme adımı ve npm bağımlılığı yoktur**: saf HTML + CSS + ES modülleri. FastAPI sunucusu bu klasörü kökten (`/`) servis eder; API ile aynı adreste çalıştığı için CORS gerekmez.

```bash
cd backend && uvicorn app.main:app --reload
# → http://localhost:8000
```

## Yapı

```
frontend/web/
  index.html          # kabuk: #app, toast ve modal kökleri
  styles.css          # tasarım sistemi (renk değişkenleri, bileşenler, duyarlı düzen)
  assets/logo.svg
  js/
    api.js            # fetch sarmalayıcısı, Bearer token, ApiError (code + details)
    ui.js             # kaçışlama (XSS), tr-TR biçimlendirme, ikonlar, rozetler, toast, modal, harita, grafik
    app.js            # oturum, rol bazlı menü, hash yönlendirme, demo saati şeridi
    pages/
      landing.js      # herkese açık tanıtım sayfası (#/ ve #/tanitim): değer önerisi, nasıl çalışır, ücretlendirme, kaynaklı pazar verisi
      auth.js         # giriş (demo hesapları) ve kayıt
      worker.js       # iş arama, ilan detayı, vardiyalarım + konumla giriş–çıkış, kazanç, yedek teklif, bildirim, belge, profil
      business.js     # genel bakış, ilanlar + yeni ilan formu, aday yönetimi, saat onayı, raporlar (CSV), konumlar
      admin.js        # platform özeti, belge/işletme denetimi, uyuşmazlık, ödemeler, ücret kuralları, kullanıcılar, şikâyetler, işlem kayıtları
```

## Tasarım kararları

- **Tanıtım sayfası:** giriş yapmamış ziyaretçi `#/` adresinde tanıtım sayfasını görür; “Demoyu dene” girişe götürür, çıkışta tanıtım sayfasına dönülür. Sayfada uydurma kullanıcı sayısı, yorum veya gelir yoktur; pazar verileri kaynaklıdır.
- **Rol bazlı yönlendirme:** `app.js` içindeki `ROUTES` tablosu rolü (WORKER / BUSINESS_ADMIN / PLATFORM_ADMIN) sayfa ve menüye eşler. Yetki kontrolü yine de **sunucuda** yapılır; arayüz yalnızca uygun ekranları gösterir.
- **İş kuralı istemcide tekrarlanmaz:** uygunluk (`/shifts/{id}/eligibility`), önerilen onay süresi, ücret kalemleri sunucudan gelir. İstemcideki Haversine hesabı yalnızca harita üzerinde anlık mesafe göstermek içindir.
- **Durum değişiklikleri eylem uç noktalarıyla:** “Kabul et”, “Giriş yap”, “Onayla” gibi düğmeler `POST /…/accept`, `/check-in`, `/approve-hours` çağırır; geçersiz geçişte sunucunun 409 mesajı toast olarak gösterilir (State deseni).
- **Hata gösterimi:** `ApiError.details` – örneğin Specification ret nedenleri – listelenerek gösterilir.
- **Güvenlik:** tüm dinamik metinler `esc()` ile kaçışlanır; token yalnızca `localStorage`’da tutulur, 401 alındığında oturum kapatılır.
- **Erişilebilirlik:** klavye odak göstergesi, `aria-label`’lar, durumlar renk + metinle, `prefers-reduced-motion` desteği.
- **Duyarlı:** 860 px altında kenar menü alt sekme çubuğuna dönüşür (çalışan için mobil deneyim).

## Demo saati

`GIGWORK_DEMO=1` (varsayılan) iken üstte sarı şerit görünür: saati ileri al, belirli bir zamana ayarla, gerçek zamana dön, veriyi sıfırla. Vardiya kartlarında “Demo: başlangıca git / bitişe git” kısayolları vardır. Üretimde `GIGWORK_DEMO=0` ile kapatılır.
