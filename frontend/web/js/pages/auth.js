// Giriş ve kayıt ekranları.
import { api, auth } from "../api.js";
import { esc, icon, busy, formData, toast, toastError } from "../ui.js";

const DEMO = [
  ["calisan1@gigwork.local", "Ali Yılmaz", "Çalışan · mobil arayüz", "AY"],
  ["ik@etkinlikpro.local", "Ayşe Demir", "İşletme · EtkinlikPro Organizasyon", "AD"],
  ["ops@hizlidepo.local", "Mehmet Kaya", "İşletme · HızlıDepo Lojistik", "MK"],
  ["admin@gigwork.local", "Platform Yöneticisi", "Yönetim paneli", "PY"],
];

const hero = () => `<div class="auth-hero">
  <a class="brand" href="#/" style="color:#fff;text-decoration:none" title="Tanıtım sayfasına dön"><img src="assets/logo.svg" alt="">GigWork</a>
  <h2>Vardiyalık personeli ilandan ödemeye tek platformda yönetin.</h2>
  <p>Etkinlik, depo ve perakende işletmeleri için uygunluk kontrollü başvuru, konumla giriş–çıkış, onaya dayalı ücret hesabı ve otomatik yedek çalışan.</p>
  <div class="flow">
    <div><b>1</b>İşletme vardiya ilanı açar, uygun çalışanlar başvurur</div>
    <div><b>2</b>Çalışan iş yerinde konumla giriş–çıkış yapar</div>
    <div><b>3</b>İşletme saatleri onaylar → ücret ve günlük ödeme kaydı</div>
    <div><b>4</b>Gelmeyen çalışanın yerine yedek teklifi otomatik gider</div>
  </div>
  <div class="foot">YM 341 Yazılım Tasarımı ve Mimarisi · Doğuş Üniversitesi</div>
</div>`;

export async function loginPage(el, { onLogin }) {
  let demoOn = false;
  try { demoOn = (await api.demoStatus()).enabled; } catch { /* ignore */ }
  el.innerHTML = `<div class="auth">${hero()}
    <div class="auth-form"><div class="auth-card">
      <h1>Giriş yap</h1><p class="muted" style="margin:0 0 20px">Hesabınızla devam edin.</p>
      <form id="login-form" autocomplete="on">
        <div class="field"><label for="email">E-posta</label><input class="input" id="email" name="email" type="email" required autocomplete="username"></div>
        <div class="field"><label for="password">Şifre</label><input class="input" id="password" name="password" type="password" required autocomplete="current-password"></div>
        <button class="btn lg block" type="submit">Giriş yap</button>
      </form>
      <p class="small muted" style="text-align:center;margin-top:12px">Hesabınız yok mu? <a href="#/register">Kayıt olun</a> · <a href="#/">Tanıtım sayfası</a></p>
      ${demoOn ? `<div class="divider">Demo hesapları (şifre: Demo12345!)</div>
      <div class="demo-accounts">${DEMO.map(([e, n, r, i]) => `<button class="demo-acc" data-email="${e}"><span class="avatar">${i}</span><span><b>${esc(n)}</b><span>${esc(r)}</span></span></button>`).join("")}</div>` : ""}
    </div></div></div>`;
  const doLogin = async (email, password, btn) => {
    await busy(btn, async () => {
      const r = await api.login(email, password);
      auth.token = r.access_token;
      await onLogin();
    });
  };
  el.querySelector("#login-form").addEventListener("submit", (e) => {
    e.preventDefault(); const f = formData(e.target);
    doLogin(f.email, f.password, e.target.querySelector("button")).catch(() => {});
  });
  el.querySelectorAll(".demo-acc").forEach((b) => b.addEventListener("click", () => doLogin(b.dataset.email, "Demo12345!", b).catch(() => {})));
}

export const SKILLS = [["karsilama", "Karşılama"], ["iletisim", "İletişim"], ["ingilizce", "İngilizce"], ["paketleme", "Paketleme"], ["sayim", "Sayım"], ["forklift", "Forklift"], ["kasa", "Kasa"], ["servis", "Servis"]];

export function registerPage(el) {
  el.innerHTML = `<div class="auth">${hero()}
    <div class="auth-form"><div class="auth-card" style="width:min(520px,100%)">
      <h1>Kayıt ol</h1><p class="muted" style="margin:0 0 14px">Çalışan veya işletme hesabı oluşturun.</p>
      <div class="tabs"><a href="#" data-tab="worker" class="active">Çalışan</a><a href="#" data-tab="business">İşletme</a></div>
      <form id="reg-worker">
        <div class="form-grid">
          <div class="field full"><label>Ad soyad</label><input class="input" name="full_name" required></div>
          <div class="field"><label>E-posta</label><input class="input" name="email" type="email" required></div>
          <div class="field"><label>Şifre</label><input class="input" name="password" type="password" minlength="8" required><span class="hint">En az 8 karakter</span></div>
          <div class="field"><label>Telefon</label><input class="input" name="phone"></div>
          <div class="field"><label>Deneyim (yıl)</label><input class="input" name="experience_years" type="number" min="0" value="0"></div>
          <div class="field"><label>İl</label><input class="input" name="city" value="İstanbul" required></div>
          <div class="field"><label>İlçe</label><input class="input" name="district" required></div>
          <div class="field full"><label>Beceriler</label><div class="checks">${SKILLS.map(([k, v]) => `<label><input type="checkbox" name="skills" value="${k}">${v}</label>`).join("")}</div></div>
          <div class="field full"><label>Konum</label><div class="row"><span class="small muted" id="home-label">Varsayılan: İstanbul merkez</span><button type="button" class="btn ghost sm" id="use-gps">${icon("pin")} Konumumu kullan</button></div></div>
        </div>
        <label class="small" style="display:flex;gap:8px;margin:6px 0 14px"><input type="checkbox" required> KVKK aydınlatma metnini okudum; konumumun yalnızca giriş–çıkış anında işlenmesini kabul ediyorum.</label>
        <button class="btn lg block">Hesap oluştur</button>
      </form>
      <form id="reg-business" hidden>
        <div class="form-grid">
          <div class="field full"><label>İşletme adı</label><input class="input" name="business_name" required></div>
          <div class="field"><label>Faaliyet alanı</label><select class="input" name="sector"><option>Etkinlik</option><option>Depo</option><option>Perakende</option><option>Yiyecek-İçecek</option><option>Lojistik</option></select></div>
          <div class="field"><label>Yetkili kişi</label><input class="input" name="full_name" required></div>
          <div class="field"><label>E-posta</label><input class="input" name="email" type="email" required></div>
          <div class="field"><label>Şifre</label><input class="input" name="password" type="password" minlength="8" required></div>
          <div class="field full"><label>Telefon</label><input class="input" name="phone"></div>
        </div>
        <div class="notice info" style="margin-bottom:12px">İşletme hesapları platform yöneticisinin denetiminden sonra aktifleşir.</div>
        <button class="btn lg block">Başvuru gönder</button>
      </form>
      <p class="small muted" style="text-align:center;margin-top:12px"><a href="#/login">Girişe dön</a> · <a href="#/">Tanıtım sayfası</a></p>
    </div></div></div>`;
  let home = { lat: 41.0082, lng: 28.9784 };
  el.querySelectorAll("[data-tab]").forEach((t) => t.addEventListener("click", (e) => {
    e.preventDefault();
    el.querySelectorAll("[data-tab]").forEach((x) => x.classList.toggle("active", x === t));
    el.querySelector("#reg-worker").hidden = t.dataset.tab !== "worker";
    el.querySelector("#reg-business").hidden = t.dataset.tab !== "business";
  }));
  el.querySelector("#use-gps").addEventListener("click", () => {
    if (!navigator.geolocation) return toast("Tarayıcı konum desteği yok", "bad");
    navigator.geolocation.getCurrentPosition((p) => { home = { lat: p.coords.latitude, lng: p.coords.longitude }; el.querySelector("#home-label").textContent = `${home.lat.toFixed(4)}, ${home.lng.toFixed(4)}`; },
      () => toast("Konum izni verilmedi", "bad"));
  });
  el.querySelector("#reg-worker").addEventListener("submit", async (e) => {
    e.preventDefault(); const f = formData(e.target);
    const body = { ...f, experience_years: Number(f.experience_years || 0), skills: [].concat(f.skills || []), home: { lat: home.lat, lng: home.lng }, max_travel_km: 25 };
    try {
      await busy(e.target.querySelector("button.btn.lg"), () => api.post("/auth/register/worker", body));
      const r = await api.login(f.email, f.password); auth.token = r.access_token;
      toast("Hesabınız oluşturuldu. Belgelerinizi yükleyerek başvurulara hazır olun.", "ok");
      location.hash = "#/w/documents"; location.reload();
    } catch { /* busy gösterdi */ }
  });
  el.querySelector("#reg-business").addEventListener("submit", async (e) => {
    e.preventDefault(); const f = formData(e.target);
    try {
      await busy(e.target.querySelector("button.btn.lg"), () => api.post("/auth/register/business", f));
      toast("Başvurunuz alındı. Platform yöneticisi onayından sonra giriş yapabilirsiniz.", "ok");
      location.hash = "#/login";
    } catch { /* gösterildi */ }
  });
}
