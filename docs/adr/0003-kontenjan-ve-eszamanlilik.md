# ADR-0003: Kontenjan ve yedek atamada tutarlılık

**Durum:** Kabul edildi · **Kayıt tarihi:** 2026-11-10

## Bağlam
Aynı boş kontenjana birden çok yedek çalışan aynı anda "Kabul" diyebilir; işletme kontenjandan fazla kişiyi onaylayabilir; bir çalışan çakışan iki vardiyaya atanabilir; olay aynı işleyiciye iki kez teslim edilebilir.

## Değerlendirilen seçenekler
1. **Yalnızca uygulama kontrolü** – yarış koşulunda iki kayıt oluşabilir.
2. **Yalnızca veritabanı kısıtı** – doğru ama hata mesajları kullanıcı dostu değil, bellek içi gerçekleştirimde yok.
3. **Katmanlı savunma: kritik bölge + DB kısıtı + idempotent işleyici (seçilen)**.

## Karar
1. Uygulama katmanında kritik bölge (`Store.lock`; PostgreSQL'de `SELECT … FOR UPDATE`) içinde "boş kontenjan var mı?" yeniden kontrol edilir.
2. Veritabanı son savunma hattıdır: `uq_offer_one_accepted` (kısmi unique index), `ex_worker_no_overlap` (btree_gist exclusion), kazanç/ödeme tablolarında `UNIQUE(assignment_id)`.
3. Olay işleyicileri idempotenttir; olay tekrar teslim edilse de ikinci kayıt oluşmaz.

## Sonuçlar
(+) Tek kontenjana tek çalışan kuralı eşzamanlı istekte de korunur; kaybeden istemci anlamlı `409 CONFLICT` alır.
(−) Kritik bölge tek süreçte geçerlidir; çok kopyalı dağıtımda satır kilidi (PostgreSQL) zorunludur.

## Kodda karşılığı
`infrastructure/repositories.py` (`Store.lock`), `BackupService.accept_offer`, `ApplicationService.accept`, `db/schema.sql`.

## Doğrulama
`test_concurrent_backup_acceptance_assigns_exactly_one_worker` (thread'lerle), `test_capacity_never_exceeded`, `test_pay_chain_is_idempotent_on_redelivery`, `test_no_show_triggers_backup_offer_and_only_one_backup_is_assigned` (HTTP).
