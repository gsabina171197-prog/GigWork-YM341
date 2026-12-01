// İşletme ekranları: genel bakış, vardiya ilanları, aday yönetimi, saat onayı, raporlar, konumlar.
import { api } from "../api.js";
import {
  esc, icon, tl, num, pct, fmtDate, fmtTime, fmtDT, range, hours, badge, flagBadges, stars, empty, loading,
  toast, toastError, modal, confirmBox, busy, formData, barChart, isoDate, d, geoMap,
} from "../ui.js";
import { earningsModal, starInputs, wireStars } from "./worker.js";

const OCCUPYING = ["ACCEPTED", "CHECKED_IN", "COMPLETED", "DISPUTED", "HOURS_APPROVED", "PAYMENT_RECORDED"];
const SKILLS = ["karsilama", "iletisim", "ingilizce", "paketleme", "sayim", "forklift", "kasa", "servis"];
const DOCS = ["KIMLIK", "HIJYEN_BELGESI", "FORKLIFT_EHLIYETI", "ILK_YARDIM", "SAGLIK_RAPORU"];
const now = (ctx) => new Date(ctx.state.demo.now || Date.now());
const pendingNotice = (ctx) => ctx.user.business?.status === "PENDING_REVIEW" ? `<div class="notice warn" style="margin-bottom:16px">İşletme hesabınız platform yöneticisinin onayını bekliyor. Onaydan sonra vardiya ilanı açabilirsiniz.</div>` : "";

async function shiftsWithFill(bid) {
  const shifts = await api.get(`/businesses/${bid}/shifts`);
  const apps = await Promise.all(shifts.map((s) => api.get(`/shifts/${s.id}/applications`)));
  return shifts.map((s, i) => ({ ...s, applicants: apps[i], filled: apps[i].filter((a) => OCCUPYING.includes(a.status)).length, waiting: apps[i].filter((a) => a.status === "APPLIED").length }));
}

// ------------------------------------------------------------------ Genel bakış
export async function overview(ctx) {
  const bid = ctx.user.business_id; const t = now(ctx);
  ctx.setTitle(ctx.user.business?.name || "Genel Bakış", "Son 30 günün özeti ve yaklaşan vardiyalar");
  ctx.actions(`<a class="btn" href="#/b/shifts?new=1">${icon("plus")} Yeni vardiya ilanı</a>`);
  const start = new Date(t); start.setDate(start.getDate() - 30);
  const end = new Date(t);
  const chartStart = new Date(t); chartStart.setDate(chartStart.getDate() - 13);
  const [rep, fees, shifts, pending] = await Promise.all([
    api.get(`/businesses/${bid}/reports`, { start: isoDate(start), end: isoDate(end) }),
    api.get(`/businesses/${bid}/service-fees`, { start: isoDate(chartStart), end: isoDate(t) }),
    shiftsWithFill(bid), api.get(`/businesses/${bid}/pending-approvals`),
  ]);
  const upcoming = shifts.filter((s) => ["DRAFT", "OPEN", "FULL", "IN_PROGRESS"].includes(s.status)).sort((a, b) => d(a.start_at) - d(b.start_at));
  ctx.el.innerHTML = pendingNotice(ctx) + `<div class="kpis">
      <div class="kpi accent"><small>Personel + hizmet bedeli</small><b>${tl(rep.total_cost)}</b><em>hizmet bedeli ${tl(rep.service_fee)}</em></div>
      <div class="kpi"><small>Karşılanma oranı</small><b>${pct(rep.fill_rate)}</b><em>doldurulan / açılan kontenjan</em></div>
      <div class="kpi"><small>Onaylı saat</small><b>${num(rep.approved_hours, 1)}</b><em>${rep.shifts.completed} tamamlanan vardiya</em></div>
      <div class="kpi"><small>Gelmeme</small><b>${rep.no_show}</b><em>${rep.backup_fills} yedekle dolduruldu</em></div>
      <div class="kpi"><small>İşletme puanı</small><b>${rep.business_rating ? "★ " + num(rep.business_rating, 1) : "—"}</b><em>çalışan değerlendirmeleri</em></div></div>
    ${pending.length ? `<div class="notice warn" style="margin-bottom:16px">${icon("clock").replace("<svg", '<svg style="width:18px;height:18px;flex:none"')}<div><b>${pending.length} çalışma kaydı saat onayınızı bekliyor.</b> Ücret ve ödeme kaydı onaydan sonra oluşur. <a href="#/b/approvals">Onaylara git →</a></div></div>` : ""}
    <div class="grid g-main">
      <div class="card"><div class="card-h"><h3>Yaklaşan vardiyalar</h3><a class="small" href="#/b/shifts">Tümü →</a></div>
        ${upcoming.length ? `<div class="table-wrap"><table class="t"><thead><tr><th>İlan</th><th>Tarih / saat</th><th>Kontenjan</th><th>Durum</th><th></th></tr></thead><tbody>
        ${upcoming.slice(0, 6).map((s) => `<tr><td><b>${esc(s.title)}</b></td><td>${esc(range(s.start_at, s.end_at))}</td>
          <td><div style="min-width:90px"><div class="small">${s.filled} / ${s.headcount}</div><div class="progress"><i style="width:${(100 * s.filled) / s.headcount}%"></i></div></div></td>
          <td>${badge(s.status)}</td><td class="actions"><a class="btn sm ${s.waiting ? "" : "ghost"}" href="#/b/shift/${s.id}">${s.waiting ? `Başvurular (${s.waiting})` : "Yönet"}</a></td></tr>`).join("")}</tbody></table></div>` : empty("Yaklaşan vardiya yok", "Yeni bir ilan oluşturun.", "calendar")}</div>
      <div class="card"><div class="card-h"><h3>Günlük personel maliyeti</h3><span class="small muted">son 14 gün</span></div>
        <div class="card-b">${barChart(Object.entries(fees).map(([k, v]) => ({ label: k.slice(8, 10) + "." + k.slice(5, 7), value: Number(v.total) })))}
        <div class="spread small muted" style="margin-top:8px"><span>Personel: ${tl(rep.labor_cost)}</span><span>Hizmet bedeli: ${tl(rep.service_fee)}</span></div></div></div>
    </div>
    <div class="card" style="margin-top:16px"><div class="card-h"><h3>En iyi çalışanlar</h3></div>
      ${rep.top_workers.length ? `<div class="table-wrap"><table class="t"><thead><tr><th>Çalışan</th><th>Vardiya</th><th>Puan</th></tr></thead><tbody>${rep.top_workers.map((w) => `<tr><td>${esc(w.worker)}</td><td>${w.shifts}</td><td>${stars(w.rating)}</td></tr>`).join("")}</tbody></table></div>` : empty("Henüz tamamlanan vardiya yok")}</div>`;
}

// ------------------------------------------------------------------ Vardiya ilanları
export async function shifts(ctx) {
  const bid = ctx.user.business_id;
  ctx.setTitle("Vardiya İlanları", "İlan oluşturun, yayımlayın ve başvuruları yönetin");
  ctx.actions(`<button class="btn" id="new">${icon("plus")} Yeni ilan</button>`).querySelector("#new").addEventListener("click", () => shiftForm(ctx));
  const list = (await shiftsWithFill(bid)).sort((a, b) => d(b.start_at) - d(a.start_at));
  const filter = ctx.state.shiftFilter || "active";
  const view = list.filter((s) => filter === "all" || (filter === "active" ? ["DRAFT", "OPEN", "FULL", "IN_PROGRESS"].includes(s.status) : ["COMPLETED", "CANCELLED"].includes(s.status)));
  ctx.el.innerHTML = pendingNotice(ctx) + `<div class="tabs">${[["active", "Aktif"], ["done", "Tamamlanan / iptal"], ["all", "Tümü"]].map(([k, t]) => `<a href="#" data-f="${k}" class="${k === filter ? "active" : ""}">${t}</a>`).join("")}</div>
    <div class="card">${view.length ? `<div class="table-wrap"><table class="t"><thead><tr><th>İlan</th><th>Tarih / saat</th><th>Ücret</th><th>Kontenjan</th><th>Bekleyen</th><th>Durum</th><th></th></tr></thead><tbody>
    ${view.map((s) => `<tr><td><b>${esc(s.title)}</b><div class="small muted">${esc(s.category)} · ${esc(locName(ctx, s.location_id))}</div></td><td>${esc(range(s.start_at, s.end_at))}</td><td>${tl(s.hourly_rate)}</td>
      <td>${s.filled} / ${s.headcount}</td><td>${s.waiting ? `<span class="badge">${s.waiting} başvuru</span>` : "—"}</td><td>${badge(s.status)}</td>
      <td class="actions">${s.status === "DRAFT" ? `<button class="btn sm ok" data-pub="${s.id}">Yayımla</button> ` : ""}${["DRAFT", "OPEN", "FULL"].includes(s.status) ? `<button class="btn sm danger" data-can="${s.id}">İptal</button> ` : ""}<a class="btn sm ghost" href="#/b/shift/${s.id}">Yönet</a></td></tr>`).join("")}
    </tbody></table></div>` : empty("Bu sekmede ilan yok", "", "calendar")}</div>`;
  ctx.el.querySelectorAll("[data-f]").forEach((a) => a.addEventListener("click", (e) => { e.preventDefault(); ctx.state.shiftFilter = a.dataset.f; ctx.refresh(); }));
  ctx.el.querySelectorAll("[data-pub]").forEach((b) => b.addEventListener("click", async () => { try { await busy(b, () => api.post(`/shifts/${b.dataset.pub}/publish`)); toast("İlan yayımlandı; uygun çalışanlara bildirim gönderildi", "ok"); ctx.refresh(); } catch { /* busy */ } }));
  ctx.el.querySelectorAll("[data-can]").forEach((b) => b.addEventListener("click", async () => {
    if (!(await confirmBox("İlanı iptal et", "Başvurular reddedilecek, onaylı çalışanlara bildirim gidecek.", "İptal et", "danger"))) return;
    try { await api.post(`/shifts/${b.dataset.can}/cancel`); toast("İlan iptal edildi", "ok"); ctx.refresh(); } catch (e) { toastError(e); }
  }));
  if (location.hash.includes("new=1")) { history.replaceState(null, "", "#/b/shifts"); shiftForm(ctx); }
}
const locName = (ctx, id) => ctx.user.business?.locations?.[id]?.name || "";

function shiftForm(ctx) {
  const locs = Object.values(ctx.user.business?.locations || {});
  const t = now(ctx); const tomorrow = new Date(t); tomorrow.setDate(tomorrow.getDate() + 1);
  modal({
    title: "Yeni vardiya ilanı", wide: true,
    body: `<form id="sf"><div class="form-grid">
      <div class="field full"><label>Başlık</label><input class="input" name="title" required minlength="3" placeholder="Örn. Fuar görevlisi"></div>
      <div class="field"><label>Kategori</label><select class="input" name="category"><option>etkinlik</option><option>depo</option><option>perakende</option><option>lojistik</option></select></div>
      <div class="field"><label>Çalışma konumu</label><select class="input" name="location_id" required>${locs.map((l) => `<option value="${l.id}">${esc(l.name)} (${esc(l.district)})</option>`).join("")}</select>${locs.length ? "" : '<span class="hint">Önce Konumlar ekranından konum ekleyin.</span>'}</div>
      <div class="field full"><label>Açıklama</label><textarea class="input" name="description" placeholder="Görev tanımı, kıyafet, buluşma noktası…"></textarea></div>
      <div class="field"><label>Tarih</label><input class="input" type="date" name="day" value="${isoDate(tomorrow)}" required></div>
      <div class="field"><label>Saat aralığı</label><div class="row" style="flex-wrap:nowrap"><input class="input" type="time" name="start" value="09:00" required><span>–</span><input class="input" type="time" name="end" value="17:00" required></div><span class="hint">Bitiş başlangıçtan önceyse ertesi gün sayılır (gece vardiyası)</span></div>
      <div class="field"><label>Personel sayısı</label><input class="input" type="number" name="headcount" min="1" value="3" required></div>
      <div class="field"><label>Saatlik ücret (TL)</label><input class="input" type="number" name="hourly_rate" min="1" step="5" value="250" required></div>
      <div class="field"><label>Mola (dk, ücretsiz)</label><input class="input" type="number" name="break_minutes" min="0" value="30"></div>
      <div class="field"><label>Son başvuru (isteğe bağlı)</label><input class="input" type="datetime-local" name="application_deadline"></div>
      <div class="field full"><label>Gerekli beceriler</label><div class="checks">${SKILLS.map((s) => `<label><input type="checkbox" name="required_skills" value="${s}">${s}</label>`).join("")}</div></div>
      <div class="field full"><label>Gerekli belgeler</label><div class="checks">${DOCS.map((s) => `<label><input type="checkbox" name="required_documents" value="${s}" ${s === "KIMLIK" ? "checked" : ""}>${s}</label>`).join("")}</div></div>
      <div class="field full"><div class="notice info" id="est">Tahmini maliyet hesaplanıyor…</div></div>
    </div></form>`,
    footer: `<button class="btn ghost" data-close>Vazgeç</button><button class="btn ghost" id="draft">Taslak kaydet</button><button class="btn" id="pub">Yayımla</button>`,
    onMount: (m, close) => {
      const form = m.querySelector("#sf");
      const build = () => {
        const f = formData(form);
        const start = new Date(`${f.day}T${f.start}`); let end = new Date(`${f.day}T${f.end}`);
        if (end <= start) end = new Date(end.getTime() + 86400000);
        return { f, start, end };
      };
      const est = () => {
        const { f, start, end } = build(); const minutes = (end - start) / 60000 - Number(f.break_minutes || 0);
        const n = Number(f.headcount || 0), rate = Number(f.hourly_rate || 0);
        m.querySelector("#est").innerHTML = minutes > 0 ? `Kişi başı ${num(minutes / 60, 2)} ücretli saat · temel personel maliyeti ≈ <b>${tl((minutes / 60) * rate * n)}</b> + hizmet bedeli ≈ <b>${tl((minutes / 60) * 20 * n)}</b> (gece/hafta sonu farkı onay sonrası ayrıca hesaplanır)` : "Saatleri kontrol edin.";
      };
      form.addEventListener("input", est); est();
      const submit = async (btn, publish) => {
        if (!form.reportValidity()) return;
        const { f, start, end } = build();
        const p = (x) => x.toISOString ? `${isoDate(x)}T${String(x.getHours()).padStart(2, "0")}:${String(x.getMinutes()).padStart(2, "0")}:00` : x;
        const body = { title: f.title, category: f.category, location_id: f.location_id, description: f.description || "", start_at: p(start), end_at: p(end),
          headcount: Number(f.headcount), hourly_rate: Number(f.hourly_rate), break_minutes: Number(f.break_minutes || 0),
          required_skills: [].concat(f.required_skills || []), required_documents: [].concat(f.required_documents || []),
          application_deadline: f.application_deadline ? f.application_deadline + ":00" : null, publish };
        try { await busy(btn, () => api.post(`/businesses/${ctx.user.business_id}/shifts`, body)); close(); toast(publish ? "İlan yayımlandı" : "Taslak kaydedildi", "ok"); location.hash = "#/b/shifts"; ctx.refresh(); } catch { /* busy */ }
      };
      m.querySelector("#pub").addEventListener("click", (e) => submit(e.target, true));
      m.querySelector("#draft").addEventListener("click", (e) => submit(e.target, false));
    },
  });
}

// ------------------------------------------------------------------ Tek ilan yönetimi
export async function shiftManage(ctx) {
  const [s, apps] = await Promise.all([api.get(`/shifts/${ctx.params.id}`), api.get(`/shifts/${ctx.params.id}/applications`)]);
  ctx.setTitle(s.title, `${s.location_name} · ${range(s.start_at, s.end_at)}`);
  ctx.actions(`<a class="btn ghost" href="#/b/shifts">← İlanlar</a>`);
  const filled = apps.filter((a) => OCCUPYING.includes(a.status)).length;
  const t = now(ctx); const started = d(s.start_at) <= t;
  ctx.el.innerHTML = `<div class="kpis">
      <div class="kpi"><small>Durum</small><b style="font-size:16px;margin-top:8px">${badge(s.status)}</b></div>
      <div class="kpi"><small>Kontenjan</small><b>${filled} / ${s.headcount}</b><div class="progress" style="margin-top:6px"><i style="width:${(100 * filled) / s.headcount}%"></i></div></div>
      <div class="kpi"><small>Bekleyen başvuru</small><b>${apps.filter((a) => a.status === "APPLIED").length}</b></div>
      <div class="kpi"><small>Saatlik ücret</small><b>${tl(s.hourly_rate)}</b><em>${num(s.paid_hours, 2)} ücretli saat</em></div>
      <div class="kpi"><small>Kişi başı tahmini</small><b>${tl(s.estimated_earning)}</b><em>çalışan kazancı</em></div></div>
    <div class="card"><div class="card-h"><h3>Adaylar ve atamalar</h3><span class="small muted">Uygunluk başvuru ve kabul anında otomatik kontrol edilir</span></div>
      ${apps.length ? `<div class="table-wrap"><table class="t"><thead><tr><th>Çalışan</th><th>Puan</th><th>Deneyim</th><th>Güvenilirlik</th><th>Durum</th><th>Giriş–çıkış</th><th></th></tr></thead><tbody>
      ${apps.map((a) => `<tr><td><b>${esc(a.name)}</b> ${a.via_backup_offer ? '<span class="badge violet plain">Yedek</span>' : ""}<div class="small muted">${a.skills.map(esc).join(", ")}</div></td>
        <td>${stars(a.rating)}</td><td>${a.experience_years} yıl · ${a.completed_shifts} vardiya</td><td>%${num(a.reliability * 100)}</td><td>${badge(a.status)}</td>
        <td class="small">${a.check_in_at ? `${fmtTime(a.check_in_at)} – ${a.check_out_at ? fmtTime(a.check_out_at) : "…"}<div>${a.flags.length ? flagBadges(a.flags) : ""}</div>` : "—"}</td>
        <td class="actions">${rowActions(a, started)}</td></tr>`).join("")}</tbody></table></div>` : empty("Henüz başvuru yok", s.status === "DRAFT" ? "İlanı yayımladığınızda uygun çalışanlara bildirim gider." : "Uygun çalışanlara bildirim gönderildi.", "users")}</div>`;
  ctx.el.querySelectorAll("[data-a]").forEach((b) => b.addEventListener("click", async () => {
    const id = b.dataset.id, act = b.dataset.a;
    try {
      if (act === "accept") { await busy(b, () => api.post(`/applications/${id}/accept`)); toast("Aday kabul edildi; vardiya çalışanın takvimine eklendi", "ok"); }
      if (act === "reject") { await busy(b, () => api.post(`/applications/${id}/reject`)); toast("Başvuru reddedildi"); }
      if (act === "noshow") { if (!(await confirmBox("Gelmeme kaydı", "Çalışan gelmedi olarak işaretlenecek ve uygun yedek çalışanlara süreli teklif gönderilecek.", "Gelmedi olarak işaretle", "danger"))) return; await api.post(`/assignments/${id}/no-show`); toast("Gelmeme kaydedildi; yedek teklifleri gönderildi", "ok"); }
      if (act === "cancel") { if (!(await confirmBox("Atamayı iptal et", "Bu çalışanın ataması iptal edilecek ve yedek süreci başlayacak.", "İptal et", "danger"))) return; await api.post(`/assignments/${id}/cancel`); toast("Atama iptal edildi", "ok"); }
      if (act === "earn") return earningsModal(id);
      if (act === "rate") return rateWorker(ctx, id, b.dataset.name);
      ctx.refresh();
    } catch (e) { toastError(e); }
  }));
}
function rowActions(a, started) {
  const b = (act, label, cls = "ghost") => `<button class="btn sm ${cls}" data-a="${act}" data-id="${a.assignment_id}" data-name="${esc(a.name)}">${label}</button> `;
  if (a.status === "APPLIED") return b("reject", "Reddet", "danger") + b("accept", "Kabul et", "ok");
  if (a.status === "ACCEPTED") return started ? b("noshow", "Gelmedi", "danger") : b("cancel", "İptal", "danger");
  if (a.status === "COMPLETED") return `<a class="btn sm" href="#/b/approvals">Saat onayı</a>`;
  if (["HOURS_APPROVED", "PAYMENT_RECORDED"].includes(a.status)) return b("earn", "Ücret") + b("rate", "Değerlendir");
  return "";
}
function rateWorker(ctx, id, name) {
  modal({
    title: `${name} – değerlendirme`,
    body: starInputs([["zamaninda_gelme", "Zamanında gelme"], ["gorev_tamamlama", "Görevi tamamlama"], ["disiplin", "Disiplin"]]) + `<div class="field" style="margin-top:10px"><label>Yorum</label><textarea class="input" id="cm" maxlength="500"></textarea></div>`,
    footer: `<button class="btn ghost" data-close>Vazgeç</button><button class="btn" id="send">Gönder</button>`,
    onMount: (m, close) => { const val = wireStars(m); m.querySelector("#send").addEventListener("click", async (e) => { try { await busy(e.target, () => api.post(`/assignments/${id}/ratings`, { criteria: val, comment: m.querySelector("#cm").value })); close(); toast("Değerlendirme kaydedildi", "ok"); } catch { /* busy */ } }); },
  });
}

// ------------------------------------------------------------------ Saat onayı
export async function approvals(ctx) {
  const bid = ctx.user.business_id;
  ctx.setTitle("Çalışma Saati Onayı", "Onay → HoursApproved → kazanç hesabı → günlük ödeme kaydı");
  const list = await api.get(`/businesses/${bid}/pending-approvals`);
  ctx.el.innerHTML = list.length ? `${list.some((x) => x.needs_manual_review) ? `<div class="notice warn" style="margin-bottom:14px">Uyarılı kayıtlar (sınır dışı, düşük GPS doğruluğu, eksik çıkış) açıklama girilmeden onaylanamaz.</div>` : ""}
    <div class="card"><div class="table-wrap"><table class="t"><thead><tr><th>Çalışan</th><th>Vardiya</th><th>Giriş</th><th>Çıkış</th><th>Uyarılar</th><th>Önerilen</th><th>Onaylanacak (dk)</th><th>Açıklama</th><th></th></tr></thead><tbody>
    ${list.map((x) => `<tr data-row="${x.assignment_id}"><td><b>${esc(x.worker)}</b></td><td>${esc(x.shift)}</td><td>${fmtDT(x.check_in_at)}</td><td>${fmtTime(x.check_out_at)}</td><td>${flagBadges(x.flags)}</td>
      <td>${hours(x.suggested_minutes)}</td><td><input class="input" type="number" min="0" name="min" value="${x.suggested_minutes}" style="width:90px"></td>
      <td><input class="input" name="note" placeholder="${x.needs_manual_review ? "Zorunlu" : "İsteğe bağlı"}" style="min-width:150px"></td>
      <td class="actions"><button class="btn sm ghost" data-dis="${x.assignment_id}">Uyuşmazlık</button> <button class="btn sm ok" data-ok="${x.assignment_id}">${icon("check")} Onayla</button></td></tr>`).join("")}
    </tbody></table></div></div>
    <p class="small muted">Önerilen süre = planlanan aralık ile gerçekleşen giriş–çıkışın kesişimi − mola. Erken gelme ücrete yansımaz; fazla mesai elle girilir (en fazla 120 dk).</p>`
    : `<div class="card">${empty("Onay bekleyen kayıt yok", "Çalışanlar çıkış yaptığında kayıtlar burada görünür.", "check")}</div>`;
  const row = (id) => ctx.el.querySelector(`[data-row="${id}"]`);
  ctx.el.querySelectorAll("[data-ok]").forEach((b) => b.addEventListener("click", async () => {
    const r = row(b.dataset.ok);
    try {
      await busy(b, () => api.post(`/assignments/${b.dataset.ok}/approve-hours`, { approved_minutes: Number(r.querySelector("[name=min]").value), note: r.querySelector("[name=note]").value }));
      const e = await api.get(`/assignments/${b.dataset.ok}/earnings`);
      toast("Saatler onaylandı – ödeme kaydı oluşturuldu", "ok", [`Çalışan kazancı: ${tl(e.worker_earning)}`, `Hizmet bedeli: ${tl(e.platform_fee)}`, `Toplam maliyet: ${tl(e.business_total)}`]);
      ctx.refresh();
    } catch { /* busy */ }
  }));
  ctx.el.querySelectorAll("[data-dis]").forEach((b) => b.addEventListener("click", async () => {
    const note = row(b.dataset.dis).querySelector("[name=note]").value;
    if (!note.trim()) return toast("Uyuşmazlık için açıklama alanını doldurun", "bad");
    try { await busy(b, () => api.post(`/assignments/${b.dataset.dis}/dispute`, { note })); toast("Uyuşmazlık platform yöneticisine iletildi", "ok"); ctx.refresh(); } catch { /* busy */ }
  }));
}

// ------------------------------------------------------------------ Raporlar
export async function reports(ctx) {
  const bid = ctx.user.business_id; const t = now(ctx);
  const s0 = ctx.state.repStart || isoDate(new Date(t.getTime() - 30 * 86400000)), e0 = ctx.state.repEnd || isoDate(t);
  ctx.setTitle("Raporlar", "Karşılanma oranı, saat, gelmeme, maliyet ve hizmet bedeli");
  const [rep, fees, ratings] = await Promise.all([
    api.get(`/businesses/${bid}/reports`, { start: s0, end: e0 }), api.get(`/businesses/${bid}/service-fees`, { start: s0, end: e0 }), api.get(`/ratings/${bid}`)]);
  const rows = Object.entries(fees).filter(([, v]) => Number(v.total) > 0);
  ctx.el.innerHTML = `<div class="card card-pad" style="margin-bottom:16px"><form class="row" id="rf">
      <div class="field" style="margin:0"><label>Başlangıç</label><input class="input" type="date" name="start" value="${s0}"></div>
      <div class="field" style="margin:0"><label>Bitiş</label><input class="input" type="date" name="end" value="${e0}"></div>
      <button class="btn" style="align-self:flex-end">Uygula</button><span class="grow"></span>
      <button type="button" class="btn ghost" id="csv" style="align-self:flex-end">CSV indir</button></form></div>
    <div class="kpis">
      <div class="kpi"><small>Vardiya</small><b>${rep.shifts.total}</b><em>${rep.shifts.completed} tamamlanan · ${rep.shifts.cancelled} iptal</em></div>
      <div class="kpi"><small>Karşılanma oranı</small><b>${pct(rep.fill_rate)}</b></div>
      <div class="kpi"><small>Onaylı saat</small><b>${num(rep.approved_hours, 1)}</b></div>
      <div class="kpi"><small>Gelmeme oranı</small><b>${pct(rep.no_show_rate)}</b><em>${rep.no_show} kayıt · ${rep.backup_fills} yedek</em></div>
      <div class="kpi accent"><small>Toplam maliyet</small><b>${tl(rep.total_cost)}</b><em>personel ${tl(rep.labor_cost)} + bedel ${tl(rep.service_fee)}</em></div></div>
    <div class="grid g2">
      <div class="card"><div class="card-h"><h3>Günlük maliyet dökümü</h3></div>${rows.length ? `<div class="table-wrap"><table class="t"><thead><tr><th>Tarih</th><th>Personel</th><th>Hizmet bedeli</th><th>Toplam</th></tr></thead><tbody>
        ${rows.map(([k, v]) => `<tr><td>${fmtDate(k)}</td><td class="money">${tl(v.labor_cost)}</td><td class="money">${tl(v.service_fee)}</td><td class="money">${tl(v.total)}</td></tr>`).join("")}</tbody></table></div>` : empty("Bu aralıkta maliyet yok")}</div>
      <div class="card"><div class="card-h"><h3>Çalışan değerlendirmeleri</h3><span>${stars(rep.business_rating)}</span></div><div class="card-b">
        ${ratings.length ? ratings.slice(0, 6).map((r) => `<div style="padding:7px 0;border-bottom:1px dashed var(--line)"><div class="spread">${stars(r.stars)}<span class="small muted">${fmtDate(r.created_at)}</span></div>${r.comment ? `<div class="small">“${esc(r.comment)}”</div>` : ""}</div>`).join("") : empty("Henüz değerlendirme yok", "", "star")}</div></div></div>`;
  ctx.el.querySelector("#rf").addEventListener("submit", (e) => { e.preventDefault(); const f = formData(e.target); ctx.state.repStart = f.start; ctx.state.repEnd = f.end; ctx.refresh(); });
  ctx.el.querySelector("#csv").addEventListener("click", () => {
    const csv = ["tarih;personel;hizmet_bedeli;toplam", ...Object.entries(fees).map(([k, v]) => `${k};${v.labor_cost};${v.service_fee};${v.total}`)].join("\n");
    const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob(["﻿" + csv], { type: "text/csv" })); a.download = `gigwork-maliyet-${s0}_${e0}.csv`; a.click();
  });
}

// ------------------------------------------------------------------ Konumlar & profil
export async function settings(ctx) {
  const me = await api.me(); const b = me.business; const locs = Object.values(b.locations || {});
  ctx.setTitle("Konumlar & Profil", b.name);
  ctx.el.innerHTML = `<div class="grid g-main"><div class="grid" style="align-content:start">
    <div class="card"><div class="card-h"><h3>İşletme bilgileri</h3>${badge(b.status)}</div><div class="card-b">
      <div class="kv"><span>İşletme</span><b>${esc(b.name)}</b></div><div class="kv"><span>Faaliyet alanı</span><b>${esc(b.sector)}</b></div>
      <div class="kv"><span>Yetkili</span><b>${esc(b.contact_person)}</b></div><div class="kv"><span>E-posta</span><b>${esc(me.email)}</b></div></div></div>
    <div class="card"><div class="card-h"><h3>Çalışma konumları</h3></div>${locs.length ? `<div class="table-wrap"><table class="t"><thead><tr><th>Konum</th><th>Adres</th><th>Koordinat</th><th>Coğrafi sınır</th></tr></thead><tbody>
      ${locs.map((l) => `<tr><td><b>${esc(l.name)}</b></td><td>${esc(l.address)}, ${esc(l.district)}</td><td class="mono">${l.geofence.center.lat.toFixed(4)}, ${l.geofence.center.lng.toFixed(4)}</td><td>${num(l.geofence.radius_m)} m</td></tr>`).join("")}</tbody></table></div>` : empty("Konum yok", "Giriş–çıkış doğrulaması için en az bir konum ekleyin.", "pin")}</div></div>
    <div class="card" style="align-self:start"><div class="card-h"><h3>Konum ekle</h3></div><div class="card-b"><form id="lf">
      <div class="field"><label>Ad</label><input class="input" name="name" required placeholder="Örn. Ana depo"></div>
      <div class="field"><label>Adres</label><input class="input" name="address" required></div>
      <div class="form-grid"><div class="field"><label>İl</label><input class="input" name="city" value="İstanbul" required></div><div class="field"><label>İlçe</label><input class="input" name="district" required></div>
      <div class="field"><label>Enlem</label><input class="input" name="lat" type="number" step="any" value="41.0082" required></div><div class="field"><label>Boylam</label><input class="input" name="lng" type="number" step="any" value="28.9784" required></div></div>
      <div class="field"><label>Coğrafi sınır yarıçapı: <b id="rv">150</b> m</label><input type="range" name="radius_m" min="30" max="2000" step="10" value="150"></div>
      <div id="lm">${geoMap({ lat: 41.0082, lng: 28.9784 }, 150, null)}</div>
      <div class="row" style="margin-top:10px"><button type="button" class="btn ghost sm" id="gps">${icon("pin")} Bulunduğum konum</button><span class="grow"></span><button class="btn">Kaydet</button></div></form></div></div></div>`;
  const f = ctx.el.querySelector("#lf");
  f.addEventListener("input", () => { const v = formData(f); f.querySelector("#rv").textContent = v.radius_m; f.querySelector("#lm").innerHTML = geoMap({ lat: Number(v.lat), lng: Number(v.lng) }, Number(v.radius_m), null); });
  f.querySelector("#gps").addEventListener("click", () => navigator.geolocation?.getCurrentPosition((p) => { f.lat.value = p.coords.latitude.toFixed(6); f.lng.value = p.coords.longitude.toFixed(6); f.dispatchEvent(new Event("input")); }, () => toast("Konum izni verilmedi", "bad")));
  f.addEventListener("submit", async (e) => {
    e.preventDefault(); const v = formData(f);
    try { await busy(f.querySelector("button.btn:not(.ghost)"), () => api.post(`/businesses/${b.id}/locations`, { name: v.name, address: v.address, city: v.city, district: v.district, center: { lat: Number(v.lat), lng: Number(v.lng) }, radius_m: Number(v.radius_m) })); toast("Konum eklendi", "ok"); location.reload(); } catch { /* busy */ }
  });
}
