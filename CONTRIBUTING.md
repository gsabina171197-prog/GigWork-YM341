# Katkı Kuralları

Bu tek kişilik proje için önerilen GitHub katkı iş akışı aşağıdadır. Arşiv Git geçmişini içermediği için geçmişte uygulandığı iddia edilmez.

## Dallanma (branching)
- `main` → yalnızca teslim/sürüm. Önerilen: doğrudan push kapalı (branch protection); GitHub üzerinden henüz doğrulanmadı.
- `develop` → entegrasyon dalı.
- Özellik dalları: `feature/ip<no>-<kisa-ad>` – ör. `feature/ip4-pay-strategy`, `feature/ip3-backup-offers`.
- Dokümantasyon: `docs/<konu>`; hata: `fix/<konu>`.

## Commit mesajları (Conventional Commits)
```
feat(pricing): gece farkı stratejisi eklendi (#26)
fix(backup): süresi dolan teklifte sonraki dalga başlatılmıyordu (#22)
test(scenarios): eşzamanlı yedek kabul testi
docs(uml): ödeme olay zinciri sıra diyagramı
refactor(states): Assignment durumları ayrı sınıflara taşındı
```
- Küçük ve anlamlı commit'ler; her commit kendi başına derlenebilir/test geçer olmalı.
- Issue numarası mesajda belirtilir: `(#12)`.

## Pull Request süreci
1. Issue'yu panoda **In Progress**'e taşıyın.
2. Dal açın, geliştirin, `pytest` ile doğrulayın.
3. PR açın (şablon otomatik gelir), `Closes #<issue>` yazın.
4. PR açıklamasında öz-inceleme kontrol listesi doldurulur (testler, diyagram, API dokümanı).
5. GitHub üzerinde CI (GitHub Actions) gerçekten yeşil ise → `develop`'a *squash değil* **merge commit** ile birleştirilir (commit geçmişi korunur).

## Kod standartları
- Kod, değişken ve commit dili İngilizce; kullanıcıya dönen mesajlar ve dokümantasyon Türkçe.
- Domain katmanı framework içe aktaramaz (`fastapi`, `sqlalchemy` yasak).
- Yeni iş kuralı → önce test. Yeni olay → `docs/diagrams` ilgili diyagram güncellenir.
- `ruff check app tests` temiz olmalı.
