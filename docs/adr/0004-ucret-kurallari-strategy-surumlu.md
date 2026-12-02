# ADR-0004: Ücret kuralları Strategy ile ve sürümlü tutulur

**Durum:** Kabul edildi · **Kayıt tarihi:** 2026-11-10

## Bağlam
Ücret; normal saat, gece farkı (22:00–06:00), hafta sonu farkı ve platform hizmet bedelinden oluşur. Oranlar zamanla değişebilir; yeni kalemler (ör. resmi tatil) eklenebilir. Geçmiş kayıtlar eski oranla kalmalıdır.

## Değerlendirilen seçenekler
1. **Tek fonksiyonda if/else** – kısa; ancak her yeni kural mevcut kodu değiştirir, test etmesi zor.
2. **Kural motoru / DSL** – esnek; bu ölçek için gereksiz karmaşık.
3. **Her bileşen ayrı Strategy + sürümlü yapılandırma (seçilen)**.

## Karar
Her ücret bileşeni ayrı `PayRuleStrategy` alt sınıfıdır ve ayrı `LineItem` üretir. Oranlar `PayRuleConfig` içindedir; platform yöneticisi değiştirdiğinde yeni sürüm oluşur, kazanç kayıtları hesaplandıkları sürümü saklar. Gece + hafta sonu çakışmasında varsayılan: primler birikmez, yüksek olan uygulanır (`stack_premiums=False`). Dakika bazlı sınıflandırma gece yarısını geçen vardiyaları doğru böler.

## Sonuçlar
(+) Yeni kural = yeni sınıf; `PayCalculator` değişmez (Açık/Kapalı). Çalışan ücret dökümünü kalem kalem görür.
(−) Dakika bazlı döngü uzun vardiyalarda O(dakika); 8 saatlik vardiyada < 0,1 ms ölçüldü.

## Kodda karşılığı
`backend/app/domain/pricing.py` (`PayRuleStrategy`, `NormalRateStrategy`, `NightPremiumStrategy`, `WeekendPremiumStrategy`, `PlatformFeeStrategy`, `PayCalculator`), `AdminService.update_pay_rules`.

## Doğrulama
`test_pricing_strategy.py` (9 test; `test_new_rule_can_be_added_without_changing_calculator`), `test_pay_rule_update_is_versioned`, `test_night_shift_earnings_breakdown_over_http`.
