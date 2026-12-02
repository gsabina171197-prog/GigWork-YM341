# ADR-0009 — PostgreSQL JSONB transaction adaptörü

**Durum:** Kodda uygulandı; gerçek PostgreSQL doğrulaması bekliyor. ADR-0005'in bellek içi moduna ek seçenek; normalleştirilmiş modelin yerini kalıcı olarak almaz.

**Bağlam:** Servisler depo nesnelerini doğrudan mutasyona uğratır; 12 karakterli kimlikler hedef UUID şemasına doğrudan uymuyor. Yalnızca `add()` metodunu SQL'e bağlamak güncellemeleri kaybeder.

**Seçenekler:** RAM-only (veri kaybı), tam ilişkisel mapper (daha iyi ölçeklenebilirlik; kapsamlı mapping ve migration gerekir), PostgreSQL JSONB aggregate transaction (seçilen, akademik prototip).

**Karar:** HTTP transaction başına container yeniden oluşturulur; `SELECT FOR UPDATE` ile tek runtime satırı kilitlenir. Başarı durumunda sürümlü JSONB, olay geçmişi ve ücret ayarı atomik saklanır. Hata/observer başarısızlığında rollback. DB seçimi ortam değişkeniyle yapılır. DB yoksa 503; sadece açıkça DSN verilmediğinde RAM modu.

**Bedel:** Tek kilit, tüm state'in yüklenmesi, sınırlı SQL sorgulama, mevcut normalized FK/exclusion kısıtlarının runtime üzerinde uygulanmaması. Outbox/relational mapper ve migration gelecekte.

**Kod:** `app/api/persistence.py`, `app/infrastructure/postgres_state.py`, `state_codec.py`, `db/runtime_schema.sql`, `compose.yaml`.

**Doğrulama:** `test_postgres_state.py`: 9 yerel test geçti; 3 PostgreSQL testi atlandı (DSN yok). CI schema işi PostgreSQL 16 için yapılandırıldı, sonuç henüz görülmedi.
