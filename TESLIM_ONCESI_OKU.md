# GigWork v1.3.0 – PostgreSQL geliştirmesi

1. Önce eski sürümü yedekle. PostgreSQL için Docker Desktop + `START_POSTGRES_WINDOWS.bat`; RAM yedek demo için `START_GIGWORK_WINDOWS.bat` (DSN ayarlanmamalı).
2. `/api/health` storage alanı postgresql olmalı. Bir profil/ilan değiştir, sunucuyu yeniden başlat, verinin durduğunu kontrol et.
3. `docs/POSTGRESQL_v1_3.md` güncel teknik ek. Eski rapor ve slaytlar v1.2 tarihsel belgeleridir; yeni DB durumu için bu ek esas alınır.
4. 111 yerel test geçti, 3 gerçek DB testi atlandı. GitHub Actions ve canlı PostgreSQL henüz doğrulanmadı.
5. GitHub Desktop ile dosyaları güncelle, `.git` ve yerel `.env` dosyasını koru. Değişiklikleri gerçek tarihle commit et.
