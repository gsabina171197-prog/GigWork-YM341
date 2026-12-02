# ADR-0006: Kimlik doğrulama ve yetkilendirme

**Durum:** Kabul edildi · **Kayıt tarihi:** 2026-12-01

## Bağlam
Üç rol var (çalışan, işletme yöneticisi, platform yöneticisi). Bir işletme başka işletmenin aday, ücret veya rapor verisini görmemeli; çalışan yalnızca kendi kayıtlarına erişmeli.

## Değerlendirilen seçenekler
1. **Sunucu oturumu (cookie + session store)** – klasik; ek durum deposu ve CSRF önlemi gerekir.
2. **Harici kimlik sağlayıcı (OAuth/OIDC)** – güçlü; demo ve dönem projesi için fazla bağımlılık.
3. **Parola özeti + imzalı, süreli token; yetki kontrolü servis katmanında (seçilen)**.

## Karar
- Parolalar PBKDF2-HMAC-SHA256 (200.000 tekrar, kullanıcıya özel tuz) ile saklanır; karşılaştırma sabit zamanlıdır (`hmac.compare_digest`).
- Giriş sonrası HMAC-SHA256 ile imzalı, 8 saat geçerli Bearer token verilir; gizli anahtar `GIGWORK_SECRET` ortam değişkeninden okunur.
- Rol (`require_role`), işletme yalıtımı (`require_business`) ve kendi kaydı (`require_self`) kontrolleri **servis katmanında** yapılır; böylece API dışındaki çağrılar (zamanlanmış işler, testler) da aynı kurallara tabidir.

## Sonuçlar
(+) Durumsuz API; yetki kuralları tek yerde ve birim testle doğrulanır.
(−) Token iptali (logout her cihazda) için kara liste yoktur; kısa ömür (8 saat) ile sınırlandırılmıştır. Üretimde HTTPS zorunludur.

## Kodda karşılığı
`backend/app/security.py`, `backend/app/application/base.py`, `backend/app/api/deps.py` (`current_user`).

## Doğrulama
`test_security.py` (5 test), `test_business_data_is_isolated`, `test_worker_cannot_approve_hours_or_create_shifts`, `test_worker_cannot_use_business_or_admin_endpoints` ve `test_invalid_token_is_rejected` (HTTP).


## v1.2.0 doğrulama notu
İşletme geçmişi kendi vardiyalarıyla sınırlandı. GIGWORK_SECRET tanımlanmazsa rastgele süreç anahtarı kullanılır; üretim için yönetilen sabit sır gerekir. Token exp sınırında geçersizdir. Demo ve seed varsayılan kapalıdır. `test_release_hardening.py`.
