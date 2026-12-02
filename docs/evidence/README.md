# Yerel doğrulama kanıtları

`pytest-junit.xml`: 102 testin ham sonucu. `pytest-coverage.txt`: satır kapsamı. `uml-check.txt`: sınıf/metot/durum/ER isim kontrolü. `openapi.json`: gerçek API sözleşmesi. `api-inventory.md`: 63 işlem. `environment.txt`: başarılı ve engellenen kontroller. `test-cases.csv`: test envanteri. Bunlar GitHub Actions sonucu değildir.

`live-http-smoke.json`: gerçek Uvicorn üzerinden 27 HTTP isteği ve 1.305 TL işletme toplamı doğrulaması. Tarayıcı testi değildir.

**v1.3:** `postgres-api-tests.txt` ve `postgres-domain-tests.txt` güncel yerel test çıktılarıdır. Toplam 111 başarılı, 3 koşullu gerçek DB testi atlandı. Diğer kanıtlar v1.2 sürümüne aittir.
