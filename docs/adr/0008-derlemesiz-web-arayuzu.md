# ADR-0008: Derleme adımı olmayan web arayüzü

**Durum:** Kabul edildi · **Kayıt tarihi:** 2026-12-01

## Bağlam
Ürün hocanın ve kullanıcıların bilgisayarında tek komutla çalışmalı. Node.js/npm kurulumu ve derleme adımı Windows'ta ek hata kaynağıdır. Arayüz üç rol için 25'ten fazla ekran içerir ve mobil tarayıcıda da kullanılmalıdır.

## Değerlendirilen seçenekler
1. **React/Vue + Vite (ayrı geliştirme sunucusu)** – zengin ekosistem; ancak npm bağımlılıkları, derleme ve CORS ayarı gerekir.
2. **Sunucu taraflı şablonlar (Jinja2)** – basit; ancak konum (Geolocation) ve canlı sayaçlar için yine JavaScript gerekir, API ile iki ayrı sunum katmanı oluşur.
3. **Saf HTML + CSS + ES modülleri ile tek sayfa uygulama, FastAPI'nin aynı sunucudan servis etmesi (seçilen)**.

## Karar
`frontend/web/` klasörü FastAPI tarafından `/` adresinde statik olarak sunulur; arayüz yalnızca `/api/v1` REST API'sini kullanır. İş kuralları istemcide tekrarlanmaz (uygunluk, önerilen süre, ücret kalemleri sunucudan gelir). Tüm dinamik metinler `esc()` ile kaçışlanır.

## Sonuçlar
(+) `START_GIGWORK_WINDOWS.bat` ile tek adımda çalışır; aynı köken olduğu için CORS gerekmez; mobil uyumlu.
(−) Bileşen kütüphanesi yok; büyük ölçekte React Native/SPA çerçevesine geçiş gerekebilir (yol haritası).

## Kodda karşılığı
`frontend/web/js/app.js` (rol bazlı yönlendirme), `frontend/web/js/api.js`, `backend/app/main.py` (`StaticFiles`).

## Doğrulama
Playwright ile tarayıcıda uçtan uca sunum akışı (giriş → başvuru → konumla giriş → gelmeme → yedek → onay → ücret), masaüstü ve mobil görünüm.


## v1.2.0 doğrulama notu
Yeni sürümde Chromium erişim politikası tarayıcı doğrulamasını engelledi; ekran görüntüleri önceki sürümdendir. Uvicorn sağlık kontrolü ve HTTP testleri geçti.
