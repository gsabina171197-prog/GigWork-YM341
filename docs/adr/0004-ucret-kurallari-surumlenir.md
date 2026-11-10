# ADR-0004: Ücret kuralları Strategy ile ve sürümlü tutulur

**Durum:** Kabul edildi · **Tarih:** 2026-10-28

## Karar
Her ücret bileşeni (temel, gece farkı, hafta sonu farkı, platform hizmet bedeli) ayrı `PayRuleStrategy` sınıfıdır ve ayrı `LineItem` üretir. Oranlar `PayRuleConfig` içindedir; platform yöneticisi değiştirdiğinde **yeni sürüm** oluşur, eski kazanç kayıtları hesaplandıkları sürümü (`rule_version`) saklar.
Gece + hafta sonu çakışmasında varsayılan: primler birikmez, yüksek olan uygulanır (`stack_premiums=False`, yapılandırılabilir). Dakika bazlı sınıflandırma, gece yarısını geçen vardiyaları (Cuma 22:00 → Cumartesi) doğru böler.

## Gerekçe
Yeni bir kural (ör. resmi tatil) eklemek hesaplayıcıyı değiştirmez (OCP) – `test_new_rule_can_be_added_without_changing_calculator`.
