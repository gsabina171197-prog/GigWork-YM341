# ADR-0003: Kontenjan ve yedek atamada tutarlılık

**Durum:** Kabul edildi · **Tarih:** 2026-10-28

## Bağlam
Aynı boş kontenjana birden çok yedek çalışan aynı anda "Kabul" diyebilir; işletme kontenjandan fazla kişiyi onaylayabilir; bir çalışan çakışan iki vardiyaya atanabilir.

## Karar
1. Uygulama katmanında kritik bölge (`Store.lock`; PostgreSQL'de `SELECT … FOR UPDATE` ile vardiya satırı kilidi) içinde "boş kontenjan var mı?" yeniden kontrol edilir.
2. Veritabanı son savunma hattıdır: `uq_offer_one_accepted` (kısmi unique index), `ex_worker_no_overlap` (btree_gist exclusion), `UNIQUE(assignment_id)` kazanç/ödeme tablolarında.
3. Olay işleyicileri idempotenttir; olay tekrar teslim edilse de ikinci kayıt oluşmaz.

## Doğrulama
`test_concurrent_backup_acceptance_assigns_exactly_one_worker` (thread'lerle eşzamanlı kabul), `test_capacity_never_exceeded`, `test_pay_chain_is_idempotent_on_redelivery`.
