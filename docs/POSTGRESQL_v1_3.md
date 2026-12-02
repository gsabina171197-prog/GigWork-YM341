# GigWork v1.3.0 | PostgreSQL kalıcı veri adaptörü

## Durum ve kanıt

v1.2.0 bellek içi sürümüne isteğe bağlı PostgreSQL kalıcılığı eklendi. Gerçek SQL bağlantısı `psycopg` ile kurulur. Bu bir **JSONB tabanlı transaction adaptörüdür**; önceki normalleştirilmiş `db/schema.sql` tablolarına ORM/Repository eşlemesi değildir. Gerçek PostgreSQL çalıştırması bu geliştirme ortamında yapılamadı. 111 yerel test başarılı, 3 gerçek PostgreSQL testi bağlantı olmadığı için atlandı. CI yapılandırıldı fakat uzak CI sonucu yoktur. Yeni kapsam oranı ölçülmedi (tam kapsam koşusu zaman sınırına takıldı). v1.2 rapor/sunum ve eski kanıtlar tarihsel sürüme aittir; bu belge güncel ek olarak okunmalıdır.

## Mimari

`HTTP → PersistenceMiddleware → PostgreSQLStateTransaction.open → SELECT ... FOR UPDATE → Store/Container → servisler ve Observer olayları → JSONB UPDATE → COMMIT → HTTP cevap`.

Bir istek tüm depo nesnelerini, olay günlüğünü, ücret kurallarını ve demo saatini tek transaction'da yükler ve saklar. `state_codec.py` alan tiplerini (Decimal, tarih, enum, küme, State durumu) geri yükler; parola özetini saklar, açık parola saklamaz. Olaylar yeniden oynatılmaz; Observer aboneleri composition root'ta yeniden oluşturulur. Başarısız HTTP isteği veya Observer hatası rollback yapar. DB erişim hatasında 503 döner; sessizce RAM'e geçilmez. Aynı satıra alınan PostgreSQL kilidi istekleri farklı süreçlerde de sıraya alır. Değişmeyen payload tekrar yazılmaz. Şema ve kayıt SQL parametreleriyle yönetilir.

## Windows: Docker Desktop ile ilk kurulum

1. Docker Desktop çalışıyor olmalı; Python 3.11+ kurulu olmalı. Eski GigWork sunucusunu Ctrl+C ile durdurun.
2. ZIP'i çıkarın. `START_POSTGRES_WINDOWS.bat` dosyasını çalıştırın. Docker PostgreSQL 16'yı indirir/başlatır; çalışma şemasını oluşturur ve Python bağımlılıklarını kurar. İlk indirme için internet gerekir.
3. Tarayıcıda `http://localhost:8000/api/health` açın. Beklenen: `{"status":"ok","storage":"postgresql"}`. 503 gelirse uygulamaya veri girmeyin; terminali kontrol edin.
4. `http://localhost:8000` adresinde normal demo hesabıyla giriş yapın. Örnek kullanıcı `calisan1@gigwork.local`, şifre `Demo12345!`. Demo kayıtları sadece boş DB ilk açıldığında oluşturulur.
5. Profilden ilçeyi değiştirin veya işletme hesabıyla yeni bir vardiya kaydedin. API'yi Ctrl+C ile durdurup aynı BAT ile tekrar açın. Yeniden giriş yapın ve kaydın kaldığını kontrol edin. Bu test gerçek sunucuda yapılmadan başarı iddia etmeyin.
6. PostgreSQL'i durdurmak için proje klasöründe `docker compose stop`; `docker compose down` da varsayılan olarak named volume'u korur. **`docker compose down -v` kullanmayın**, tüm demo verisini silebilir.

Varsayılan parola ve bağlantı yalnızca loopback yerel DEMO içindir. Gerçek dağıtımda ayrı veritabanı ve kullanıcı, güçlü parola, TLS, yetki sınırlandırması, yedekleme, veri saklama politikası ve güçlü sabit `GIGWORK_SECRET` gerekir. Özel DB kullanıyorsanız `GIGWORK_DATABASE_URL` ortam değişkenini ayarlayın; `db/runtime_schema.sql` dosyasını o DB'ye kendiniz uygulayın. Başlatıcı yerel Docker örneği içindir. Oturum anahtarı belirtilmediyse yeniden başlatınca eski token geçersizleşir; veri kaybolmaz, tekrar giriş gerekir.

## Gerçek PostgreSQL testleri

Proje klasöründe PowerShell:

```powershell
docker compose up -d --wait
$env:GIGWORK_TEST_DATABASE_URL='postgresql://gigwork:gigwork_local_demo@127.0.0.1:5432/gigwork'
py -m pip install -r backend/requirements-dev.txt
py -m pytest backend/tests/test_postgres_state.py -v
```

Testler ayrı, rastgele isimli bir şema oluşturup sonunda yalnızca bu şemayı siler. Test kullanıcısı şema oluşturabilmelidir. Her zaman ayrı test DB tercih edilir. Beklenen test kapsamı: ayrı istemcilerde kayıt/profil kalıcılığı; eşzamanlı aynı e-posta kaydında 201/422; rollback sonrası kayıt yokluğu. 9 yerel ek test + 3 gerçek DB testi. GitHub Actions `schema` işi de gerçek PostgreSQL 16 üzerinde koşar. Önceden mevcut normalize şema doğrulaması başarısız olursa bu işin devamı da başarısız olabilir.

SQL kanıtı (kişisel veri veya parola özeti göstermeden):

```powershell
docker compose exec postgres psql -U gigwork -d gigwork -c "SELECT revision, updated_at, pg_column_size(payload) AS bytes FROM gigwork_runtime_state;"
```

## Sınırlar ve sonraki faz

- Bellek içi mod devam eder: `GIGWORK_DATABASE_URL` tanımlı değilse `START_GIGWORK_WINDOWS.bat`. Bu mod kalıcı değildir.
- JSONB yaklaşımı tüm durumu yükler/yazar ve bütün API isteklerini tek kilitle seri hale getirir. Küçük akademik demo için uygundur, yüksek trafik veya büyük veriye uygun değildir. DB erişimi yavaşlarsa 503 oluşabilir.
- `db/schema.sql` ve ER diyagramları normalleştirilmiş **hedef** veri modeli olarak kalır. O tablolardaki FK, exclusion ve unique kısıtları v1.3 runtime kayıtlarına uygulanmaz; mevcut domain kuralları ve transaction kilidi kullanılır. SQL tabanlı raporlama, indeksli repository sorguları, ayrı aggregate tabloları, migration ve transactional outbox sonraki fazdır.
- Olay günlüğü kalıcı payload içinde tutulur, ancak bağımsız değiştirilemez outbox değildir. Observer başarısız olursa tüm istek rollback edilir.
- JSONB payload kişisel veri ve parola özeti içerir; veritabanı kullanıcılarının yetkisi sınırlandırılmalı, yedekler korunmalıdır.
- Kalıcı modda HTTP demo reset kapalıdır (409). Demo saat değişimi yalnız yerel demo modunda mümkündür. Sunumdan önce gerçek DB ve tarayıcı provası yapılmalıdır.
- Önceden RAM'de bulunan kayıtlar kendiliğinden taşınmaz; yeni DB ilk açılışında yeni demo verisi oluşturulur. Mevcut PostgreSQL volume silinmez.

## Sunumda doğru ifade

“Mevcut domain servislerini değiştirmeden PostgreSQL üzerinde JSONB tabanlı bir Unit of Work adaptörü geliştirdim. Bir HTTP isteği boyunca tüm repository nesneleri aynı transaction içinde kalır; satır kilidi ile eşzamanlı işlemler sıralanır. Hata olursa rollback yapılır. Normalize edilmiş ilişkisel şema ayrı hedef tasarımdır. Yerel regresyonlar başarılı; gerçek DB testlerinin sonucu CI ve yerel PostgreSQL çalıştırmasıyla ayrıca gösterilecektir.”
