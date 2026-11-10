# YM 341 / GigWork — Teslim ve GitHub kanıt denetimi

**Durum tarihi: 10.11.2026.** Bu belge kaynak kodunun arşivinden doğrulanan kanıt ile GitHub'dan ayrıca temin edilmesi gereken kanıtı ayrı tutar.

| Hoca kriteri | Kaynaktan doğrulanan karşılık | GitHub'da ayrıca yapılması gereken |
|---|---|---|
| Repository bağlantısı | 129 ZIP öğesi içeren teslim arşivi, çalışır kaynak kod | Gerçek depo URL'sini ekleyin; URL hazır değilse boş bırakın |
| Commit zaman çizelgesi | `.git` geçmişi ZIP'te yok | Gerçek `git log --oneline --date=iso` ve GitHub commits görünümü |
| PR / code review | `.github/PULL_REQUEST_TEMPLATE.md` mevcut | Gerçek PR ve öz-inceleme açıklaması varsa bağlantısını koyun; geçmiş PR varmış gibi göstermeyin |
| Issues / Projects | `scripts/issues.json` dosyasında 32 görev taslağı mevcut | Gerçekte oluşturduğunuz issue ve pano bağlantılarını yazın |
| Modül, kod, UML açıklaması | `backend/app/*`, `docs/diagrams/*`, ADR-0001…0004 | Savunmada dosyayı ve tasarım gerekçesini açıklayın |
| Yerel test | 68/68 geçti; ölçülen kapsam %89 | GitHub Actions yeşil CI bağlantısı ancak gerçek çalışmadan sonra |
| PostgreSQL | `db/schema.sql` tasarım ve kısıtlar | Çalışan adapter yok: hazır entegrasyon demeyin |

## Canlı doğrulama

```bash
cd backend
python -m pip install -r requirements-dev.txt
python -m pytest --cov=app --cov-report=term-missing
uvicorn app.main:app --reload
# http://127.0.0.1:8000/docs
```

API dokümantasyonunda 52 `/api/v1` operasyonu + 1 `/health` yer alır. Örnek veriler kalıcı değildir; `GIGWORK_SEED=1` varsayılandır. Test ve CI farklı şeylerdir; yalnız yerel testler doğrulanmıştır.

## GitHub'a yükleme (komutlar kullanıcı tarafından çalıştırılmalıdır)

1. Gerçekten mevcut GitHub deposu varsa önce onun en güncel kopyasında çalışın; geçmişi kaybettirecek `git init` veya force push yapmayın.
2. Yeni depo açmanız gerekiyorsa GitHub'da `gigwork-ym341` adlı boş depo açın. Depo kökünde `git init`, `git add .`, `git commit -m "chore: import verified GigWork delivery snapshot"`, `git branch -M main`, `git remote add origin <GERCEK_URL>`, `git push -u origin main` çalıştırın. Bu, **yalnız bugünün gerçek commit'ini oluşturur**; geçmiş aktivite kanıtı yerine geçmez.
3. Sonra Actions sekmesinde CI'nin gerçekten çalışmasını bekleyip sonucunu kontrol edin. `ruff` veya `psql` kaynaklı hata varsa ilgili logu düzeltin.
4. `scripts/issues.json` sadece taslaktır; gerçek issue numaraları oluşmadan iş paketlerini `#1...#32` diye kanıt olarak sunmayın.
5. Katkı tablosunda sarı/bekleyen alanlara doğrulanmış URL'leri işleyin.

**Dürüst kapsam beyanı:** Web/mobil prototip, çalışan REST API ve otomatik testler mevcuttur. Gerçek mobil uygulama mağaza sürümü, canlı banka transferi ve kalıcı PostgreSQL adapteri yoktur.
