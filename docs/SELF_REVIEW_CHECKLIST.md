# Öz-inceleme kontrol listesi (PR incelemesinin yerine geçmez)

- [x] `domain/` katmanı FastAPI/SQLAlchemy'den bağımsız
- [x] `ruff check app tests --select E,F` temiz (CI ile aynı komut)
- [x] Otomatik testler yerelde geçti: 65 (+4 HTTP testi FastAPI kurulu ortamda)
- [x] PDF'teki beş senaryo, eşzamanlılık ve idempotentlik testleri var
- [x] Web arayüzünde tam sunum akışı tarayıcıda denendi (konsol hatası yok)
- [x] 63 `/api/v1` işlemi `docs/api.md` ve `/docs` (OpenAPI) ile belgelendi
- [ ] GitHub Actions'ta bu sürümün yeşil CI bağlantısı (push sonrası eklenecek)
- [ ] PostgreSQL adaptörü ve veritabanıyla uçtan uca test
- [ ] Üretim güvenlik yapılandırması (secret, HTTPS, hız sınırı)
- [ ] API eşzamanlı yük testi

Bu dosya tek geliştiricinin kendi değerlendirmesidir; gerçekleşmemiş bir PR/code review süreci varmış gibi sunulmaz.
