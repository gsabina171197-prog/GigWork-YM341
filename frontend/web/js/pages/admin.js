// Platform yöneticisi ekranları: özet, belge onayı, işletme denetimi, uyuşmazlık, ödemeler, ücret kuralları, kullanıcılar, şikâyetler, işlem kayıtları.
import { api } from "../api.js";
import { esc, icon, tl, num, fmtDate, fmtDT, fmtTime, hours, badge, flagBadges, empty, toast, busy, formData, promptBox } from "../ui.js";

const EV = { HoursApproved: "ok", EarningsCalculated: "ok", PaymentRecordCreated: "ok", ShiftCompleted: "", NoShowRecorded: "bad", BackupOfferSent: "warn", BackupOfferAccepted: "violet", AttendanceFlaggedForReview: "warn", HoursDisputed: "bad" };
const evRow = (e) => `<tr><td class="small muted" style="white-space:nowrap">${fmtDT(e.at)}</td><td><span class="badge ${EV[e.name] ?? "gray"} plain">${esc(e.name)}</span></td>
  <td class="small mono" style="max-width:520px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(Object.entries(e.data).map(([k, v]) => `${k}=${v}`).join("  "))}</td></tr>`;

export async function overview(ctx) {
  ctx.setTitle("Platform Özeti", "Kullanıcılar, vardiyalar, gelir ve olay akışı");
  ctx.actions(`<button class="btn ghost" id="jobs">${icon("play")} Zamanlanmış işleri çalıştır</button>`).querySelector("#jobs").addEventListener("click", async (e) => {
    try { const r = await busy(e.target, () => api.post("/admin/jobs/run")); toast("Zamanlanmış işler çalıştı", "ok", Object.entries(r).map(([k, v]) => `${k}: ${v}`)); ctx.refresh(); } catch { /* busy */ }
  });
  const [s, log] = await Promise.all([api.get("/admin/stats"), api.get("/admin/audit-log", { limit: 12 })]);
  const st = s.shifts_by_status;
  ctx.el.innerHTML = `<div class="kpis">
      <div class="kpi"><small>Çalışan</small><b>${s.workers}</b></div><div class="kpi"><small>İşletme</small><b>${s.businesses}</b><em>${s.pending_business_reviews} onay bekliyor</em></div>
      <div class="kpi"><small>Onaylı saat</small><b>${num(s.approved_hours, 1)}</b></div><div class="kpi"><small>Brüt personel ödemesi</small><b>${tl(s.gross_labor)}</b></div>
      <div class="kpi accent"><small>Platform geliri</small><b>${tl(s.platform_revenue)}</b><em>saat başı hizmet bedeli</em></div></div>
    <div class="grid g-main">
      <div class="card"><div class="card-h"><h3>Olay akışı (işlem kayıtları)</h3><a class="small" href="#/a/audit">Tümü →</a></div><div class="table-wrap"><table class="t"><tbody>${log.map(evRow).join("")}</tbody></table></div></div>
      <div class="grid" style="align-content:start">
        <div class="card"><div class="card-h"><h3>Bekleyen işler</h3></div><div class="card-b">
          <div class="kv"><span>Belge onayı</span><a href="#/a/documents"><b>${s.pending_documents}</b> →</a></div>
          <div class="kv"><span>İşletme denetimi</span><a href="#/a/businesses"><b>${s.pending_business_reviews}</b> →</a></div>
          <div class="kv"><span>Açık şikâyet</span><a href="#/a/complaints"><b>${s.open_complaints}</b> →</a></div>
          <div class="kv"><span>Olay işleyici hatası</span><b class="${s.event_failures ? "" : "money ok"}">${s.event_failures}</b></div></div></div>
        <div class="card"><div class="card-h"><h3>Vardiyalar</h3></div><div class="card-b">${Object.entries(st).map(([k, v]) => `<div class="kv"><span>${badge(k)}</span><b>${v}</b></div>`).join("") || empty("Vardiya yok")}</div></div>
      </div></div>`;
}

export async function documents(ctx) {
  ctx.setTitle("Belge Onayı", "Onaylanan belgeler uygunluk kontrolünde (Specification) geçerli sayılır");
  const status = ctx.state.docStatus || "PENDING";
  const list = await api.get("/admin/documents", { status });
  ctx.el.innerHTML = `<div class="tabs">${[["PENDING", "Bekleyen"], ["APPROVED", "Onaylı"], ["REJECTED", "Reddedilen"], ["ALL", "Tümü"]].map(([k, t]) => `<a href="#" data-s="${k}" class="${k === status ? "active" : ""}">${t}</a>`).join("")}</div>
    <div class="card">${list.length ? `<div class="table-wrap"><table class="t"><thead><tr><th>Çalışan</th><th>Belge</th><th>Dosya</th><th>Geçerlilik</th><th>Durum</th><th></th></tr></thead><tbody>
    ${list.map((x) => `<tr><td><b>${esc(x.worker)}</b></td><td>${esc(x.doc_type)}</td><td class="mono">${esc(x.file_ref)}</td><td>${x.expires_at ? fmtDate(x.expires_at) : "Süresiz"}</td><td>${badge(x.status)}</td>
      <td class="actions">${x.status === "PENDING" ? `<button class="btn sm danger" data-r="${x.id}" data-ok="0">Reddet</button> <button class="btn sm ok" data-r="${x.id}" data-ok="1">Onayla</button>` : ""}</td></tr>`).join("")}</tbody></table></div>` : empty("Kayıt yok", "", "doc")}</div>`;
  ctx.el.querySelectorAll("[data-s]").forEach((a) => a.addEventListener("click", (e) => { e.preventDefault(); ctx.state.docStatus = a.dataset.s; ctx.refresh(); }));
  ctx.el.querySelectorAll("[data-r]").forEach((b) => b.addEventListener("click", async () => {
    const approve = b.dataset.ok === "1"; const note = approve ? "" : await promptBox("Belgeyi reddet", "Ret nedeni", "Belge okunaklı değil");
    if (note === null) return;
    try { await busy(b, () => api.post(`/admin/documents/${b.dataset.r}/review`, { approve, note })); toast(approve ? "Belge onaylandı" : "Belge reddedildi", "ok"); ctx.refresh(); } catch { /* busy */ }
  }));
}

export async function businesses(ctx) {
  ctx.setTitle("İşletme Denetimi", "Yeni işletme hesapları onaydan sonra ilan açabilir");
  const list = await api.get("/admin/businesses");
  ctx.el.innerHTML = `<div class="card"><div class="table-wrap"><table class="t"><thead><tr><th>İşletme</th><th>Sektör</th><th>Yetkili</th><th>Konum</th><th>İlan</th><th>Puan</th><th>Durum</th><th></th></tr></thead><tbody>
    ${list.map((b) => `<tr><td><b>${esc(b.name)}</b><div class="small muted">${esc(b.email)}</div></td><td>${esc(b.sector)}</td><td>${esc(b.contact)}</td><td>${b.locations}</td><td>${b.shifts}</td><td>${b.rating ? "★ " + num(b.rating, 1) : "—"}</td><td>${badge(b.status)}</td>
      <td class="actions">${b.status !== "ACTIVE" ? `<button class="btn sm ok" data-b="${b.id}" data-ok="1">Onayla</button> ` : ""}${b.status !== "SUSPENDED" ? `<button class="btn sm danger" data-b="${b.id}" data-ok="0">${b.status === "ACTIVE" ? "Askıya al" : "Reddet"}</button>` : ""}</td></tr>`).join("")}</tbody></table></div></div>`;
  ctx.el.querySelectorAll("[data-b]").forEach((b) => b.addEventListener("click", async () => {
    try { await busy(b, () => api.post(`/admin/businesses/${b.dataset.b}/review`, { approve: b.dataset.ok === "1" })); toast("İşletme durumu güncellendi", "ok"); ctx.refresh(); } catch { /* busy */ }
  }));
}

export async function disputes(ctx) {
  ctx.setTitle("Uyuşmazlıklar", "Karar → HoursApproved → kazanç ve ödeme kaydı otomatik oluşur");
  const list = await api.get("/admin/disputes");
  ctx.el.innerHTML = list.length ? `<div class="list">${list.map((x) => `<div class="card card-pad"><div class="spread" style="align-items:flex-start">
      <div><h3 style="font-size:15px">${esc(x.shift)} · ${esc(x.worker)}</h3><div class="small muted">${esc(x.business)} · giriş ${fmtDT(x.check_in_at)} · çıkış ${fmtTime(x.check_out_at)}</div>
      <div class="notice warn" style="margin-top:10px">“${esc(x.note)}”</div><div style="margin-top:8px">${flagBadges(x.flags)}</div></div>
      <div style="min-width:260px"><div class="field"><label>Onaylanacak süre (dk)</label><input class="input" type="number" min="0" value="${x.planned_minutes - 60 > 0 ? x.planned_minutes - 60 : x.planned_minutes}" data-min="${x.assignment_id}"><span class="hint">Planlanan ücretli süre: ${hours(x.planned_minutes)}</span></div>
      <div class="field"><label>Karar notu</label><input class="input" data-note="${x.assignment_id}" value="Kayıtlar incelendi."></div>
      <button class="btn block" data-res="${x.assignment_id}">Kararı uygula</button></div></div></div>`).join("")}</div>` : `<div class="card">${empty("Açık uyuşmazlık yok", "", "scale")}</div>`;
  ctx.el.querySelectorAll("[data-res]").forEach((b) => b.addEventListener("click", async () => {
    const id = b.dataset.res;
    try { await busy(b, () => api.post(`/admin/assignments/${id}/resolve-dispute`, { approved_minutes: Number(ctx.el.querySelector(`[data-min="${id}"]`).value), note: ctx.el.querySelector(`[data-note="${id}"]`).value })); toast("Uyuşmazlık sonuçlandı; ödeme kaydı oluşturuldu", "ok"); ctx.refresh(); } catch { /* busy */ }
  }));
}

export async function payments(ctx) {
  ctx.setTitle("Ödemeler", "Günlük ödeme kayıtları ve durum simülasyonu (gerçek para transferi yapılmaz)");
  const list = await api.get("/admin/payments");
  const pending = list.filter((p) => p.status === "PENDING");
  ctx.el.innerHTML = `<div class="kpis"><div class="kpi"><small>Bekleyen ödeme</small><b>${pending.length}</b><em>${tl(pending.reduce((a, p) => a + Number(p.worker_amount), 0))}</em></div>
      <div class="kpi"><small>Ödenen</small><b>${list.filter((p) => p.status === "PAID").length}</b></div><div class="kpi"><small>Toplam hizmet bedeli</small><b>${tl(list.reduce((a, p) => a + Number(p.service_fee), 0))}</b></div></div>
    <div class="card">${list.length ? `<div class="table-wrap"><table class="t"><thead><tr><th>Tarih</th><th>Çalışan</th><th>İşletme</th><th>Çalışan tutarı</th><th>Hizmet bedeli</th><th>Referans</th><th>Durum</th><th></th></tr></thead><tbody>
    ${list.map((p) => `<tr><td>${fmtDate(p.work_date)}</td><td>${esc(p.worker)}</td><td>${esc(p.business)}</td><td class="money">${tl(p.worker_amount)}</td><td class="money">${tl(p.service_fee)}</td><td class="mono">${esc(p.reference)}</td><td>${badge(p.status)}</td>
      <td class="actions">${p.status === "PENDING" ? `<button class="btn sm" data-p="${p.id}" data-s="PROCESSING">İşleme al</button>` : p.status === "PROCESSING" ? `<button class="btn sm danger" data-p="${p.id}" data-s="FAILED">Başarısız</button> <button class="btn sm ok" data-p="${p.id}" data-s="PAID">Ödendi</button>` : p.status === "FAILED" ? `<button class="btn sm ghost" data-p="${p.id}" data-s="PENDING">Yeniden dene</button>` : ""}</td></tr>`).join("")}</tbody></table></div>` : empty("Ödeme kaydı yok", "", "money")}</div>`;
  ctx.el.querySelectorAll("[data-p]").forEach((b) => b.addEventListener("click", async () => {
    try { await busy(b, () => api.post(`/admin/payments/${b.dataset.p}/status`, { status: b.dataset.s })); toast("Ödeme durumu güncellendi; çalışana bildirim gitti", "ok"); ctx.refresh(); } catch { /* busy */ }
  }));
}

export async function rules(ctx) {
  ctx.setTitle("Ücret Kuralları", "Strategy deseni · her değişiklik yeni bir kural sürümü oluşturur");
  const r = await api.get("/admin/pay-rules");
  const p = (x) => num(Number(x) * 100);
  ctx.el.innerHTML = `<div class="grid g2"><div class="card"><div class="card-h"><h3>Geçerli kurallar</h3><span class="badge plain">Sürüm ${esc(r.version)}</span></div><div class="card-b">
      <div class="kv"><span>Platform hizmet bedeli</span><b>${tl(r.platform_fee_per_hour)} / saat</b></div>
      <div class="kv"><span>Gece farkı (${r.night_start.slice(0, 5)}–${r.night_end.slice(0, 5)})</span><b>%${p(r.night_premium_rate)}</b></div>
      <div class="kv"><span>Hafta sonu farkı (Cmt–Paz)</span><b>%${p(r.weekend_premium_rate)}</b></div>
      <div class="kv"><span>Primler birikir mi?</span><b>${r.stack_premiums ? "Evet" : "Hayır – yüksek olan uygulanır"}</b></div>
      <p class="small muted" style="margin:10px 0 0">Geçmiş kazanç kayıtları hesaplandıkları sürümü saklar; değişiklik yalnızca yeni onaylara uygulanır.</p></div></div>
    <div class="card"><div class="card-h"><h3>Yeni sürüm oluştur</h3></div><div class="card-b"><form id="rf">
      <div class="field"><label>Hizmet bedeli (TL/saat)</label><input class="input" type="number" step="0.5" min="0" name="platform_fee_per_hour" value="${Number(r.platform_fee_per_hour)}"></div>
      <div class="field"><label>Gece farkı (%)</label><input class="input" type="number" step="1" min="0" max="200" name="night" value="${p(r.night_premium_rate)}"></div>
      <div class="field"><label>Hafta sonu farkı (%)</label><input class="input" type="number" step="1" min="0" max="200" name="weekend" value="${p(r.weekend_premium_rate)}"></div>
      <label class="small" style="display:flex;gap:8px;margin-bottom:12px"><input type="checkbox" name="stack" ${r.stack_premiums ? "checked" : ""}> Gece ve hafta sonu primleri birlikte uygulansın</label>
      <button class="btn block">Yeni sürümü yayımla</button></form></div></div></div>`;
  ctx.el.querySelector("#rf").addEventListener("submit", async (e) => {
    e.preventDefault(); const f = formData(e.target);
    try { const n = await busy(e.target.querySelector("button"), () => api.put("/admin/pay-rules", { platform_fee_per_hour: Number(f.platform_fee_per_hour), night_premium_rate: Number(f.night) / 100, weekend_premium_rate: Number(f.weekend) / 100, stack_premiums: !!f.stack })); toast(`Ücret kuralı sürüm ${n.version} yayımlandı`, "ok"); ctx.refresh(); } catch { /* busy */ }
  });
}

export async function users(ctx) {
  ctx.setTitle("Kullanıcılar", "Hesap durumları");
  const list = await api.get("/admin/users");
  const R = { WORKER: "Çalışan", BUSINESS_ADMIN: "İşletme", PLATFORM_ADMIN: "Yönetici" };
  ctx.el.innerHTML = `<div class="card"><div class="table-wrap"><table class="t"><thead><tr><th>Ad</th><th>E-posta</th><th>Rol</th><th>Durum</th><th></th></tr></thead><tbody>
    ${list.map((u) => `<tr><td><b>${esc(u.name)}</b></td><td>${esc(u.email)}</td><td>${R[u.role]}</td><td>${badge(u.status)}</td>
      <td class="actions">${u.role === "PLATFORM_ADMIN" ? "" : u.status === "SUSPENDED" ? `<button class="btn sm ghost" data-u="${u.id}" data-s="ACTIVE">Aktifleştir</button>` : `<button class="btn sm danger" data-u="${u.id}" data-s="SUSPENDED">Askıya al</button>`}</td></tr>`).join("")}</tbody></table></div></div>`;
  ctx.el.querySelectorAll("[data-u]").forEach((b) => b.addEventListener("click", async () => {
    try { await busy(b, () => api.post(`/admin/users/${b.dataset.u}/status`, { status: b.dataset.s })); toast("Hesap durumu güncellendi", "ok"); ctx.refresh(); } catch { /* busy */ }
  }));
}

export async function complaints(ctx) {
  ctx.setTitle("Şikâyetler ve İtirazlar", "Kullanıcı şikâyetlerini sonuçlandırın");
  const list = await api.get("/admin/complaints");
  ctx.el.innerHTML = list.length ? `<div class="list">${list.map((c) => `<div class="card card-pad"><div class="spread"><div><div class="row">${badge(c.status === "OPEN" ? "PENDING" : c.status)}<b>${esc(c.subject)}</b></div>
      <div class="small muted">${esc(c.by)} · ${fmtDT(c.created_at)}</div><p style="margin:8px 0 0">${esc(c.description)}</p>${c.resolution ? `<div class="notice ok" style="margin-top:8px">${esc(c.resolution)}</div>` : ""}</div>
      ${c.status === "OPEN" ? `<div class="row"><button class="btn sm danger" data-c="${c.id}" data-a="0">Reddet</button><button class="btn sm ok" data-c="${c.id}" data-a="1">Çözüldü</button></div>` : ""}</div></div>`).join("")}</div>` : `<div class="card">${empty("Şikâyet yok")}</div>`;
  ctx.el.querySelectorAll("[data-c]").forEach((b) => b.addEventListener("click", async () => {
    const resolution = await promptBox("Şikâyeti sonuçlandır", "Karar açıklaması", b.dataset.a === "1" ? "Ödeme kaydınız işlendi, durumu Kazançlarım ekranından izleyebilirsiniz." : "Talep incelendi, işlem gerekmiyor.");
    if (resolution === null) return;
    try { await busy(b, () => api.post(`/admin/complaints/${b.dataset.c}/resolve`, { accept: b.dataset.a === "1", resolution })); toast("Şikâyet sonuçlandırıldı", "ok"); ctx.refresh(); } catch { /* busy */ }
  }));
}

export async function audit(ctx) {
  ctx.setTitle("İşlem Kayıtları", "Yayımlanan tüm alan olayları (append-only event log)");
  const log = await api.get("/admin/audit-log", { limit: 200 });
  const q = ctx.state.auditQ || "";
  const view = q ? log.filter((e) => e.name.toLowerCase().includes(q.toLowerCase())) : log;
  ctx.el.innerHTML = `<div class="card card-pad" style="margin-bottom:12px"><div class="row"><input class="input" id="q" placeholder="Olay adına göre filtrele (ör. HoursApproved)" value="${esc(q)}" style="max-width:360px"><span class="small muted">${view.length} kayıt</span></div></div>
    <div class="card"><div class="table-wrap"><table class="t"><thead><tr><th>Zaman</th><th>Olay</th><th>Veri</th></tr></thead><tbody>${view.map(evRow).join("")}</tbody></table></div></div>`;
  const inp = ctx.el.querySelector("#q");
  inp.addEventListener("change", () => { ctx.state.auditQ = inp.value; ctx.refresh(); });
}
