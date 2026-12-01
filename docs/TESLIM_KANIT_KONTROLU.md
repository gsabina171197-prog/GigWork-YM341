# YM 341 / GigWork — teslim ve GitHub kanıt kontrolü

| Hoca kriteri | Depoda karşılığı | GitHub bağlantısı |
|---|---|---|
| Repository | Kaynak kod, testler, UML, DB şeması, web arayüzü | https://github.com/gsabina171197-prog/GigWork-YM341 |
| Commit geçmişi | İlk yükleme, CI (Ruff) düzeltmesi, web arayüzü güncellemesi | https://github.com/gsabina171197-prog/GigWork-YM341/commits/main |
| PR / inceleme | `feature/web-arayuz` dalından açılan PR + öz-inceleme listesi | PR açıldıktan sonra bağlantısını ekleyin |
| Görev takibi | Issue #1; `scripts/issues.json` görev taslağıdır (gerçekte açılmamış issue'lar kanıt olarak sunulmaz) | https://github.com/gsabina171197-prog/GigWork-YM341/issues |
| CI | `.github/workflows/ci.yml`: ruff + pytest + PostgreSQL şema doğrulaması | Actions sekmesindeki son yeşil çalıştırma |
| Modül, kod, UML | `backend/app/*`, `frontend/web/*`, `docs/diagrams/*`, ADR-0001…0004 | — |
| Test | 65 otomatik test (+4 HTTP), `docs/test-report.md` | CI çalıştırması |

Dürüst kapsam: çalışan REST API, web arayüzü ve otomatik testler mevcuttur. Kalıcı PostgreSQL adaptörü, gerçek ödeme entegrasyonu ve yerel mobil uygulama yoktur.
