// Çalışan ekranları: iş arama, ilan detayı, vardiyalarım (konumla giriş–çıkış), kazançlar, yedek teklifler, bildirimler, belgeler, profil.
import { api } from "../api.js";
import { SKILLS } from "./auth.js";
import {
  esc, icon, tl, num, fmtDate, fmtDay, fmtTime, fmtDT, range, hours, badge, flagBadges, stars, empty, loading,
  toast, toastError, modal, confirmBox, busy, formData, geoMap, barChart, isoDate, isoLocal, d, flagLabel,
} from "../ui.js";

const CATS = [["", "Tümü"], ["etkinlik", "Etkinlik"], ["depo", "Depo"], ["perakende", "Perakende"], ["lojistik", "Lojistik"]];
const dateBox = (s) => `<div class="datebox"><b>${d(s).getDate()}</b><span>${d(s).toLocaleDateString("tr-TR", { month: "short" })}</span></div>`;

// ------------------------------------------------------------------ İş Ara
export async function search(ctx) {
  ctx.setTitle("İş Ara", "Size uygun günlük ve vardiyalık işleri bulun");
  const home = ctx.user.profile?.home;
  const f0 = ctx.state.searchFilters || { city: "İstanbul", category: "", day: "", min_hourly_rate: "", sort: "start", near: "" };
  ctx.el.innerHTML = `<div class="card card-pad" style="margin-bottom:16px"><form class="filters" id="f">
      <div class="field"><label>İl</label><select class="input" name="city"><option>İstanbul</option><option value="">Tümü</option></select></div>
      <div class="field"><label>Kategori</label><select class="input" name="category">${CATS.map(([v, t]) => `<option value="${v}" ${f0.category === v ? "selected" : ""}>${t}</option>`).join("")}</select></div>
      <div class="field"><label>Tarih</label><input class="input" type="date" name="day" value="${esc(f0.day)}"></div>
      <div class="field"><label>Min. saatlik ücret</label><input class="input" type="number" name="min_hourly_rate" placeholder="TL" value="${esc(f0.min_hourly_rate)}"></div>
      <div class="field"><label>Mesafe</label><select class="input" name="near"><option value="">Fark etmez</option>${[5, 10, 25].map((k) => `<option value="${k}" ${String(f0.near) === String(k) ? "selected" : ""}>≤ ${k} km</option>`).join("")}</select></div>
      <div class="field"><label>Sırala</label><select class="input" name="sort">${[["start", "En yakın tarih"], ["rate", "En yüksek ücret"], ["distance", "En yakın konum"], ["rating", "İşletme puanı"]].map(([v, t]) => `<option value="${v}" ${f0.sort === v ? "selected" : ""}>${t}</option>`).join("")}</select></div>
    </form></div><div id="results">${loading()}</div>`;
  const form = ctx.el.querySelector("#f");
  const load = async () => {
    const f = formData(form); ctx.state.searchFilters = f;
    const q = { city: f.city, category: f.category, day: f.day, min_hourly_rate: f.min_hourly_rate, sort: f.sort };
    if ((f.near || f.sort === "distance") && home) Object.assign(q, { lat: home.lat, lng: home.lng, radius_km: f.near || undefined });
    const rows = await api.get("/shifts/search", q);
    const box = ctx.el.querySelector("#results");
    if (!rows.length) { box.innerHTML = `<div class="card">${empty("Bu filtrelere uygun ilan yok", "Filtreleri genişletmeyi deneyin.", "search")}</div>`; return; }
    box.innerHTML = `<p class="small muted" style="margin:0 0 10px">${rows.length} ilan bulundu</p><div class="list">${rows.map((r) => `
      <a class="card job" href="#/w/shift/${r.id}" style="color:inherit;text-decoration:none">
        ${dateBox(r.start_at)}
        <div><h3>${esc(r.title)}</h3>
          <div class="meta"><span>${icon("building").replace("<svg", '<svg style="width:14px;height:14px;vertical-align:-2px"')} ${esc(r.business)} ${r.business_rating ? `· ★ ${num(r.business_rating, 1)}` : ""}</span>
          <span>${esc(range(r.start_at, r.end_at))}</span><span>${esc(r.district)}${r.distance_km !== null ? ` · ${num(r.distance_km, 1)} km` : ""}</span></div>
          <div style="margin-top:6px"><span class="chip">${esc(r.category)}</span><span class="chip">${r.open_slots} boş yer</span></div></div>
        <div class="right"><div class="money">${tl(r.hourly_rate).replace(",00", "")}<span class="small muted">/sa</span></div><span class="small muted">Detay →</span></div>
      </a>`).join("")}</div>`;
  };
  form.addEventListener("change", () => load().catch(toastError));
  await load();
}

// ------------------------------------------------------------------ İlan detayı
export async function shiftDetail(ctx) {
  const [s, el] = await Promise.all([api.get(`/shifts/${ctx.params.id}`), api.get(`/shifts/${ctx.params.id}/eligibility`)]);
  ctx.setTitle(s.title, `${s.business} · ${s.location_name}`);
  ctx.actions(`<a class="btn ghost" href="#/w/search">← İlanlara dön</a>`);
  const already = el.reasons.some((r) => r.includes("daha önce başvurdunuz"));
  const home = ctx.user.profile?.home;
  const rules = ["Hesap aktif", "İlan başvuruya açık", "Gerekli beceriler", "Geçerli ve onaylı belgeler", "Saat çakışması yok", "Kontenjan uygun", "Müsaitlik aralığı"];
  ctx.el.innerHTML = `<div class="grid g-main">
    <div class="grid">
      <div class="card card-pad">
        <div class="spread" style="margin-bottom:10px"><div class="row">${badge(s.status)}<span class="chip">${esc(s.category)}</span></div><span class="small muted">${s.open_slots}/${s.headcount} boş yer</span></div>
        <p style="margin:0 0 14px">${esc(s.description)}</p>
        <div class="kv"><span>Tarih ve saat</span><b>${esc(range(s.start_at, s.end_at))}</b></div>
        <div class="kv"><span>Adres</span><b>${esc(s.location_name)} – ${esc(s.address)}</b></div>
        <div class="kv"><span>Saatlik ücret</span><b>${tl(s.hourly_rate)}</b></div>
        <div class="kv"><span>Mola (ücretsiz)</span><b>${s.break_minutes} dk</b></div>
        <div class="kv"><span>Ücretli süre</span><b>${num(s.paid_hours, 2)} saat</b></div>
        <div class="kv"><span>Son başvuru</span><b>${fmtDT(s.application_deadline)}</b></div>
        <div class="kv"><span>Gerekli beceriler</span><span>${s.required_skills.map((x) => `<span class="chip">${esc(x)}</span>`).join("") || "—"}</span></div>
        <div class="kv"><span>Gerekli belgeler</span><span>${s.required_documents.map((x) => `<span class="chip">${esc(x)}</span>`).join("") || "—"}</span></div>
        <div class="kv"><span>İşletme puanı</span><span>${stars(s.business_rating)}</span></div>
      </div>
      <div class="card"><div class="card-h"><h3>Konum ve çalışma alanı</h3><span class="small muted">Giriş–çıkış bu sınır içinde doğrulanır</span></div>
        <div class="card-b">${geoMap({ lat: s.lat, lng: s.lng }, s.radius_m, null)}${home ? `<p class="small muted" style="margin:8px 0 0">Evinize uzaklık yaklaşık ${num(distanceKm(home, s), 1)} km.</p>` : ""}</div></div>
    </div>
    <div class="grid" style="align-content:start">
      <div class="card"><div class="card-h"><h3>Tahmini kazanç</h3></div><div class="card-b">
        ${s.estimate_breakdown.map((i) => `<div class="kv"><span>${esc(i.info)}</span><b class="money">${tl(i.amount)}</b></div>`).join("")}
        <div class="kv"><span><b>Toplam (tahmini)</b></span><b class="money ok" style="font-size:18px">${tl(s.estimated_earning)}</b></div>
        <p class="small muted" style="margin:8px 0 0">${esc(s.note)}</p></div></div>
      <div class="card"><div class="card-h"><h3>Başvuru uygunluğu</h3>${el.eligible ? '<span class="badge ok">Uygunsunuz</span>' : '<span class="badge bad">Uygun değil</span>'}</div><div class="card-b">
        <ul class="checklist">${el.eligible ? rules.map((r) => `<li><span class="y">✓</span>${r}</li>`).join("") : el.reasons.map((r) => `<li><span class="n">✕</span>${esc(r)}</li>`).join("")}</ul>
        <div style="margin-top:14px">${el.eligible ? `<button class="btn lg block" id="apply">Başvur</button>` : already ? `<a class="btn ghost block" href="#/w/shifts">Başvurumu görüntüle</a>` : `<a class="btn ghost block" href="#/w/documents">Belgelerimi yönet</a>`}</div>
      </div></div>
    </div></div>`;
  ctx.el.querySelector("#apply")?.addEventListener("click", async (e) => {
    try { await busy(e.target, () => api.post(`/shifts/${s.id}/applications`)); toast("Başvurunuz iletildi. İşletmenin kararı bildirim olarak gelecek.", "ok"); location.hash = "#/w/shifts"; } catch { /* busy */ }
  });
}
const distanceKm = (a, b) => { const R = 6371, r = (x) => (x * Math.PI) / 180; const h = Math.sin(r(b.lat - a.lat) / 2) ** 2 + Math.cos(r(a.lat)) * Math.cos(r(b.lat)) * Math.sin(r(b.lng - a.lng) / 2) ** 2; return 2 * R * Math.asin(Math.sqrt(h)); };

// ------------------------------------------------------------------ Vardiyalarım
const GROUPS = {
  upcoming: ["Yaklaşan", ["APPLIED", "ACCEPTED", "CHECKED_IN"]],
  pending: ["Onay / ödeme", ["COMPLETED", "DISPUTED", "HOURS_APPROVED"]],
  past: ["Geçmiş", ["PAYMENT_RECORDED", "REJECTED", "WITHDRAWN", "CANCELLED", "NO_SHOW"]],
};

export async function myShifts(ctx) {
  ctx.setTitle("Vardiyalarım", "Başvurular, onaylı vardiyalar, giriş–çıkış ve ödeme durumu");
  const tab = ctx.state.shiftTab || "upcoming";
  const rows = await api.get(`/workers/${ctx.user.id}/assignments`);
  const counts = Object.fromEntries(Object.entries(GROUPS).map(([k, [, st]]) => [k, rows.filter((r) => st.includes(r.status)).length]));
  const list = rows.filter((r) => GROUPS[tab][1].includes(r.status)).sort((a, b) => tab === "upcoming" ? d(a.start_at) - d(b.start_at) : 0);
  const demo = ctx.state.demo.enabled;
  ctx.el.innerHTML = `<div class="tabs">${Object.entries(GROUPS).map(([k, [t]]) => `<a href="#" data-tab="${k}" class="${k === tab ? "active" : ""}">${t} (${counts[k]})</a>`).join("")}</div>
    ${!list.length ? `<div class="card">${empty("Bu sekmede kayıt yok", tab === "upcoming" ? "İş Ara ekranından bir ilana başvurabilirsiniz." : "")}</div>` : `<div class="list">${list.map((r) => `
    <div class="card card-pad"><div class="spread" style="align-items:flex-start">
      <div class="row" style="align-items:flex-start;flex-wrap:nowrap;gap:14px">${dateBox(r.start_at)}<div>
        <h3 style="font-size:15.5px">${esc(r.title)} ${r.via_backup_offer ? '<span class="badge violet plain">Yedek atama</span>' : ""}</h3>
        <div class="small muted">${esc(r.business)} · ${esc(r.location)} · ${esc(range(r.start_at, r.end_at))}</div>
        <div class="row" style="margin-top:8px">${badge(r.status)}${r.check_in_at ? `<span class="small muted">Giriş ${fmtTime(r.check_in_at)}${r.check_out_at ? ` · Çıkış ${fmtTime(r.check_out_at)}` : ""}</span>` : ""}${r.flags.length ? flagBadges(r.flags) : ""}</div>
      </div></div>
      <div style="text-align:right">${r.worker_earning ? `<div class="money ok" style="font-size:17px">${tl(r.worker_earning)}</div><div class="small muted">${hours(r.approved_minutes)} · ${r.payment_status ? badge(r.payment_status) : ""}</div>` : `<div class="money">${tl(r.hourly_rate)}<span class="small muted">/sa</span></div>`}</div>
    </div>
    <div class="row end" style="margin-top:12px">${actions(r, demo)}</div></div>`).join("")}</div>`}`;
  ctx.el.querySelectorAll("[data-tab]").forEach((a) => a.addEventListener("click", (e) => { e.preventDefault(); ctx.state.shiftTab = a.dataset.tab; ctx.refresh(); }));
  ctx.el.querySelectorAll("[data-act]").forEach((b) => b.addEventListener("click", () => onAction(ctx, b, rows.find((r) => r.assignment_id === b.dataset.id))));
}

function actions(r, demo) {
  const b = (act, label, cls = "ghost") => `<button class="btn sm ${cls}" data-act="${act}" data-id="${r.assignment_id}">${label}</button>`;
  switch (r.status) {
    case "APPLIED": return b("withdraw", "Başvuruyu geri çek", "danger");
    case "ACCEPTED": return (demo ? b("demo-start", "⏱ Demo: başlangıca git") : "") + b("cancel", "İptal et", "danger") + b("checkin", `${icon("pin")} Giriş yap`, "");
    case "CHECKED_IN": return (demo ? b("demo-end", "⏱ Demo: bitişe git") : "") + b("checkout", `${icon("pin")} Çıkış yap`, "ok");
    case "COMPLETED": return `<span class="small muted" style="margin-right:auto">İşletmenin saat onayı bekleniyor</span>` + b("dispute", "İtiraz et");
    case "DISPUTED": return `<span class="small muted">Platform yöneticisi inceliyor</span>`;
    case "HOURS_APPROVED": case "PAYMENT_RECORDED":
      return b("earnings", "Ücret dökümü") + (r.rated ? `<span class="badge ok plain">Değerlendirildi</span>` : b("rate", `${icon("star")} İşletmeyi değerlendir`, ""));
    default: return "";
  }
}

async function onAction(ctx, btn, r) {
  const id = r.assignment_id;
  try {
    if (btn.dataset.act === "withdraw") { if (await confirmBox("Başvuruyu geri çek", "Bu başvuruyu geri çekmek istiyor musunuz?", "Geri çek", "danger")) { await api.post(`/applications/${id}/withdraw`); toast("Başvuru geri çekildi", "ok"); ctx.refresh(); } }
    if (btn.dataset.act === "cancel") { if (await confirmBox("Vardiyayı iptal et", "Onaylı vardiyanızı iptal ederseniz yerinize yedek çalışan aranır ve güvenilirlik puanınız etkilenebilir.", "İptal et", "danger")) { await api.post(`/assignments/${id}/cancel`); toast("Vardiya iptal edildi; yedek çalışan süreci başlatıldı", "ok"); ctx.refresh(); } }
    if (btn.dataset.act === "demo-start") await ctx.demoTo(isoLocal(new Date(d(r.start_at).getTime() - 10 * 60000)));
    if (btn.dataset.act === "demo-end") await ctx.demoTo(isoLocal(new Date(d(r.end_at).getTime() + 2 * 60000)));
    if (btn.dataset.act === "checkin" || btn.dataset.act === "checkout") attendanceModal(ctx, r, btn.dataset.act);
    if (btn.dataset.act === "earnings") earningsModal(id);
    if (btn.dataset.act === "rate") rateModal(ctx, r);
    if (btn.dataset.act === "dispute") disputeModal(ctx, id);
  } catch (e) { toastError(e); }
}

function attendanceModal(ctx, r, kind) {
  const center = { lat: r.lat, lng: r.lng };
  let point = null, accuracy = 10;
  const title = kind === "checkin" ? "Konumla giriş" : "Konumla çıkış";
  modal({
    title, wide: true,
    body: `<div id="map">${geoMap(center, r.radius_m, null)}</div>
      <div class="row" style="margin:12px 0">
        <button class="btn ghost sm" data-p="gps">${icon("pin")} Cihaz konumumu kullan</button>
        <button class="btn ghost sm" data-p="in">Demo: iş yerindeyim</button>
        <button class="btn ghost sm" data-p="out">Demo: 2 km uzaktayım</button>
      </div>
      <div class="notice info">${kind === "checkin" ? "Giriş, vardiyadan en erken 30 dk önce açılır. Sınır dışı veya düşük doğruluklu kayıtlar işletmenin manuel incelemesine düşer." : "Çıkış kaydı vardiyayı tamamlar; ücret, işletme saatleri onayladıktan sonra hesaplanır."}</div>`,
    footer: `<button class="btn ghost" data-close>Vazgeç</button><button class="btn ${kind === "checkin" ? "" : "ok"}" id="send" disabled>${kind === "checkin" ? "Girişi kaydet" : "Çıkışı kaydet"}</button>`,
    onMount: (m, close) => {
      const setPoint = (p, acc = 10) => { point = p; accuracy = acc; m.querySelector("#map").innerHTML = geoMap(center, r.radius_m, p); m.querySelector("#send").disabled = false; };
      m.querySelectorAll("[data-p]").forEach((b) => b.addEventListener("click", () => {
        if (b.dataset.p === "in") setPoint({ lat: center.lat + 0.0004, lng: center.lng + 0.0002 }, 8);
        if (b.dataset.p === "out") setPoint({ lat: center.lat + 0.018, lng: center.lng }, 12);
        if (b.dataset.p === "gps") {
          if (!navigator.geolocation) return toast("Tarayıcı konum desteği yok", "bad");
          navigator.geolocation.getCurrentPosition((pos) => setPoint({ lat: pos.coords.latitude, lng: pos.coords.longitude }, pos.coords.accuracy), () => toast("Konum izni verilmedi", "bad"), { enableHighAccuracy: true, timeout: 8000 });
        }
      }));
      m.querySelector("#send").addEventListener("click", async (e) => {
        try {
          const a = await busy(e.target, () => api.post(`/assignments/${r.assignment_id}/${kind === "checkin" ? "check-in" : "check-out"}`, { lat: point.lat, lng: point.lng, accuracy_m: accuracy }));
          close();
          const flags = a.attendance.flags;
          toast(kind === "checkin" ? "Giriş kaydedildi. İyi çalışmalar!" : "Çıkış kaydedildi. Saat onayı için işletmeye bildirim gitti.", flags.length ? "" : "ok", flags.length ? ["İşletmenin manuel incelemesine düşecek uyarılar: " + flags.map(flagLabel).join(", ")] : []);
          ctx.refresh();
        } catch { /* busy */ }
      });
    },
  });
}

export async function earningsModal(id) {
  const e = await api.get(`/assignments/${id}/earnings`);
  modal({
    title: "Ücret dökümü",
    body: `${e.line_items.length ? e.line_items.map((i) => `<div class="kv"><span>${esc(i.description)}</span><b class="money">${tl(i.amount)}</b></div>`).join("") : '<p class="muted">Henüz hesaplanmadı.</p>'}
      ${e.worker_earning ? `<div class="kv"><span><b>Çalışan kazancı</b></span><b class="money ok">${tl(e.worker_earning)}</b></div>` : ""}
      ${e.platform_fee ? `<div class="kv"><span>Platform hizmet bedeli</span><b class="money">${tl(e.platform_fee)}</b></div><div class="kv"><span><b>İşletme toplam maliyeti</b></span><b class="money">${tl(e.business_total)}</b></div>` : ""}
      ${e.rule_version ? `<p class="small muted" style="margin:10px 0 0">Ücret kuralı sürümü: ${esc(e.rule_version)} · Strategy: normal / gece / hafta sonu / hizmet bedeli</p>` : ""}`,
    footer: `<button class="btn" data-close>Kapat</button>`,
  });
}

export function starInputs(criteria) {
  return criteria.map(([k, label]) => `<div class="spread" style="padding:6px 0"><span>${label}</span><span class="star-input" data-k="${k}">${[1, 2, 3, 4, 5].map((n) => `<button type="button" data-v="${n}" class="${n <= 5 ? "on" : ""}" aria-label="${n} yıldız">★</button>`).join("")}</span></div>`).join("");
}
export function wireStars(m) {
  const val = {};
  m.querySelectorAll(".star-input").forEach((g) => {
    val[g.dataset.k] = 5;
    g.querySelectorAll("button").forEach((b) => b.addEventListener("click", () => {
      val[g.dataset.k] = Number(b.dataset.v);
      g.querySelectorAll("button").forEach((x) => x.classList.toggle("on", Number(x.dataset.v) <= Number(b.dataset.v)));
    }));
  });
  return val;
}

function rateModal(ctx, r) {
  modal({
    title: `${r.business} – değerlendirme`,
    body: starInputs([["calisma_kosullari", "Çalışma koşulları"], ["ilan_dogrulugu", "İlan doğruluğu"], ["iletisim", "İletişim"]]) +
      `<div class="field" style="margin-top:10px"><label>Yorum (isteğe bağlı)</label><textarea class="input" id="cm" maxlength="500"></textarea></div>`,
    footer: `<button class="btn ghost" data-close>Vazgeç</button><button class="btn" id="send">Gönder</button>`,
    onMount: (m, close) => {
      const val = wireStars(m);
      m.querySelector("#send").addEventListener("click", async (e) => {
        try { await busy(e.target, () => api.post(`/assignments/${r.assignment_id}/ratings`, { criteria: val, comment: m.querySelector("#cm").value })); close(); toast("Değerlendirmeniz kaydedildi", "ok"); ctx.refresh(); } catch { /* busy */ }
      });
    },
  });
}

function disputeModal(ctx, id) {
  modal({
    title: "Çalışma süresine itiraz",
    body: `<div class="field"><label>Açıklama</label><textarea class="input" id="note" placeholder="Örn. çıkışım sistem hatası nedeniyle geç kaydedildi"></textarea></div>`,
    footer: `<button class="btn ghost" data-close>Vazgeç</button><button class="btn warn" id="send">İtiraz et</button>`,
    onMount: (m, close) => m.querySelector("#send").addEventListener("click", async (e) => {
      try { await busy(e.target, () => api.post(`/assignments/${id}/dispute`, { note: m.querySelector("#note").value })); close(); toast("İtirazınız platform yöneticisine iletildi", "ok"); ctx.refresh(); } catch { /* busy */ }
    }),
  });
}

// ------------------------------------------------------------------ Kazançlarım
export async function earnings(ctx) {
  ctx.setTitle("Kazançlarım", "Günlük kazanç, onay bekleyen saatler ve ödeme geçmişi");
  const [e, rows] = await Promise.all([api.get(`/workers/${ctx.user.id}/earnings`), api.get(`/workers/${ctx.user.id}/assignments`)]);
  const now = new Date(ctx.state.demo.now || Date.now());
  const days = [...Array(14)].map((_, i) => { const x = new Date(now); x.setDate(x.getDate() - 13 + i); return x; });
  const month = Object.entries(e.daily_earnings).filter(([k]) => k.slice(0, 7) === isoDate(now).slice(0, 7)).reduce((a, [, v]) => a + Number(v), 0);
  const worked = rows.filter((r) => r.approved_minutes).reduce((a, r) => a + r.approved_minutes, 0);
  ctx.el.innerHTML = `<div class="kpis">
      <div class="kpi accent"><small>Toplam ödenen</small><b>${tl(e.total_paid)}</b><em>${e.payments.filter((p) => p.status === "PAID").length} ödeme</em></div>
      <div class="kpi"><small>Bu ay kazanılan</small><b>${tl(month)}</b><em>${now.toLocaleDateString("tr-TR", { month: "long" })}</em></div>
      <div class="kpi"><small>Onay bekleyen</small><b>${num(e.pending_approval_hours, 1)} sa</b><em>işletme onayı sonrası ödenir</em></div>
      <div class="kpi"><small>Onaylı çalışma</small><b>${num(worked / 60, 1)} sa</b><em>tüm zamanlar</em></div></div>
    <div class="grid g-main">
      <div class="card"><div class="card-h"><h3>Son 14 gün</h3><span class="small muted">Günlük kazanç (TL)</span></div>
        <div class="card-b">${barChart(days.map((x) => ({ label: x.toLocaleDateString("tr-TR", { day: "2-digit", month: "2-digit" }), value: Number(e.daily_earnings[isoDate(x)] || 0) })))}</div></div>
      <div class="card"><div class="card-h"><h3>Nasıl hesaplanır?</h3></div><div class="card-b small">
        <div class="kv"><span>Temel ücret</span><span>onaylı saat × saatlik ücret</span></div>
        <div class="kv"><span>Gece farkı</span><span>22:00–06:00, %25</span></div>
        <div class="kv"><span>Hafta sonu farkı</span><span>Cumartesi–Pazar, %50</span></div>
        <div class="kv"><span>Mola</span><span>ücretsiz, orantılı düşülür</span></div>
        <p class="muted" style="margin:10px 0 0">Ücret, konum kaydına değil işletmenin onayladığı süreye göre hesaplanır.</p></div></div>
    </div>
    <div class="card" style="margin-top:16px"><div class="card-h"><h3>Ödeme geçmişi</h3></div>
      ${e.payments.length ? `<div class="table-wrap"><table class="t"><thead><tr><th>Tarih</th><th>Referans</th><th>Tutar</th><th>Durum</th></tr></thead><tbody>
      ${e.payments.map((p) => `<tr><td>${fmtDate(p.date)}</td><td class="mono">${esc(p.reference)}</td><td class="money">${tl(p.amount)}</td><td>${badge(p.status)}</td></tr>`).join("")}</tbody></table></div>` : empty("Henüz ödeme kaydı yok")}
    </div>`;
}

// ------------------------------------------------------------------ Yedek teklifler
export async function offers(ctx) {
  ctx.setTitle("Yedek Teklifler", "Boşalan kontenjanlar için size özel, süreli acil vardiya teklifleri");
  const list = await api.get("/backup-offers");
  const shifts = await Promise.all(list.map((o) => api.get(`/shifts/${o.shift_id}`)));
  const now = new Date(ctx.state.demo.now || Date.now());
  ctx.el.innerHTML = list.length ? `<div class="list">${list.map((o, i) => {
    const s = shifts[i]; const left = Math.max(0, Math.round((d(o.expires_at) - now) / 60000));
    return `<div class="card card-pad" style="border:2px solid #f2c27c;background:#fffaf2"><div class="spread">
      <div><div class="row"><span class="badge warn">${icon("bolt").replace("<svg", '<svg style="width:12px;height:12px"')} Acil teklif</span><span class="small muted">Son yanıt ${fmtTime(o.expires_at)} · ${left} dk kaldı</span></div>
        <h3 style="margin:8px 0 2px">${esc(s.title)}</h3><div class="small muted">${esc(s.business)} · ${esc(s.location_name)} · ${esc(range(s.start_at, s.end_at))}</div></div>
      <div style="text-align:right"><div class="money ok" style="font-size:18px">${tl(s.hourly_rate)}<span class="small muted">/sa</span></div><div class="small muted">Tahmini ${tl(s.estimated_earning)}</div></div></div>
      <div class="row end" style="margin-top:12px"><button class="btn danger sm" data-dec="${o.id}">Reddet</button><button class="btn ok" data-acc="${o.id}">Kabul et</button></div></div>`;
  }).join("")}</div>` : `<div class="card">${empty("Bekleyen teklif yok", "Bir çalışan gelmediğinde becerinize uyan acil vardiyalar burada görünür.", "bolt")}</div>`;
  ctx.el.querySelectorAll("[data-acc]").forEach((b) => b.addEventListener("click", async () => {
    try { await busy(b, () => api.post(`/backup-offers/${b.dataset.acc}/accept`)); toast("Vardiya size atandı! Vardiyalarım ekranından giriş yapabilirsiniz.", "ok"); location.hash = "#/w/shifts"; } catch { ctx.refresh(); }
  }));
  ctx.el.querySelectorAll("[data-dec]").forEach((b) => b.addEventListener("click", async () => {
    try { await busy(b, () => api.post(`/backup-offers/${b.dataset.dec}/decline`)); toast("Teklif reddedildi"); ctx.refresh(); } catch { /* busy */ }
  }));
}

// ------------------------------------------------------------------ Bildirimler (tüm roller)
const NTYPE = { YENI_ILAN: "Yeni ilan", BASVURU: "Başvuru", BASVURU_SONUCU: "Başvuru sonucu", HATIRLATMA: "Hatırlatma", DEGISIKLIK: "Değişiklik", GIRIS_CIKIS: "Giriş–çıkış", SAAT_ONAYI: "Saat onayı", ODEME: "Ödeme", YEDEK_TEKLIF: "Yedek teklif", BELGE: "Belge", UYUSMAZLIK: "Uyuşmazlık" };
export async function notifications(ctx) {
  ctx.setTitle("Bildirimler", "Olay güdümlü bildirimler (Observer)");
  const list = await api.get("/notifications");
  const unread = list.filter((n) => !n.read);
  if (unread.length) ctx.actions(`<button class="btn ghost" id="all">${icon("check")} Tümünü okundu işaretle</button>`).querySelector("#all").addEventListener("click", async () => {
    await Promise.all(unread.map((n) => api.post(`/notifications/${n.id}/read`))); ctx.refresh();
  });
  ctx.el.innerHTML = list.length ? `<div class="card">${list.map((n) => `
    <div class="spread" style="padding:13px 20px;border-bottom:1px solid var(--line-2);${n.read ? "" : "background:#f6f9ff"}" data-id="${n.id}">
      <div class="row" style="flex-wrap:nowrap;gap:12px"><span class="badge ${n.read ? "gray" : ""} plain">${esc(NTYPE[n.type] || n.type)}</span><span>${n.read ? "" : "<b>"}${esc(n.message)}${n.read ? "" : "</b>"}</span></div>
      <span class="small muted" style="white-space:nowrap">${fmtDT(n.created_at)}</span></div>`).join("")}</div>` : `<div class="card">${empty("Bildirim yok", "", "bell")}</div>`;
  ctx.el.querySelectorAll("[data-id]").forEach((row) => row.addEventListener("click", async () => {
    const n = list.find((x) => x.id === row.dataset.id); if (n && !n.read) { await api.post(`/notifications/${n.id}/read`); ctx.refresh(); }
  }));
}

// ------------------------------------------------------------------ Belgelerim
export async function documents(ctx) {
  ctx.setTitle("Belgelerim", "Onaylı ve geçerli belgeler başvuru uygunluğunda kullanılır");
  const list = await api.get("/documents");
  ctx.el.innerHTML = `<div class="grid g-main">
    <div class="card"><div class="card-h"><h3>Yüklenen belgeler</h3></div>
      ${list.length ? `<div class="table-wrap"><table class="t"><thead><tr><th>Belge türü</th><th>Geçerlilik</th><th>Durum</th><th>Not</th></tr></thead><tbody>
      ${list.map((x) => `<tr><td><b>${esc(x.doc_type)}</b></td><td>${x.expires_at ? fmtDate(x.expires_at) : "Süresiz"}</td><td>${badge(x.status)}</td><td class="small muted">${esc(x.review_note || "")}</td></tr>`).join("")}</tbody></table></div>` : empty("Henüz belge yok", "Kimlik ve sektör belgelerinizi yükleyin.", "doc")}</div>
    <div class="card"><div class="card-h"><h3>Belge yükle</h3></div><div class="card-b"><form id="up">
      <div class="field"><label>Belge türü</label><select class="input" name="doc_type"><option value="KIMLIK">Kimlik</option><option value="HIJYEN_BELGESI">Hijyen belgesi</option><option value="FORKLIFT_EHLIYETI">Forklift ehliyeti</option><option value="ILK_YARDIM">İlk yardım sertifikası</option><option value="SAGLIK_RAPORU">Sağlık raporu</option></select></div>
      <div class="field"><label>Dosya</label><input class="input" type="file" name="file" accept=".pdf,.jpg,.jpeg,.png" required><span class="hint">PDF / JPG / PNG</span></div>
      <div class="field"><label>Geçerlilik bitişi</label><input class="input" type="date" name="expires_at"><span class="hint">Süresiz belgeler için boş bırakın</span></div>
      <button class="btn block">Yükle ve onaya gönder</button></form>
      <p class="small muted" style="margin:10px 0 0">Belgeler platform yöneticisi onayından sonra geçerli sayılır. Süresi yaklaşan belgeler için bildirim alırsınız.</p></div></div></div>`;
  ctx.el.querySelector("#up").addEventListener("submit", async (e) => {
    e.preventDefault(); const f = formData(e.target);
    try { await busy(e.target.querySelector("button"), () => api.post("/documents", { doc_type: f.doc_type, file_ref: `upload://${f.file?.name || "belge"}`, expires_at: f.expires_at || null })); toast("Belge yüklendi, onay bekliyor", "ok"); ctx.refresh(); } catch { /* busy */ }
  });
}

// ------------------------------------------------------------------ Profil
export async function profile(ctx) {
  const me = await api.me(); const p = me.profile;
  ctx.setTitle("Profilim", me.email);
  const [ratings, history] = await Promise.all([api.get(`/ratings/${me.id}`), api.get(`/workers/${me.id}/history`)]);
  const DAYS = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"];
  ctx.actions(`<button class="btn" id="edit-profile">${icon("user")} Profili düzenle</button>`)
    .querySelector("#edit-profile").addEventListener("click", () => editProfile(me, p, ctx));
  ctx.el.innerHTML = `<div class="grid g-main"><div class="grid" style="align-content:start">
    <div class="card card-pad"><div class="row" style="gap:16px"><div class="avatar" style="width:56px;height:56px;font-size:19px">${esc(me.full_name.split(" ").map((x) => x[0]).join(""))}</div>
      <div><h3>${esc(me.full_name)}</h3><div class="muted small">${esc(p.city)} · ${p.experience_years} yıl deneyim</div><div>${stars(p.rating_count ? p.rating_sum / p.rating_count : 0)} <span class="small muted">(${p.rating_count} değerlendirme)</span></div></div></div>
      <div class="kpis" style="margin:16px 0 0"><div class="kpi"><small>Tamamlanan</small><b>${p.completed_shifts}</b></div><div class="kpi"><small>Gelmeme</small><b>${p.no_show_count}</b></div><div class="kpi"><small>Güvenilirlik</small><b>%${num((p.completed_shifts + p.no_show_count) ? (100 * p.completed_shifts) / (p.completed_shifts + p.no_show_count) : 100)}</b></div></div></div>
    <div class="card"><div class="card-h"><h3>Beceriler ve tercihler</h3></div><div class="card-b">
      <div class="kv"><span>Beceriler</span><span>${p.skills.map((s) => `<span class="chip">${esc(s)}</span>`).join("") || "—"}</span></div>
      <div class="kv"><span>Azami yolculuk</span><b>${num(p.max_travel_km)} km</b></div>
      <div class="kv"><span>Müsaitlik</span><span>${p.availability.length ? p.availability.map((a) => `<span class="chip">${DAYS[a.weekday]} ${a.start.slice(0, 5)}–${a.end.slice(0, 5)}</span>`).join("") : "Her zaman müsait"}</span></div></div></div>
    <div class="card"><div class="card-h"><h3>Geçmiş işler</h3></div><div class="table-wrap"><table class="t"><tbody>${history.slice(0, 8).map((h) => `<tr><td>${esc(h.shift)}</td><td>${fmtDate(h.date)}</td><td>${badge(h.status)}</td></tr>`).join("") || `<tr><td>${empty("Kayıt yok")}</td></tr>`}</tbody></table></div></div>
  </div>
  <div class="card" style="align-self:start"><div class="card-h"><h3>Hakkımdaki değerlendirmeler</h3></div><div class="card-b">${ratings.length ? ratings.map((r) => `<div style="padding:8px 0;border-bottom:1px dashed var(--line)"><div class="spread">${stars(r.stars)}<span class="small muted">${fmtDate(r.created_at)}</span></div>${r.comment ? `<p class="small" style="margin:4px 0 0">“${esc(r.comment)}”</p>` : ""}</div>`).join("") : empty("Henüz değerlendirme yok", "", "star")}</div></div></div>`;
}

// FR-02: profil, beceri, müsaitlik ve mesafe tercihlerini güncelleme
function editProfile(me, p, ctx) {
  const DAYS = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"];
  const days = new Set(p.availability.map((a) => a.weekday));
  const first = p.availability[0];
  modal({
    title: "Profili düzenle", wide: true,
    body: `<form id="pf" class="form-grid">
      <div class="field"><label>İl</label><input class="input" name="city" value="${esc(p.city)}" required></div>
      <div class="field"><label>İlçe</label><input class="input" name="district" value="${esc(p.district)}"></div>
      <div class="field"><label>Deneyim (yıl)</label><input class="input" type="number" name="experience_years" min="0" max="60" value="${p.experience_years}"></div>
      <div class="field"><label>Azami yolculuk (km)</label><input class="input" type="number" name="max_travel_km" min="1" max="200" step="1" value="${num(p.max_travel_km)}"></div>
      <div class="field full"><label>Beceriler</label><div class="checks">${SKILLS.map(([k, v]) => `<label><input type="checkbox" name="skills" value="${k}" ${p.skills.includes(k) ? "checked" : ""}>${v}</label>`).join("")}</div></div>
      <div class="field full"><label>Müsait günler <span class="hint">(hiçbiri seçilmezse her zaman müsait sayılırsınız)</span></label>
        <div class="checks">${DAYS.map((dn, i) => `<label><input type="checkbox" name="days" value="${i}" ${days.has(i) ? "checked" : ""}>${dn}</label>`).join("")}</div></div>
      <div class="field"><label>Başlangıç saati</label><input class="input" type="time" name="start" value="${first ? first.start.slice(0, 5) : "08:00"}"></div>
      <div class="field"><label>Bitiş saati <span class="hint">(başlangıçtan küçükse gece yarısını geçer)</span></label><input class="input" type="time" name="end" value="${first ? first.end.slice(0, 5) : "23:00"}"></div>
    </form>`,
    footer: `<button class="btn ghost" data-close>Vazgeç</button><button class="btn" id="pf-save">Kaydet</button>`,
    onMount: (m, close) => m.querySelector("#pf-save").addEventListener("click", async (e) => {
      const form = m.querySelector("#pf");
      if (!form.reportValidity()) return;
      const f = formData(form);
      const dayList = [].concat(f.days || []).map(Number);
      const body = {
        city: f.city, district: f.district, experience_years: Number(f.experience_years),
        max_travel_km: Number(f.max_travel_km), skills: [].concat(f.skills || []),
        availability: dayList.map((w) => ({ weekday: w, start: `${f.start}:00`, end: `${f.end}:00` })),
      };
      try {
        await busy(e.target, () => api.patch(`/workers/${me.id}/profile`, body));
        close(); toast("Profil güncellendi", "ok"); ctx.refresh();
      } catch (err) { toastError(err); }
    }),
  });
}
