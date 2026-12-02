# v1.2.0 sürüm denetimi

- 67 sayfalık kaynak rapor ve 14 slayt esas alındı; 72 sayfalık nihai rapor ve 9 slayt oluşturuldu.
- Önceki 88 testli sürüm ile 91 testli kaynak birleştirildi: 102/102 yerel, %88 satır kapsamı, 63 REST işlemi, 11 sınırlı UML kontrolü.
- Gerçek Uvicorn HTTP: 27 istek, çalışan 1215 TL + hizmet bedeli 90 TL = 1305 TL.
- Yeni profil/hatırlatma/kilit önlemleri korundu, tenant izolasyonu/API doğrulama/demo güvenliği/İstanbul saat dilimi birleştirildi.
- Açık: RAM kalıcılık yok, PostgreSQL adaptörü, canlı tarayıcı, Ruff, şema ve GitHub Actions doğrulanmadı; üretim dağıtımı ve gerçek ödeme kapsam dışı.
- Kaynak raporun pazar verileri yeniden dış kaynakla doğrulanmadı.
- Ham kanıtlar: docs/evidence/. Ayrıntılı rapor EK IV ve düzenlenebilir teknik denetim belgesi.
