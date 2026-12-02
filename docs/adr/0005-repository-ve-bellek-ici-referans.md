# ADR-0005: Repository deseni; bellek içi referans gerçekleştirim

**Durum:** Kabul edildi · **Kayıt tarihi:** 2026-12-01

## Bağlam
İş kuralları veritabanından bağımsız test edilmeli. PostgreSQL şeması tasarlandı (`db/schema.sql`), ancak dönem süresi içinde öncelik iş kuralları, desenler ve testlerdir.

## Değerlendirilen seçenekler
1. **Servislerde doğrudan SQL/ORM** – hızlı başlangıç; ancak servisler veritabanına bağımlı, testler yavaş ve kırılgan.
2. **ORM'i baştan kurmak** – üretime yakın; ancak dönem içinde test ve tasarım kalitesinden zaman çalar.
3. **Repository arayüzü + bellek içi referans gerçekleştirim, PostgreSQL adaptörü sonraki fazda (seçilen)**.

## Karar
Servisler yalnızca `Store` üzerindeki depolara (`InMemoryRepository`) erişir; somut depo `container.py` içinde enjekte edilir. Kalıcı PostgreSQL adaptörü aynı arayüzle Faz 4'te yazılacaktır; şema ve kısıtlar CI'da gerçek PostgreSQL 16 üzerinde doğrulanır.

## Sonuçlar
(+) 65 domain/senaryo testi saniyeler içinde, veritabanı olmadan koşar (Bağımlılığın Tersine Çevrilmesi).
(−) **Sınırlılık:** Demo verisi sunucu yeniden başlayınca sıfırlanır; kalıcı saklama henüz yoktur. Bu durum raporda ve README'de açıkça belirtilmiştir.

## Kodda karşılığı
`backend/app/infrastructure/repositories.py`, `backend/app/container.py`, `db/schema.sql`, `.github/workflows/ci.yml` (`schema` işi).

## Doğrulama
Tüm testler bellek içi depo ile; şema CI'da `psql -v ON_ERROR_STOP=1` ile yüklenir.

> v1.3 eki: [ADR-0009](0009-postgresql-jsonb-transaction.md) isteğe bağlı JSONB kalıcılığını ekler. Normalize SQL eşlemesi henüz hedef tasarımdır.
