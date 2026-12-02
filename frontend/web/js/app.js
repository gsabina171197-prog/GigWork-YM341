// Uygulama kabuğu: oturum, rol bazlı menü, hash yönlendirme ve demo saati çubuğu.
import { api, auth } from "./api.js";
import { esc, icon, initials, fmtDT, toast, toastError, isoLocal, loading } from "./ui.js";
import { loginPage, registerPage } from "./pages/auth.js";
import { landingPage } from "./pages/landing.js";
import * as W from "./pages/worker.js";
import * as B from "./pages/business.js";
import * as A from "./pages/admin.js";

export const state = { user: null, demo: { enabled: false } };

const ROLE_LABEL = { WORKER: "Çalışan", BUSINESS_ADMIN: "İşletme yöneticisi", PLATFORM_ADMIN: "Platform yöneticisi" };

// Rol → menü ve sayfalar. Desen: "#/w/shift/:id" gibi parametreli yollar.
const ROUTES = {
  WORKER: {
    home: "#/w/search",
    nav: [
      ["#/w/search", "İş Ara", "search"], ["#/w/shifts", "Vardiyalarım", "calendar"], ["#/w/earnings", "Kazançlarım", "wallet"],
      ["#/w/offers", "Yedek Teklifler", "bolt", "offers"], ["#/w/notifications", "Bildirimler", "bell", "unread"],
      ["#/w/documents", "Belgelerim", "doc", null, true], ["#/w/profile", "Profilim", "user", null, true],
    ],
    pages: { "/w/search": W.search, "/w/shift/:id": W.shiftDetail, "/w/shifts": W.myShifts, "/w/earnings": W.earnings,
      "/w/offers": W.offers, "/w/notifications": W.notifications, "/w/documents": W.documents, "/w/profile": W.profile },
  },
  BUSINESS_ADMIN: {
    home: "#/b/overview",
    nav: [
      ["#/b/overview", "Genel Bakış", "grid"], ["#/b/shifts", "Vardiya İlanları", "calendar"], ["#/b/approvals", "Saat Onayı", "clock", "approvals"],
      ["#/b/reports", "Raporlar", "chart"], ["#/b/notifications", "Bildirimler", "bell", "unread"], ["#/b/settings", "Konumlar & Profil", "pin", null, true],
    ],
    pages: { "/b/overview": B.overview, "/b/shifts": B.shifts, "/b/shift/:id": B.shiftManage, "/b/approvals": B.approvals,
      "/b/reports": B.reports, "/b/notifications": W.notifications, "/b/settings": B.settings },
  },
  PLATFORM_ADMIN: {
    home: "#/a/overview",
    nav: [
      ["#/a/overview", "Platform Özeti", "grid"], ["#/a/documents", "Belge Onayı", "doc", "docs"], ["#/a/businesses", "İşletme Denetimi", "building", "biz"],
      ["#/a/disputes", "Uyuşmazlıklar", "scale", "disputes"], ["#/a/payments", "Ödemeler", "money"], ["#/a/rules", "Ücret Kuralları", "sliders"],
      ["#/a/users", "Kullanıcılar", "users", null, true], ["#/a/complaints", "Şikâyetler", "inbox", null, true], ["#/a/audit", "İşlem Kayıtları", "list", null, true],
    ],
    pages: { "/a/overview": A.overview, "/a/documents": A.documents, "/a/businesses": A.businesses, "/a/disputes": A.disputes,
      "/a/payments": A.payments, "/a/rules": A.rules, "/a/users": A.users, "/a/complaints": A.complaints, "/a/audit": A.audit },
  },
};

function match(pages, path) {
  for (const [pattern, fn] of Object.entries(pages)) {
    const keys = [];
    const re = new RegExp("^" + pattern.replace(/:(\w+)/g, (_, k) => { keys.push(k); return "([^/]+)"; }) + "$");
    const m = path.match(re);
    if (m) return { fn, params: Object.fromEntries(keys.map((k, i) => [k, decodeURIComponent(m[i + 1])])) };
  }
  return null;
}

const app = () => document.getElementById("app");

async function loadSession() {
  if (!auth.token) { state.user = null; return; }
  try { state.user = await api.me(); } catch { state.user = null; auth.token = null; }
}

export function logout() { auth.token = null; state.user = null; location.hash = "#/"; }

function demoBar() {
  if (!state.demo.enabled) return "";
  return `<div class="demobar" id="demobar">
    <span>${icon("clock").replace("<svg", '<svg style="width:16px;height:16px"')}</span>
    <span>Demo saati:</span><span class="pill" id="demo-now">${esc(fmtDT(state.demo.now))}</span>
    <span class="small">${state.demo.real_time ? "(gerçek zaman)" : "(sabitlendi)"}</span>
    <span class="grow"></span>
    <button data-demo="15">+15 dk</button><button data-demo="60">+1 sa</button><button data-demo="1440">+1 gün</button>
    <input type="datetime-local" id="demo-at" value="${isoLocal(new Date(state.demo.now))}" aria-label="Demo saati">
    <button data-demo="set">Ayarla</button><button data-demo="real">Gerçek zaman</button>
    <button data-demo="reset" title="Demo verisini baştan yükler">Veriyi sıfırla</button>
  </div>`;
}

export async function setDemoClock(body, quiet = false) {
  const r = await api.demoClock(body);
  state.demo = r;
  const j = r.jobs || {};
  const notes = [];
  if (j.reminders) notes.push(`${j.reminders} vardiya hatırlatması gönderildi`);
  if (j.started_shifts) notes.push(`${j.started_shifts} vardiya başladı`);
  if (j.no_show) notes.push(`${j.no_show} gelmeme kaydı → yedek teklifleri gönderildi`);
  if (j.missing_check_out) notes.push(`${j.missing_check_out} eksik çıkış kapatıldı`);
  if (j.expired_offers) notes.push(`${j.expired_offers} teklifin süresi doldu`);
  if (j.completed_shifts) notes.push(`${j.completed_shifts} vardiya tamamlandı`);
  if (!quiet) toast(`Saat: ${fmtDT(r.now)}`, "ok", notes);
  await render();
}

function wireDemo(root) {
  root.querySelector("#demobar")?.addEventListener("click", async (e) => {
    const b = e.target.closest("button[data-demo]"); if (!b) return;
    const v = b.dataset.demo;
    try {
      if (v === "reset") {
        await api.demoReset(); toast("Demo verisi yeniden yüklendi", "ok");
        state.demo = await api.demoStatus(); await loadSession(); if (!state.user) { logout(); return; } await render(); return;
      }
      if (v === "real") return await setDemoClock({ real_time: true });
      if (v === "set") return await setDemoClock({ at: root.querySelector("#demo-at").value });
      return await setDemoClock({ advance_minutes: Number(v) });
    } catch (err) { toastError(err); }
  });
}

async function updateCounts(root) {
  const u = state.user; const set = (k, n) => { const el = root.querySelector(`[data-count="${k}"]`); if (el) { el.textContent = n; el.hidden = !n; } };
  try {
    if (u.role !== "PLATFORM_ADMIN") set("unread", (await api.get("/notifications", { unread_only: true })).length);
    if (u.role === "WORKER") set("offers", (await api.get("/backup-offers")).length);
    if (u.role === "BUSINESS_ADMIN") set("approvals", (await api.get(`/businesses/${u.business_id}/pending-approvals`)).length);
    if (u.role === "PLATFORM_ADMIN") {
      set("docs", (await api.get("/admin/documents")).length);
      set("biz", (await api.get("/admin/businesses")).filter((b) => b.status === "PENDING_REVIEW").length);
      set("disputes", (await api.get("/admin/disputes")).length);
    }
  } catch { /* sayaçlar kritik değil */ }
}

export async function render() {
  const hash = location.hash || "#/";
  const path = hash.slice(1).split("?")[0];
  if (path === "/register") { app().innerHTML = ""; return registerPage(app()); }
  if (path === "/tanitim" || (!state.user && (path === "/" || path === ""))) { app().innerHTML = ""; window.scrollTo(0, 0); return landingPage(app()); }
  if (!state.user) { if (path !== "/login") { location.hash = "#/login"; return; } app().innerHTML = ""; return loginPage(app(), { onLogin: boot }); }
  const cfg = ROUTES[state.user.role];
  const found = match(cfg.pages, path);
  if (!found) { location.hash = cfg.home; return; }

  const u = state.user;
  const subtitle = u.role === "BUSINESS_ADMIN" ? u.business?.name : ROLE_LABEL[u.role];
  app().innerHTML = `<div class="shell">
    <aside class="sidebar" aria-label="Ana menü">
      <div class="brand"><img src="assets/logo.svg" alt=""><div>GigWork<small>${esc(ROLE_LABEL[u.role])} paneli</small></div></div>
      <nav class="nav">${cfg.nav.map(([href, label, ic, count, extra]) => `<a href="${href}" class="${hash.startsWith(href) || (href.includes("/shifts") && hash.includes("/shift/")) ? "active" : ""} ${extra ? "extra" : ""}">${icon(ic)}<span>${esc(label)}</span>${count ? `<span class="count" data-count="${count}" hidden></span>` : ""}</a>`).join("")}</nav>
      <div class="side-foot"><div class="avatar">${esc(initials(u.full_name))}</div><div class="who"><b>${esc(u.full_name)}</b><span>${esc(subtitle || "")}</span></div>
        <button class="icon-btn" id="logout" title="Çıkış yap" aria-label="Çıkış yap">${icon("logout")}</button></div>
    </aside>
    <main class="main">${demoBar()}
      <div class="topbar"><div><h1 id="page-title"></h1><div class="sub" id="page-sub"></div></div><div class="spacer"></div><div id="page-actions" class="row"></div></div>
      <section class="content" id="content">${loading()}</section>
    </main></div>`;
  const root = app();
  root.querySelector("#logout").addEventListener("click", logout);
  wireDemo(root);
  const el = root.querySelector("#content");
  const ctx = {
    el, params: found.params, user: u, state,
    setTitle: (t, s = "") => { root.querySelector("#page-title").textContent = t; root.querySelector("#page-sub").textContent = s; document.title = `${t} · GigWork`; },
    actions: (html) => { const a = root.querySelector("#page-actions"); a.innerHTML = html; return a; },
    refresh: () => render(),
    demoTo: (iso) => setDemoClock({ at: iso }),
  };
  try { await found.fn(ctx); } catch (e) { el.innerHTML = `<div class="notice bad">Sayfa yüklenemedi: ${esc(e.message)}</div>`; console.error(e); }
  updateCounts(root);
}

async function boot() {
  try { state.demo = await api.demoStatus(); } catch { state.demo = { enabled: false }; }
  await loadSession();
  if (state.user && (location.hash === "" || location.hash === "#/login" || location.hash === "#/")) {
    location.hash = ROUTES[state.user.role].home;   // hashchange olayı render() çağırır
    return;
  }
  await render();
}

window.addEventListener("hashchange", () => render());
boot();
