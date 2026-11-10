# Sözlü teslim akışı (13.00) — önerilen 8 dakika

**0:00–0:45 — Problem**: Kısa süreli işe alımda vardiya/uygunluk/mesai/ücret kayıtları parçalı. GigWork günlük vardiyayı ilan → başvuru → çalışma → onay → ödeme kaydı olarak modelliyor.

**0:45–2:00 — Mimari**: Modüler monolitin dört katmanını, `container.py` ve UML bileşen diyagramını göster. Mikroservis neden değil? Sınırlı kapsam/tek kişi/daha az operasyonel karmaşıklık.

**2:00–3:30 — Dört desen**: `states.py` State; `specifications.py` Specification; `pricing.py` Strategy; `event_bus.py` Observer. Her biri bir iş sorununu çözüyor.

**3:30–5:00 — Olay zinciri**: `attendance_service.py` içinde check-out → `ShiftCompleted`; işletme onayı → `HoursApproved`; `payroll_service.py` → `EarningsCalculated` ve `PaymentRecordCreated`; idempotentlik.

**5:00–6:00 — Canlı test**: terminalde `cd backend && python -m pytest -k scenario2 -v`; beklenen 68 testten seçilen senaryo testlerinin geçmesi. Tam suite için `python -m pytest -q`. Swagger `uvicorn app.main:app --reload`, `/docs`.

**6:00–7:00 — Kişisel katkı kanıtı**: İP-1…İP-5 dosya haritasını ve katkı tablosunu göster. Gerçek GitHub commit/PR URL'lerini ancak hesabından doğruladıysan sun.

**7:00–8:00 — Limitler ve yol haritası**: Şu an in-memory repository + tasarlanmış PostgreSQL şeması. Kalıcı DB, outbox, production secret ve mobil istemci entegrasyonu sonraki adımlar.

### Beklenen 3 zor soru

**Neden check-out ücret üretmez?** Çünkü konum/giriş verisi tek başına doğrulanmış çalışma saati değildir; insan onayı gerektiren bir iş kuralı.

**İki kişi aynı yedeği kabul ederse?** Uygulama `RLock` ile kritik bölgeye tek iş parçacığı alır, boş kontenjanı yeniden kontrol eder. SQL kısıtı şemada, çalışan adapter henüz yok.

**GitHub geçmişiniz nerede?** ZIP kaynağında `.git` yok; gerçek GitHub depomdaki mevcut commit/PR kayıtlarını gösterebilirim (sadece gerçek URL varsa). ZIP içindeki 32 issue görev taslağıdır, önceden açılmış gibi gösterilmez.
