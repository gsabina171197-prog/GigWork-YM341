// Ortak arayüz yardımcıları: kaçışlama, biçimlendirme, ikonlar, rozetler, toast ve modal.

export const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

// ---------- biçimlendirme (tr-TR) ----------
const nf = new Intl.NumberFormat("tr-TR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
export const tl = (v) => (v === null || v === undefined || v === "") ? "—" : `${nf.format(Number(v))} TL`;
export const num = (v, d = 0) => new Intl.NumberFormat("tr-TR", { maximumFractionDigits: d }).format(Number(v || 0));
export const pct = (v) => `%${num(Number(v || 0) * 100, 0)}`;
export const d = (s) => (s instanceof Date ? s : new Date(s));
export const fmtDate = (s) => s ? d(s).toLocaleDateString("tr-TR", { day: "2-digit", month: "short", year: "numeric" }) : "—";
export const fmtDay = (s) => d(s).toLocaleDateString("tr-TR", { weekday: "short", day: "2-digit", month: "short" });
export const fmtTime = (s) => s ? d(s).toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit" }) : "—";
export const fmtDT = (s) => s ? `${fmtDay(s)} ${fmtTime(s)}` : "—";
export const range = (a, b) => `${fmtDay(a)} · ${fmtTime(a)}–${fmtTime(b)}`;
export const hours = (min) => min === null || min === undefined ? "—" : `${num(min / 60, 2)} sa`;
export const isoLocal = (dt) => { const p = (n) => String(n).padStart(2, "0"); return `${dt.getFullYear()}-${p(dt.getMonth() + 1)}-${p(dt.getDate())}T${p(dt.getHours())}:${p(dt.getMinutes())}`; };
export const isoDate = (dt) => isoLocal(dt).slice(0, 10);
export const initials = (n) => (n || "?").split(/\s+/).map((x) => x[0]).slice(0, 2).join("").toUpperCase();

// ---------- ikonlar (inline SVG, 24px grid) ----------
const P = {
  search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
  calendar: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
  wallet: '<rect x="3" y="6" width="18" height="14" rx="2"/><path d="M16 13h2M3 10h18M7 6V4h10v2"/>',
  bell: '<path d="M6 16V11a6 6 0 1 1 12 0v5l2 2H4z"/><path d="M10 20a2 2 0 0 0 4 0"/>',
  user: '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
  doc: '<path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5M10 13h6M10 17h6"/>',
  bolt: '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',
  grid: '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  users: '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><circle cx="17" cy="9" r="2.5"/><path d="M16 14.5a5 5 0 0 1 6 5.5"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  chart: '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
  star: '<path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1 6.2L12 17.3 6.5 20.2l1-6.2L3 9.6l6.2-.9z"/>',
  shield: '<path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6z"/><path d="m9 12 2 2 4-4"/>',
  building: '<path d="M4 21V5l8-2v18M12 8h8v13M8 9h.01M8 13h.01M8 17h.01M16 12h.01M16 16h.01"/>',
  scale: '<path d="M12 3v18M5 21h14M6 7h12M6 7l-3 7h6zM18 7l-3 7h6z"/>',
  sliders: '<path d="M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0"/><circle cx="16" cy="6" r="2"/><circle cx="10" cy="12" r="2"/><circle cx="18" cy="18" r="2"/>',
  list: '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
  logout: '<path d="M15 4h4v16h-4M10 8l-4 4 4 4M6 12h11"/>',
  pin: '<path d="M12 21s7-6.2 7-12a7 7 0 0 0-14 0c0 5.8 7 12 7 12z"/><circle cx="12" cy="9" r="2.5"/>',
  check: '<path d="m5 12 5 5 9-10"/>',
  x: '<path d="M6 6l12 12M18 6 6 18"/>',
  inbox: '<path d="M3 13h5l2 3h4l2-3h5M5 5h14l2 8v6H3v-6z"/>',
  money: '<rect x="2" y="6" width="20" height="12" rx="2"/><circle cx="12" cy="12" r="3"/>',
  refresh: '<path d="M20 11a8 8 0 1 0-2.3 5.7M20 4v7h-7"/>',
  play: '<path d="M7 4v16l13-8z"/>',
};
export const icon = (n) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${P[n] || ""}</svg>`;

// ---------- durum rozetleri ----------
const ST = {
  APPLIED: ["Başvuruldu", ""], ACCEPTED: ["Onaylandı", "violet"], CHECKED_IN: ["Çalışıyor", "warn"],
  COMPLETED: ["Saat onayı bekliyor", "warn"], HOURS_APPROVED: ["Saat onaylandı", "ok"], PAYMENT_RECORDED: ["Ödeme kaydı oluştu", "ok"],
  REJECTED: ["Reddedildi", "gray"], WITHDRAWN: ["Geri çekildi", "gray"], CANCELLED: ["İptal", "gray"], NO_SHOW: ["Gelmedi", "bad"],
  DISPUTED: ["Uyuşmazlık", "bad"],
  DRAFT: ["Taslak", "gray"], OPEN: ["Başvuruya açık", ""], FULL: ["Kontenjan doldu", "ok"], IN_PROGRESS: ["Devam ediyor", "warn"],
  PENDING: ["Bekliyor", "warn"], PROCESSING: ["İşleniyor", ""], PAID: ["Ödendi", "ok"], FAILED: ["Başarısız", "bad"],
  APPROVED: ["Onaylı", "ok"], PENDING_REVIEW: ["İnceleme bekliyor", "warn"], ACTIVE: ["Aktif", "ok"], SUSPENDED: ["Askıda", "bad"],
  RESOLVED: ["Çözüldü", "ok"], EXPIRED: ["Süresi doldu", "gray"], DECLINED: ["Reddedildi", "gray"], SUPERSEDED: ["Başkası aldı", "gray"],
};
export const badge = (st) => { const [t, c] = ST[st] || [st, "gray"]; return `<span class="badge ${c}">${esc(t)}</span>`; };
const FLAGS = { OUTSIDE_GEOFENCE: ["Sınır dışı", "bad"], LOW_GPS_ACCURACY: ["Düşük GPS doğruluğu", "warn"], LATE_ARRIVAL: ["Geç giriş", "warn"], EARLY_LEAVE: ["Erken çıkış", "warn"], MISSING_CHECK_OUT: ["Çıkış yok", "bad"] };
export const flagLabel = (f) => FLAGS[f]?.[0] || f;
export const flagBadges = (fl) => (fl || []).length ? fl.map((f) => `<span class="badge ${FLAGS[f]?.[1] || "gray"} plain">${esc(FLAGS[f]?.[0] || f)}</span>`).join(" ") : `<span class="badge ok plain">Uyarı yok</span>`;
export const stars = (v) => v ? `<span class="stars" aria-label="${v} yıldız">${"★".repeat(Math.round(v))}${"☆".repeat(5 - Math.round(v))}</span> <span class="small muted">${num(v, 1)}</span>` : `<span class="small muted">Henüz puan yok</span>`;
export const empty = (title, text = "", ic = "inbox") => `<div class="empty">${icon(ic)}<b>${esc(title)}</b>${esc(text)}</div>`;
export const loading = () => `<div class="card card-pad"><div class="skeleton" style="width:40%"></div><div class="skeleton"></div><div class="skeleton" style="width:75%"></div></div>`;

// ---------- toast ----------
export function toast(msg, kind = "", details = []) {
  const el = document.createElement("div");
  el.className = `toast ${kind}`;
  el.innerHTML = esc(msg) + (details.length ? `<ul>${details.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : "");
  document.getElementById("toasts").appendChild(el);
  setTimeout(() => el.remove(), details.length ? 7000 : 3800);
}
export const toastError = (e) => toast(e.message || "Beklenmeyen hata", "bad", e.details || []);

// ---------- modal ----------
export function modal({ title, body, footer = "", wide = false, onMount }) {
  const root = document.getElementById("modal-root");
  root.innerHTML = `<div class="modal-bg" data-close><div class="modal ${wide ? "wide" : ""}" role="dialog" aria-modal="true" aria-label="${esc(title)}">
    <div class="modal-h"><h3>${esc(title)}</h3><button class="icon-btn" data-close aria-label="Kapat" style="color:var(--mute)">${icon("x")}</button></div>
    <div class="modal-b">${body}</div>${footer ? `<div class="modal-f">${footer}</div>` : ""}</div></div>`;
  const bg = root.firstElementChild;
  const close = () => { root.innerHTML = ""; document.removeEventListener("keydown", onKey); };
  const onKey = (e) => { if (e.key === "Escape") close(); };
  document.addEventListener("keydown", onKey);
  bg.addEventListener("click", (e) => { if (e.target.hasAttribute("data-close") || e.target.closest("button[data-close]")) close(); });
  const first = bg.querySelector("input, select, textarea, button.btn");
  first?.focus();
  onMount?.(bg.querySelector(".modal"), close);
  return close;
}

export function confirmBox(title, text, okLabel = "Onayla", kind = "") {
  return new Promise((resolve) => {
    let done = false;
    const close = modal({
      title, body: `<p style="margin:0">${esc(text)}</p>`,
      footer: `<button class="btn ghost" data-close>Vazgeç</button><button class="btn ${kind}" data-ok>${esc(okLabel)}</button>`,
      onMount: (m, c) => m.querySelector("[data-ok]").addEventListener("click", () => { done = true; c(); resolve(true); }),
    });
    const root = document.getElementById("modal-root");
    const obs = new MutationObserver(() => { if (!root.firstChild) { obs.disconnect(); if (!done) resolve(false); } });
    obs.observe(root, { childList: true });
    return close;
  });
}

// Bir butonu işlem süresince kilitler ve hatayı toast olarak gösterir.
export async function busy(btn, fn) {
  const prev = btn?.innerHTML;
  if (btn) { btn.disabled = true; btn.innerHTML = "İşleniyor…"; }
  try { return await fn(); } catch (e) { toastError(e); throw e; } finally { if (btn) { btn.disabled = false; btn.innerHTML = prev; } }
}

export function formData(form) {
  const o = {};
  new FormData(form).forEach((v, k) => { if (o[k] !== undefined) o[k] = [].concat(o[k], v); else o[k] = v; });
  return o;
}

// Haversine – istemcide anlık mesafe gösterimi için (sunucu da aynı hesabı yapar).
export function distanceM(a, b) {
  const R = 6371000, r = (x) => (x * Math.PI) / 180;
  const h = Math.sin(r(b.lat - a.lat) / 2) ** 2 + Math.cos(r(a.lat)) * Math.cos(r(b.lat)) * Math.sin(r(b.lng - a.lng) / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(h));
}

export function geoMap(center, radius, point) {
  // Basit ölçekli harita: merkez ortada, sınır çemberi; nokta göreli konumda.
  const W = 600, H = 230, scale = 90 / Math.max(radius, 1); // yarıçap ≈ 90px
  let px = W / 2, py = H / 2, dist = null;
  if (point) {
    dist = distanceM(center, point);
    const dx = (point.lng - center.lng) * 111320 * Math.cos((center.lat * Math.PI) / 180);
    const dy = (point.lat - center.lat) * 110540;
    px = Math.max(12, Math.min(W - 12, W / 2 + dx * scale));
    py = Math.max(12, Math.min(H - 12, H / 2 - dy * scale));
  }
  const inside = dist !== null && dist <= radius;
  return `<div class="geo"><svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Coğrafi sınır haritası">
    <circle cx="${W / 2}" cy="${H / 2}" r="90" fill="rgba(47,111,222,.12)" stroke="#2f6fde" stroke-width="2" stroke-dasharray="6 5"/>
    <circle cx="${W / 2}" cy="${H / 2}" r="5" fill="#13284a"/>
    <text x="${W / 2}" y="${H / 2 + 22}" font-size="12" fill="#13284a" text-anchor="middle">İş yeri</text>
    ${point ? `<circle cx="${px}" cy="${py}" r="9" fill="${inside ? "#10805a" : "#c3352b"}" stroke="#fff" stroke-width="3"/>
    <text x="${px + 13}" y="${py + 4}" font-size="12" fill="${inside ? "#10805a" : "#c3352b"}">Siz</text>` : ""}
  </svg><div class="legend">Sınır ${num(radius)} m${dist !== null ? ` · uzaklık <b>${num(dist)} m</b> · ${inside ? "sınır içinde" : "sınır dışında"}` : ""}</div></div>`;
}

export function barChart(items, { money = true } = {}) {
  const max = Math.max(1, ...items.map((i) => i.value));
  return `<div class="bars">${items.map((i) => `<div class="bar ${i.future ? "future" : ""}" style="height:${Math.max(1.5, (i.value / max) * 100)}%" title="${esc(i.label)}: ${money ? tl(i.value) : i.value}">
    ${i.value ? `<i>${money ? num(i.value) : i.value}</i>` : ""}<span>${esc(i.label)}</span></div>`).join("")}</div>`;
}

export function promptBox(title, label, value = "") {
  return new Promise((resolve) => {
    let done = false;
    modal({
      title, body: `<div class="field"><label>${esc(label)}</label><textarea class="input" id="pb">${esc(value)}</textarea></div>`,
      footer: `<button class="btn ghost" data-close>Vazgeç</button><button class="btn" data-ok>Kaydet</button>`,
      onMount: (m, c) => m.querySelector("[data-ok]").addEventListener("click", () => { done = true; const v = m.querySelector("#pb").value; c(); resolve(v); }),
    });
    const root = document.getElementById("modal-root");
    const obs = new MutationObserver(() => { if (!root.firstChild) { obs.disconnect(); if (!done) resolve(null); } });
    obs.observe(root, { childList: true });
  });
}
