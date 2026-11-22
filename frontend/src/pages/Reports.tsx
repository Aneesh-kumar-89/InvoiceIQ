import { useState } from "react";
import { api } from "../api";
import { Err, Panel, download, inputCls, useLoad } from "../ui";

export default function Reports() {
  const cats = useLoad<any[]>(() => api("/api/categories"));
  const [f, setF] = useState({ supplier: "", currency: "", category_id: "", date_from: "", date_to: "" });
  const [err, setErr] = useState(""); const [busy, setBusy] = useState("");
  const qs = () => { const p = new URLSearchParams(); Object.entries(f).forEach(([k, v]) => { if (v) p.set(k, String(v)); }); return p.toString(); };
  const go = async (kind: "csv" | "xlsx") => {
    setErr(""); setBusy(kind);
    try { await download(`/api/exports/invoices/${kind}?${qs()}`, `invoices.${kind}`); } catch (e: any) { setErr(e.message); } finally { setBusy(""); }
  };
  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setF({ ...f, [k]: e.target.value });
  return (
    <div className="max-w-3xl space-y-4"><h1 className="text-xl font-semibold">Reports</h1>
      <Panel title="Export approved invoices">
        <p className="mb-3 text-sm text-slate-600">Only approved invoices are exported. The Excel file includes a per-currency summary sheet.</p>
        <div className="grid gap-2 sm:grid-cols-2">
          <input aria-label="Supplier" placeholder="Supplier contains…" className={inputCls} value={f.supplier} onChange={set("supplier")} />
          <select aria-label="Currency" className={inputCls} value={f.currency} onChange={set("currency")}><option value="">All currencies</option>{["INR", "USD", "EUR", "GBP"].map(c => <option key={c}>{c}</option>)}</select>
          <select aria-label="Category" className={inputCls} value={f.category_id} onChange={set("category_id")}><option value="">All categories</option>{(cats.data || []).map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select>
          <span />
          <label className="text-xs text-slate-600">Invoice date from<input type="date" className={inputCls + " mt-0.5 block w-full"} value={f.date_from} onChange={set("date_from")} /></label>
          <label className="text-xs text-slate-600">Invoice date to<input type="date" className={inputCls + " mt-0.5 block w-full"} value={f.date_to} onChange={set("date_to")} /></label></div>
        <Err msg={err} />
        <div className="mt-3 flex gap-2"><button disabled={!!busy} className="rounded bg-accent px-3 py-2 text-sm text-white disabled:opacity-50" onClick={() => go("csv")}>{busy === "csv" ? "Preparing…" : "Download CSV"}</button>
          <button disabled={!!busy} className="rounded border bg-white px-3 py-2 text-sm disabled:opacity-50" onClick={() => go("xlsx")}>{busy === "xlsx" ? "Preparing…" : "Download Excel"}</button></div>
      </Panel></div>
  );
}
