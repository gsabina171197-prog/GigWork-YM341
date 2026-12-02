# YM341 – 7 dakika 40 saniyelik sunum akışı (v1.2.0)

| Süre | Slayt | Ana fikir |
|---|---|---|
| 00:00–00:20 | 1 | Projenin amacı ve problem |
| 00:20–01:00 | 2 | 18 FR, üç rol, dört adım |
| 01:00–01:50 | 3 | Modüler monolit, dört katman, gerçek RAM deposu |
| 01:50–02:40 | 4 | UML ve ödeme olay zinciri |
| 02:40–03:25 | 5 | State, Specification, Strategy, Observer |
| 03:25–04:15 | 6 | SOLID ve ADR, neden seçildi / sınırlar |
| 04:15–04:50 | 7 | 102/102, %88, 63 API işlemi, 11 sınırlı UML kontrolü |
| 04:50–07:15 | 8 | Canlı demo; giriş, gelmeme, yedek, onay ve ücret |
| 07:15–07:40 | 9 | Gerçek Git kanıtı, sınırlar, sonuç |

**Demo hazırlığı:** Uvicorn başlatıcıyla aç; tarayıcıda 127.0.0.1:8000 veya localhost:8000; üç rol sekmelerini hazırla. Oturumlar localStorage kullandığından farklı tarayıcı profilleri veya ayrı gizli pencere kullan. Demo verisi yalnız bir kez sıfırlanır, ardından hesaplara giriş yapılır (sıfırlama mevcut oturumları geçersiz kılar). Ali: calisan1@gigwork.local; işletme: ik@etkinlikpro.local; yönetici: admin@gigwork.local. Tüm örnek şifreler Demo12345!.

**Demo akışı:** Ali → Vardiyalarım → Kongre karşılama görevlisi → başlangıç saati → konumla giriş. Saati başlangıçtan 31 dk ileriye al → Zeynep gelmedi; uygun aday yedek teklifi alır. Emre/Selin veya ekranda teklif alan gerçek demo adayı ile kabul et. Ali vardiya bitişinde çıkış yapar. İşletme onay verir: 270 dk, 1.215 TL çalışan + 90 TL hizmet bedeli = 1.305 TL toplam. Yönetici olay kaydını gösterir. Yerel HTTP sunucusunda 27 istekle bu ana akış doğrulandı; canlı tarayıcı provası bekliyor. 2:25 dakikayı aşma riski varsa yedek ekranını eski görsel üzerinden kısa göster ve asıl onay/ücret akışını canlı tamamla.

**Yedek plan:** Canlı sunucu çalışmazsa önceki ekran görselleri ve `docs/evidence/live-http-smoke.json` ile doğrulanan akışı göster; canlı demo gerçekleşti demeyin.
