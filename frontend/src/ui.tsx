import { useCallback, useEffect, useState } from "react";

/** Load data from the API; exposes loading/error/reload. No fabricated fallbacks. */
export function useLoad<T>(fn: () => Promise<T>, deps: unknown[] = []) {
  const [data, setData] = useState<T | null>(null);
  const [err, setErr] = useState(""); const [loading, setLoading] = useState(true);
  const reload = useCallback(() => {
    setLoading(true); setErr("");
    fn().then(setData).catch((e: any) => setErr(e.message || "Request failed")).finally(() => setLoading(false));
  }, deps);
  useEffect(reload, [reload]);
  return { data, err, loading, reload };
}
export const Err = ({ msg }: { msg: string }) => msg ? <p role="alert" className="rounded bg-red-50 p-3 text-sm text-red-700">{msg}</p> : null;
export const Panel = ({ title, children }: { title: string; children: React.ReactNode }) =>
  <section className="rounded-xl border bg-white p-4"><h2 className="mb-3 font-medium">{title}</h2>{children}</section>;
export const Empty = ({ children }: { children: React.ReactNode }) => <p className="text-sm text-slate-500">{children}</p>;
export const inputCls = "rounded border p-2 text-sm";
export async function download(path: string, filename: string) {
  const { blobUrl } = await import("./api");
  const u = await blobUrl(path);
  Object.assign(document.createElement("a"), { href: u, download: filename }).click();
  setTimeout(() => URL.revokeObjectURL(u), 10000);
}
/** Per-currency sums only: currencies are never added together. */
export const fmtMap = (m: Record<string, string> | undefined) =>
  m && Object.keys(m).length ? Object.entries(m).map(([c, v]) => `${c} ${v}`).join(" · ") : "—";
