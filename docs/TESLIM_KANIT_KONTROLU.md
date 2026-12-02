# YM 341 / GigWork — teslim ve GitHub kanıt kontrolü

| Hoca kriteri | Depoda karşılığı | GitHub bağlantısı |
|---|---|---|
| Repository | Kaynak kod, testler, UML, DB şeması, web arayüzü | https://github.com/gsabina171197-prog/GigWork-YM341 |
| Commit geçmişi | Gerçek commit listesi depodan doğrulanmalı | https://github.com/gsabina171197-prog/GigWork-YM341/commits/main |
| PR / inceleme | Öz-inceleme listesi; PR varsa bağlantı | PR açıldıktan sonra bağlantısını ekleyin |
| Görev takibi | `scripts/issues.json` görev taslağıdır (gerçekte açılmamış issue'lar kanıt olarak sunulmaz) | https://github.com/gsabina171197-prog/GigWork-YM341/issues |
| CI | `.github/workflows/ci.yml`: ruff + pytest + PostgreSQL şema doğrulaması | Actions sekmesindeki son yeşil çalıştırma |
| Modül, kod, UML | `backend/app/*`, `frontend/web/*`, `docs/diagrams/*`, ADR-0001…0008 | — |
| Test | 102 otomatik test (78 + 23 HTTP entegrasyon), `docs/test-report.md` | CI çalıştırması |

Dürüst kapsam: çalışan REST API, web arayüzü ve otomatik testler mevcuttur. Kalıcı PostgreSQL adaptörü, gerçek ödeme entegrasyonu ve yerel mobil uygulama yoktur.
