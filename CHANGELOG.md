# Değişiklik Günlüğü

Biçim: [Keep a Changelog](https://keepachangelog.com/tr/1.1.0/). Tarihler depoya gönderim tarihleridir.

## [1.3.0] – PostgreSQL kalıcılık geliştirmesi
- JSONB transaction adaptörü, tipli state codec, rollback/503, DB satır kilidi, Docker Compose ve Windows başlatıcısı eklendi.
- 111 yerel test başarılı; 3 gerçek PostgreSQL testi bağlantı olmadığı için atlandı. Uzak CI sonucu bekleniyor.
- ADR-0009 ve güncel mimari/dağıtım çizimleri eklendi; normalleştirilmiş hedef şema ayrı tutuldu.

## [1.2.0] – Birleştirilmiş teslim
- v1.1.0 profil, hatırlatma, kilit dışında olay yayını, kontenjan ve mola düzeltmeleri korundu.
- İşletmeler arası çalışma geçmişi izolasyonu, enum ve konum doğrulaması, İstanbul saat dilimi ve güvenli demo varsayılanları birleştirildi.
- 11 ek regresyon testi; toplam 102/102 yerel test, %88 satır kapsamı. 11 UML kaynak dosyası isim/varlık kontrolünden geçti.
- Gerçek dağıtım ve hedef PostgreSQL şeması ayrı gösterildi; rapor ve sunum güncellendi.
- Tarayıcı, Ruff, PostgreSQL şema çalıştırması ve GitHub Actions bu ortamda doğrulanmadı.

## [1.1.0] – 2026-12-01 · Teslim öncesi kod incelemesi

Uçtan uca kod incelemesinde bulunan hatalar düzeltildi; her düzeltme `backend/tests/test_robustness.py` içinde bir regresyon testiyle korunuyor.

### Düzeltilen hatalar
- **Olası kilitlenme (deadlock):** `ApplicationService.accept` ve `ShiftService.cancel` olayları `Store.lock` içindeyken yayımlıyordu. Olay işleyicileri de aynı kilidi aldığı için, çok iş parçacıklı sunucuda iki istek birbirini bekleyebilirdi. Olaylar artık kilit bırakıldıktan sonra yayımlanıyor.
- **Mola düşümü:** Önerilen onay süresinde, vardiyanın bir kısmını çalışan kişiden molanın tamamı düşülüyordu. Mola artık çalışılan süreyle orantılı düşülüyor; tam vardiyada sonuç değişmiyor.
- **Yedek çalışan için gelmeme kaydı:** İşletme, vardiya başladıktan sonra atanan yedek çalışanı kabulünden birkaç dakika sonra "gelmedi" olarak işaretleyebiliyordu. Beklenen başlangıç artık kabul anı.
- **Süresi geçen teklifler:** Zamanlanmış iş henüz çalışmamışsa süresi dolmuş teklifler çalışana gösteriliyordu.
- **İlan düzenleme:** Kontenjan onaylı kişi sayısına düşürüldüğünde ilan FULL olmuyordu. Beceri ve belge kodları normalize edilmiyordu. Başlangıç geçmişe alınabiliyordu. Başlangıç öne çekildiğinde son başvuru tarihi eski hâlinde kalıyordu.
- **Taslak ilan gizliliği:** Yayımlanmamış (DRAFT) ilanlar herkes tarafından görüntülenebiliyordu; artık yalnızca sahibi işletme ve platform yöneticisi görebiliyor.
- **Tekrarlayan bildirimler:** Belge süresi uyarısı, zamanlanmış iş her çalıştığında yeniden gönderiliyordu; artık tek sefer gönderiliyor.
- **Eksik özellik (FR-02):** Çalışan profilini güncelleyen API ve ekran yoktu. `PATCH /api/v1/workers/{id}/profile` uç noktası ve "Profili düzenle" penceresi eklendi (beceri, müsaitlik, mesafe, deneyim).
- **Eksik özellik:** `ShiftReminderDue` olayı tanımlıydı ama hiç yayımlanmıyordu. Vardiyadan 2 saat önce tek seferlik hatırlatma eklendi (`ShiftService.send_shift_reminders`).
- **Profil doğrulama:** Deneyim ve azami mesafe değerleri doğrulanmıyordu, beceriler normalize edilmiyordu.
- **Üretim güvenliği:** Üretim modunda (`GIGWORK_DEMO=0`) varsayılan imza anahtarıyla başlatma engellendi. Uygulama kapsayıcısının ilk oluşturulması iş parçacığı güvenli hâle getirildi.
- **Bağımlılıklar:** Kullanılmayan `sqlalchemy` ve `psycopg` paketleri kurulum listesinden çıkarıldı.

### Eklenenler
- 4 yeni ADR (0005–0008) ve ADR dizini; mevcut ADR'ler seçenekler, sonuçlar, kodda karşılığı ve doğrulama bölümleriyle genişletildi.
- `scripts/check_uml_consistency.py` ve CI'da `UML–kod tutarlılığı` işi.
- Mimari, bileşen ve dağıtım diyagramları gerçek yapıya göre düzeltildi: web arayüzü derlemesiz SPA olarak gösterildi, yerel mobil uygulama ve PostgreSQL adaptörü "planlanan" olarak işaretlendi.
- 9 HTTP entegrasyon testi (`test_api_integration.py`) ve 13 sağlamlık testi (`test_robustness.py`). Toplam 91 test.
- Gereksinim → test izlenebilirlik tablosu (`docs/test-report.md`, rapor Tablo 3.3).
- Herkese açık tanıtım sayfası ve iş modeli belgesi (`docs/IS_MODELI.md`).

### Değişenler
- Specification sınıf diyagramı koddaki `__and__`/`__or__`/`__invert__` işleçleriyle eşleşecek şekilde düzeltildi.
- Şema: `assignment.reminder_sent_at` ve `worker_document.expiry_notice_sent` sütunları eklendi.

## [1.0.0] – 2026-11 · İlk sürüm
- Katmanlı modüler monolit, olay zinciri, State/Specification/Strategy/Observer desenleri, 62 uç noktalı REST API, web arayüzü, CI.
