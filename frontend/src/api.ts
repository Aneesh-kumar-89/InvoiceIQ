// Thin API client. Token lives in memory + sessionStorage; org id is sent as X-Organization-Id.
let token = sessionStorage.getItem("iq_token") || "";
let orgId = sessionStorage.getItem("iq_org") || "";
export const setToken = (t: string) => { token = t; t ? sessionStorage.setItem("iq_token", t) : sessionStorage.removeItem("iq_token"); };
export const setOrg = (o: string) => { orgId = o; sessionStorage.setItem("iq_org", o); };
export const getOrg = () => orgId;
export const isAuthed = () => !!token;

export class ApiError extends Error { constructor(public status: number, msg: string) { super(msg); } }

export async function api<T = any>(path: string, opts: RequestInit & { json?: unknown } = {}): Promise<T> {
  const headers: Record<string, string> = { ...(opts.headers as any) };
  if (token) headers.Authorization = `Bearer ${token}`;
  if (orgId) headers["X-Organization-Id"] = orgId;
  if (opts.json !== undefined) { headers["Content-Type"] = "application/json"; opts.body = JSON.stringify(opts.json); }
  const res = await fetch(path, { ...opts, headers });
  if (res.status === 401) { setToken(""); location.hash = "#/login"; }
  if (!res.ok) {
    let msg = res.statusText;
    try { const b = await res.json(); msg = typeof b.detail === "string" ? b.detail : JSON.stringify(b.detail); } catch {}
    throw new ApiError(res.status, msg);
  }
  return res.status === 204 ? (undefined as T) : res.json();
}
export async function blobUrl(path: string) {
  const res = await fetch(path, { headers: { Authorization: `Bearer ${token}`, "X-Organization-Id": orgId } });
  if (!res.ok) throw new ApiError(res.status, "Could not load document");
  return URL.createObjectURL(await res.blob());
}
