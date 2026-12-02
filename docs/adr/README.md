# Mimari Karar Kayıtları (ADR)

Biçim: M. Nygard, "Documenting Architecture Decisions" (2011). Her kayıt **Bağlam → Değerlendirilen seçenekler → Karar → Gerekçe → Sonuçlar → Kodda karşılığı → Doğrulama** başlıklarını içerir.
"Kayıt tarihi", kararın bu depoya yazıldığı tarihtir (depo geçmişiyle tutarlıdır).

| No | Karar | Durum | İlgili kalite niteliği |
|---|---|---|---|
| [0001](0001-katmanli-moduler-monolit.md) | Katmanlı modüler monolit + süreç içi olay yolu | Kabul | Sürdürülebilirlik, basitlik |
| [0002](0002-ucret-yalnizca-onayli-saatten.md) | Ücret yalnızca onaylanmış saatten hesaplanır (olay zinciri) | Kabul | Doğruluk, denetlenebilirlik |
| [0003](0003-kontenjan-ve-eszamanlilik.md) | Kontenjan ve yedek atamada kilit + DB kısıtı + idempotent işleyici | Kabul | Tutarlılık, eşzamanlılık |
| [0004](0004-ucret-kurallari-strategy-surumlu.md) | Ücret kuralları Strategy ile, sürümlü yapılandırma | Kabul | Genişletilebilirlik (OCP) |
| [0005](0005-repository-ve-bellek-ici-referans.md) | Repository/Unit of Work; bellek içi referans gerçekleştirim, PostgreSQL adaptörü sonra | Kabul | Test edilebilirlik, taşınabilirlik |
| [0006](0006-kimlik-dogrulama-ve-yetkilendirme.md) | PBKDF2 + HMAC imzalı token; RBAC ve kiracı yalıtımı servis katmanında | Kabul | Güvenlik |
| [0007](0007-enjekte-edilebilir-saat-ve-zamanlanmis-isler.md) | Enjekte edilebilir saat (Clock) ve tek noktadan zamanlanmış işler | Kabul | Test edilebilirlik, demo edilebilirlik |
| [0008](0008-derlemesiz-web-arayuzu.md) | Derleme adımı olmayan web arayüzü, API ile aynı sunucudan | Kabul | Kurulum kolaylığı, güvenlik (CORS yok) |
| [0009](0009-postgresql-jsonb-transaction.md) | JSONB PostgreSQL transaction adaptörü | Kodda uygulandı, DB testi bekliyor | Kalıcılık, atomiklik |
