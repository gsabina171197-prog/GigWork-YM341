# Sunum konuşması ve teknik savunma · 7–8 dakika

**Açılış (35 sn):** Hocam, GigWork günlük ve vardiyalık personel ihtiyacını uçtan uca yöneten web tabanlı bir yazılım projesidir. Temel problem, ilan ve personel seçimi ile çalışma doğrulaması ve ücret hesabının farklı süreçlerde yürütülmesidir. Bu projede bunları test edilebilir iş kuralları ve modüler bir mimariyle birleştirdim.

**Gereksinim (40 sn):** Üç aktör var: çalışan, işletme ve platform yöneticisi. Çalışan uygun vardiyayı arar; işletme başvuruları değerlendirir; yönetici belgeleri, ücret kurallarını ve uyuşmazlıkları yönetir. Gereksinimler FR kimlikleri ve kabul koşulları ile testlere bağlanmıştır. Kritik kurallar kontenjanın aşılmaması, çıkışın tek başına ücret oluşturmaması ve yalnız tek yedek adayın kabul edilmesidir.

**Mimari (55 sn):** Katmanlı modüler monolit seçildi. JavaScript arayüzü FastAPI REST uçlarına istek gönderir; servisler domain kurallarını ve depo erişimini yönetir. Composition root servisleri birbirine bağlar. EventBus süreç içinde olayları abonelere iletir. Mikroservis seçilmedi çünkü küçük akademik kapsamda operasyonel karmaşıklığı artırırdı. PostgreSQL şeması hedef tasarımdır; çalışan sürümün deposu RAM'dir.

**Desenler (55 sn):** State vardiya ve atama yaşam döngüsünü korur. Specification uygunluk koşullarını birleştirir ve eksiklerin nedenini kullanıcıya döndürür. Observer olayları ücret, bildirim ve yedek süreçlerinden ayrıştırır. Strategy ücretin farklı kalemlerini kapsüller. SRP ile servis sorumlulukları ayrılmış; OCP ile yeni stratejiler eklenebilir. DIP composition root ile kısmen uygulanmıştır; Store somut bağımlılığı ileride portlara ayrılabilir.

**Demo (2 dk 45 sn):** Ali ile giriş yap, uygun olmayan ilanı ve nedenini göster. Vardiyalarım'dan Kongre karşılama vardiyasına git; demo saatiyle başlangıca ve iş yerindeki konuma geç, giriş yap. Bitişe geç ve çıkış yap. Bu aşamada kazanç henüz oluşmadığını söyle. Ayşe ile giriş yapıp Saat Onayı ekranında onay ver. Açıklama isteniyorsa gir. Ücret kaydını göster. Bu akışın ekranları eski ekran görüntülerinde de mevcut; canlı prova şart.

**Olay ve ADR (35 sn):** Yönetici İşlem Kayıtları ekranında ShiftCompleted, HoursApproved, EarningsCalculated, PaymentRecordCreated zincirini göster. Birinci olay işin bittiğini, ikincisi ücret için geçerli girdiyi temsil eder. Yedek çalışanın tek kontenjanı için Store.lock kullanılır; üç eşzamanlı kabul testi vardır.

**Testler (40 sn):** 1 Aralık güncellemesinde 102 otomatik testin tamamı geçti, satır kapsamı yüzde 88. 79 birim/senaryo ve 23 HTTP testi; 11 UML kaynak dosyasının sınırlı isim/varlık kontrolü geçti. Ham raporlar depodadır. Tarayıcı ve PostgreSQL testleri bu ortamda doğrulanamadı.

**Kapanış (25 sn):** Tasarım, iş kuralları ve testler uyumludur. Üretim için PostgreSQL adaptörü, kalıcı olay altyapısı, otomatik zamanlayıcı, yük ve güvenlik testleri gerekir. Gerçek ödeme yapılmaz; yalnızca kayıt simülasyonu. GitHub üzerinden kendi gerçek katkımı ve değişiklik geçmişimi gösterebilirim (yalnız gerçekten doğrulanmış commitler).

## Teknik sorular ve kısa cevaplar

| Soru | Cevap ve kod kanıtı |
|---|---|
| State neden kullanıldı? | Durum geçişleri nesnenin kendi durum sınıfına devredilir; `domain/states.py` ve `entities.py`. Hatalı geçiş 409. |
| Strategy ile State arasındaki fark? | Strategy hesaplama davranışını değiştirir; State yaşam döngüsüne göre izin verilen işlemleri değiştirir. |
| Specification ne sağlar? | Birleşen uygunluk kuralları ve ret gerekçeleri. `domain/specifications.py`; `ApplicationService.build_context`. |
| Observer asenkron mu? | Hayır, süreç içi senkron kuyruk ve aboneler. Dağıtık broker veya kalıcı teslim garantisi yok. |
| Neden PostgreSQL kullanmıyorsun? | Hedef şema tasarlandı, aktif depo RAM. Adaptör ve veri tabanı entegrasyon testleri sonraki faz. |
| Çıkışta neden ücret yok? | GPS tek başına onay değildir; işletmenin onayladığı dakika ücretin girdisidir. ADR-0002. |
| Idempotency nedir? | Tekrarlanan olay işleyici tarafından mevcut kayıt kontrolüyle ikinci ödeme/kazanç yaratmaz. |
| Aynı anda yedek kabul edilirse? | Store.lock ile tek süreçte kontenjan yeniden kontrol edilir. Diğerleri reddedilir. DB ölçeğinde doğrulanmadı. |
| SOLID tamamen uygulandı mı? | SRP/OCP örnekleri güçlü; DIP kısmi, servisler somut Store ve EventBus'a bağımlı. |
| Saat dilimi nasıl yönetiliyor? | Clock Europe/Istanbul; offset-aware API girdileri yerel saate normalize edilir. |
| API hataları? | 401 kimlik, 403 yetki, 404 kayıt, 409 durum/çatışma, 422 doğrulama. |
| Veri güvenliği? | PBKDF2, HMAC token, RBAC, tenant filtresi. Demo yalnız yerel, üretim için TLS/secret/limit gerekli. |
| %88 kapsam ne demek? | Testlerde yürütülen satırların oranı; kusursuzluk veya 100 puan değildir. |
| Gerçek katkını nasıl göstereceksin? | Kendi commit ve PR geçmişin, yaptığın modüller ve teknik açıklaman; yapay zekâ desteğini şeffaf belirt. |
