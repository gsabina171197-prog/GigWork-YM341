# Sözlü sunum (≈ 8–10 dk)

Güncel, adım adım canlı demo akışı: **[demo-senaryosu.md](demo-senaryosu.md)**.

1. **Problem (45 sn):** Kısa süreli personel; ilan, uygunluk, mesai, ücret ve ödeme kayıtları dağınık.
2. **Mimari (1 dk):** Dört katman, `container.py`, bileşen diyagramı. Neden mikroservis değil? (ADR-0001)
3. **Dört desen (1,5 dk):** `states.py`, `specifications.py`, `pricing.py`, `event_bus.py` – her biri hangi iş problemini çözüyor.
4. **Canlı demo (4 dk):** Arayüzde Ali giriş yapar → saat ileri → Zeynep gelmez → Emre yedek teklifi kabul eder → çıkış → işletme onayı → ücret dökümü → yönetici olay kayıtları.
5. **Test (1 dk):** `cd backend && python -m pytest -q` ve `pytest -k scenario2 -v`.
6. **Sınırlılıklar (45 sn):** Bellek içi depo, PostgreSQL adaptörü, yerel mobil uygulama sonraki adımlar; yapay zekâ desteği rapor 7.7'de beyan edildi.

**Zor sorular:** Check-out neden ücret üretmez? · İki kişi aynı yedeği kabul ederse? · Demo saati üretimde var mı? (`GIGWORK_DEMO=0`) · Kodu yapay zekâ mı yazdı? (dürüst cevap + dosyayı açıp anlatmak)
