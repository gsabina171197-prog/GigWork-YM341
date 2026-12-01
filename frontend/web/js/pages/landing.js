// Herkese açık tanıtım sayfası (giriş yapmamış ziyaretçiler için).
// Not: Bu sayfadaki pazar verileri kaynaklıdır (alt bilgideki kaynak listesi).
// Kullanıcı sayısı, müşteri yorumu veya gelir gibi doğrulanmamış veri gösterilmez.
import { icon } from "../ui.js";

const STEPS = [
  ["1", "İlanı aç", "Rol, saat, konum, kontenjan, saatlik ücret ve gerekli beceri/belge tek formda."],
  ["2", "Uygun kişiyle eşleş", "Yalnızca belgesi onaylı, becerisi tutan ve takvimi çakışmayan çalışanlar başvurabilir."],
  ["3", "Konumla giriş–çıkış", "Çalışan iş yeri alanında giriş yapar; alan dışı veya geç girişler işaretlenir."],
  ["4", "Onayla, öde", "İşletme saatleri onaylar; ücret kalem kalem hesaplanır, günlük ödeme kaydı oluşur."],
];

const BIZ = [
  ["shield", "Uygunluk kontrolü", "Belge süresi, beceri, puan ve takvim çakışması başvuru anında kontrol edilir."],
  ["pin", "Konum doğrulamalı yoklama", "30–2000 m yarıçaplı iş yeri alanı, GPS doğruluk uyarısı, geç kalma toleransı."],
  ["bolt", "Otomatik yedek çalışan", "Gelmeyen çalışan için en uygun 3 aday dalgalar halinde, 15 dk süreli teklif alır."],
  ["chart", "Doluluk ve maliyet raporu", "Doluluk oranı, gelmeme oranı, onaylı saat ve toplam maliyet tek ekranda."],
];
const WORKER = [
  ["search", "Yakındaki işleri bul", "Mesafe, ücret ve tarihe göre sıralı ilanlar; uygun olmadığın ilanda nedenini görürsün."],
  ["wallet", "Şeffaf kazanç", "Normal saat, gece (%25) ve hafta sonu (%50) primi ayrı satırlarda gösterilir."],
  ["clock", "Günlük ödeme kaydı", "Onaylanan saatler için ödeme kaydı aynı gün oluşur ve durumu takip edilir."],
  ["scale", "İtiraz hakkı", "Onaylanan saate itiraz edebilirsin; kayıtlar platform yöneticisine düşer."],
];

const SOURCES = [
  ["İŞKUR, 2025 Türkiye İşgücü Piyasası Araştırması", "https://iskur.gov.tr/medya/wxidr505/2025.pdf"],
  ["Milliyet Uzmanpara, yarı zamanlı çalışma (27.03.2026)", "https://uzmanpara.milliyet.com.tr/"],
];

const card = ([ic, t, d]) => `<div class="lp-feature">${icon(ic)}<h4>${t}</h4><p>${d}</p></div>`;

// Ürün ekranını gösteren küçük, statik önizleme (gerçek veri değildir).
const mock = () => `<div class="lp-mock" aria-hidden="true">
  <div class="lp-mock-top"><span></span><span></span><span></span><b>Saat Onayı</b></div>
  <div class="lp-mock-body">
    <div class="lp-row"><div class="lp-av">AY</div><div><b>Örnek çalışan A</b><small>Giriş 08:56 · Çıkış 14:04</small></div><em class="ok">Alan içi</em></div>
    <div class="lp-row"><div class="lp-av v">ZK</div><div><b>Örnek çalışan B</b><small>Giriş 09:12 · Çıkış 14:00</small></div><em class="warn">Geç giriş</em></div>
    <div class="lp-row"><div class="lp-av g">YD</div><div><b>Yedek çalışan</b><small>Teklif kabul · 09:41</small></div><em class="info">Yedek</em></div>
    <div class="lp-sum"><span>Onaylanan süre</span><b>4,5 sa × 270 TL</b><span>Çalışan kazancı</span><b>1.215 TL</b></div>
  </div>
</div>`;

export function landingPage(el) {
  document.title = "GigWork – Vardiyalık personel, ilandan ödemeye";
  el.innerHTML = `<div class="lp">
  <header class="lp-nav"><div class="lp-wrap">
    <a class="lp-brand" href="#/"><img src="assets/logo.svg" alt="">GigWork</a>
    <nav><a href="#nasil">Nasıl çalışır</a><a href="#isletme">İşletmeler</a><a href="#calisan">Çalışanlar</a><a href="#ucret">Ücretlendirme</a></nav>
    <div class="lp-nav-cta"><a class="btn ghost" href="#/login">Giriş yap</a><a class="btn" href="#/login">Demoyu dene</a></div>
  </div></header>

  <section class="lp-hero"><div class="lp-wrap lp-hero-grid">
    <div>
      <span class="lp-tag">Etkinlik · Depo · Perakende · Yiyecek-İçecek</span>
      <h1>Vardiyalık personeli <span>ilandan ödemeye</span> tek platformda yönetin.</h1>
      <p class="lp-lead">GigWork; uygun çalışanı bulmayı, iş yerinde konumla giriş–çıkışı, saat onayını, ücret hesabını ve gelmeyen çalışanın yerine yedek bulmayı tek akışta birleştirir.</p>
      <div class="lp-cta"><a class="btn lg" href="#/login">Canlı demoyu aç</a><a class="btn ghost lg" href="#/register">İşletme hesabı oluştur</a></div>
      <ul class="lp-checks"><li>${icon("check")}Çalışan için ücretsiz</li><li>${icon("check")}Kurulum gerektirmez (web + mobil uyumlu)</li><li>${icon("check")}Her işlem denetim kaydında</li></ul>
    </div>
    ${mock()}
  </div></section>

  <section class="lp-sec lp-problem"><div class="lp-wrap">
    <h2>Sorun: kısa süreli personel hâlâ telefon ve mesaj gruplarıyla yönetiliyor</h2>
    <p class="lp-sub">Son dakika iptalleri, kimin geldiğinin belirsizliği ve elle tutulan puantaj; hem işletmeye hem çalışana zaman ve para kaybettiriyor.</p>
    <div class="lp-stats">
      <div><b>398.618</b><span>İşverenlerin temininde güçlük çektiğini belirttiği kişi sayısı</span><small>İŞKUR İPA 2025</small></div>
      <div><b>%12,3</b><span>Kısmi süreli çalışma yapan işyeri oranı</span><small>İŞKUR İPA 2025</small></div>
      <div><b>%6,5</b><span>Türkiye'de yarı zamanlı çalışma oranı (OECD ortalaması ≈ %18)</span><small>Uzmanpara, 2026</small></div>
    </div>
  </div></section>

  <section class="lp-sec" id="nasil"><div class="lp-wrap">
    <h2>Nasıl çalışır?</h2>
    <div class="lp-steps">${STEPS.map(([n, t, d]) => `<div><i>${n}</i><h4>${t}</h4><p>${d}</p></div>`).join("")}</div>
    <div class="lp-chain"><span>Vardiya tamamlandı</span>→<span>Saat onaylandı</span>→<span>Ücret hesaplandı</span>→<span>Ödeme kaydı</span>
      <small>Çıkış işlemi ücret hesaplamaz; ücret yalnızca onaylanmış saatten doğar.</small></div>
  </div></section>

  <section class="lp-sec lp-alt" id="isletme"><div class="lp-wrap">
    <h2>İşletmeler için</h2><p class="lp-sub">Ekip lideri sahada, yönetici panelde: kim geldi, kim gelmedi, ne kadar ödenecek — anlık.</p>
    <div class="lp-grid">${BIZ.map(card).join("")}</div>
  </div></section>

  <section class="lp-sec" id="calisan"><div class="lp-wrap">
    <h2>Çalışanlar için</h2><p class="lp-sub">Öğrenciler, ek gelir arayanlar ve esnek çalışmak isteyenler için güvenilir, şeffaf vardiya işleri.</p>
    <div class="lp-grid">${WORKER.map(card).join("")}</div>
  </div></section>

  <section class="lp-sec lp-alt" id="ucret"><div class="lp-wrap lp-price-grid">
    <div>
      <h2>Basit ücretlendirme</h2>
      <p class="lp-sub" style="margin-left:0;text-align:left">İşletme, çalışana ödediği saatlik ücretin üzerine <b>onaylanan her saat için</b> sabit bir hizmet bedeli öder. Abonelik ve kurulum ücreti yoktur; çalışan hiçbir ücret ödemez.</p>
      <p class="small muted">Hizmet bedeli ve prim oranları platform yöneticisi tarafından sürümlenmiş kural olarak yönetilir; geçmiş kayıtlar eski kuralla kalır.</p>
    </div>
    <div class="lp-price">
      <div class="lp-price-head"><span>Hizmet bedeli</span><b>20 TL</b><small>/ onaylı saat (varsayılan)</small></div>
      <ul><li>${icon("check")}Sınırsız ilan ve konum</li><li>${icon("check")}Otomatik yedek çalışan</li><li>${icon("check")}Saat onayı, itiraz ve raporlar</li><li>${icon("check")}Rol bazlı yetki ve denetim kaydı</li></ul>
      <a class="btn block" href="#/register">Pilot başvurusu yap</a>
    </div>
  </div></section>

  <section class="lp-sec"><div class="lp-wrap">
    <h2>Neden GigWork?</h2>
    <div class="lp-table"><table>
      <thead><tr><th></th><th>Telefon / mesaj grubu</th><th>Genel iş ilanı sitesi</th><th>GigWork</th></tr></thead>
      <tbody>
        <tr><td>Belge ve beceri uygunluk kontrolü</td><td>—</td><td>Kısmen</td><td>${icon("check")}</td></tr>
        <tr><td>Konum doğrulamalı giriş–çıkış</td><td>—</td><td>—</td><td>${icon("check")}</td></tr>
        <tr><td>Onaya dayalı, kalem kalem ücret</td><td>—</td><td>—</td><td>${icon("check")}</td></tr>
        <tr><td>Gelmeyen çalışana otomatik yedek</td><td>Elle arama</td><td>—</td><td>${icon("check")}</td></tr>
        <tr><td>Denetim kaydı ve itiraz süreci</td><td>—</td><td>—</td><td>${icon("check")}</td></tr>
      </tbody></table></div>
  </div></section>

  <section class="lp-sec lp-final"><div class="lp-wrap">
    <h2>Ürünü 2 dakikada deneyin</h2>
    <p>Demo hesaplarıyla çalışan, işletme ve platform yöneticisi panellerini gezin; demo saatini ileri alarak gelmeme ve yedek çalışan akışını izleyin.</p>
    <div class="lp-cta" style="justify-content:center"><a class="btn lg" href="#/login">Demoyu başlat</a></div>
    <p class="lp-status">Durum: çalışan prototip (MVP). Gerçek para transferi, yerel mobil uygulama ve kalıcı veritabanı bağlantısı yol haritasındadır.</p>
  </div></section>

  <footer class="lp-foot"><div class="lp-wrap">
    <div><b>GigWork</b> · YM 341 Yazılım Tasarımı ve Mimarisi dönem projesi · Doğuş Üniversitesi</div>
    <div class="lp-src">Kaynaklar: ${SOURCES.map(([t, u]) => `<a href="${u}" target="_blank" rel="noopener">${t}</a>`).join(" · ")}</div>
  </div></footer>
</div>`;
  el.querySelectorAll('.lp-nav nav a').forEach((a) => a.addEventListener("click", (e) => {
    e.preventDefault(); el.querySelector(a.getAttribute("href"))?.scrollIntoView({ behavior: "smooth" });
  }));
}
