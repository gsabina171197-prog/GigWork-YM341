// REST API istemcisi – tüm istekler /api/v1 altına, Bearer token ile gider.
const BASE = "/api/v1";
const KEY = "gigwork.token";

export class ApiError extends Error {
  constructor(status, body) {
    super(body?.message || (typeof body?.detail === "string" ? body.detail : "İstek başarısız oldu"));
    this.status = status;
    this.code = body?.code;
    this.details = body?.details || (Array.isArray(body?.detail) ? body.detail.map(d => `${(d.loc || []).slice(-1)[0]}: ${d.msg}`) : []);
  }
}

export const auth = {
  get token() { try { return localStorage.getItem(KEY); } catch { return null; } },
  set token(v) { try { v ? localStorage.setItem(KEY, v) : localStorage.removeItem(KEY); } catch { /* depolama kapalı olabilir */ } },
};

async function request(method, path, body) {
  const headers = { "Content-Type": "application/json" };
  if (auth.token) headers.Authorization = `Bearer ${auth.token}`;
  const res = await fetch(BASE + path, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  const text = await res.text();
  let data = null;
  try { data = text ? JSON.parse(text) : null; } catch { data = { message: text }; }
  if (!res.ok) {
    if (res.status === 401 && auth.token) { auth.token = null; location.hash = "#/login"; }
    throw new ApiError(res.status, data);
  }
  return data;
}

const qs = (o) => {
  const p = Object.entries(o || {}).filter(([, v]) => v !== undefined && v !== null && v !== "");
  return p.length ? "?" + p.map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(v)}`).join("&") : "";
};

export const api = {
  get: (p, q) => request("GET", p + qs(q)),
  post: (p, b = {}) => request("POST", p, b),
  put: (p, b = {}) => request("PUT", p, b),
  patch: (p, b = {}) => request("PATCH", p, b),

  login: (email, password) => request("POST", "/auth/login", { email, password }),
  me: () => request("GET", "/me"),
  demoStatus: () => request("GET", "/demo/status"),
  demoClock: (body) => request("POST", "/demo/clock", body),
  demoReset: () => request("POST", "/demo/reset", {}),
};
