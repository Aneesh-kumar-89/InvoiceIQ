import { useState } from "react";
import { api } from "../api";
import { Empty, Err, Panel, useLoad } from "../ui";

const MAX_PAGES = 20;
async function loadAll() {
  const items: any[] = []; let total = 0;
  for (let p = 1; p <= MAX_PAGES; p++) {
    const r = await api(`/api/invoices?page=${p}&page_size=100`); total = r.total; items.push(...r.items);
    if (items.length >= total) break;
  }
  return { items, total };
}

export default function Expenses() {
  const { data, err, loading, reload } = useLoad(async () => ({ ...(await loadAll()), cats: await api<any[]>("/api/categories") }));
  const [msg, setMsg] = useState("");
  if (loading && !data) return <p className="text-slate-500">Loading…</p>;
  const cats = data?.cats || [], byId = Object.fromEntries(cats.map((c: any) => [c.id, c.name]));
  const usable = (data?.items || []).filter((i: any) => i.status !== "failed" && i.status !== "rejected");
  const sums: Record<string, Record<string, number>> = {};
  usable.forEach((i: any) => { const c = byId[i.category_id] || "Uncategorized", cur = i.currency || "UNKNOWN";
    sums[c] = sums[c] || {}; sums[c][cur] = (sums[c][cur] || 0) + (Number(i.total_amount) || 0); });
  const setCat = async (id: string, category_id: string) => {
    try { await api(`/api/invoices/${id}`, { method: "PUT", json: { category_id: category_id || null } }); setMsg("Category saved"); reload(); }
    catch (e: any) { setMsg(e.message); }
  };
  return (
    <div className="space-y-4"><h1 className="text-xl font-semibold">Expenses</h1>
      <Err msg={err} />{msg && <p role="status" className="text-sm">{msg}</p>}
      {data && data.total > data.items.length && <p className="rounded bg-amber-50 p-2 text-sm text-amber-900">Showing the first {data.items.length} of {data.total} invoices.</p>}
      <Panel title="Spend by category (excludes rejected and failed)">
        {Object.keys(sums).length === 0 ? <Empty>No invoice amounts yet.</Empty> :
          <table className="w-full text-sm"><tbody>{Object.entries(sums).sort().map(([c, m]) => <tr key={c} className="border-t first:border-0"><td className="py-2">{c}</td>
            <td className="py-2 text-right">{Object.entries(m).map(([cur, v]) => `${cur} ${v.toFixed(2)}`).join(" · ")}</td></tr>)}</tbody></table>}
        <p className="mt-2 text-xs text-slate-500">Totals are summed per currency; currencies are never combined. Browser-side sums use floating point, so the exported files are the source of truth for exact figures.</p></Panel>
      <Panel title="Assign categories">
        <p className="mb-2 text-xs text-slate-500">Approved invoices are locked and cannot be recategorised here.</p>
        <div className="overflow-x-auto"><table className="w-full text-sm"><tbody>{usable.map((i: any) => <tr key={i.id} className="border-t">
          <td className="py-2">{i.invoice_number || i.filename || "(unnamed)"}</td><td>{i.supplier_name || "—"}</td>
          <td>{i.total_amount ? `${i.currency || ""} ${i.total_amount}` : "—"}</td>
          <td><select aria-label={`Category for ${i.invoice_number || i.id}`} className="rounded border p-1" value={i.category_id || ""} disabled={i.status === "approved" || i.status === "processing"}
            onChange={e => setCat(i.id, e.target.value)}><option value="">Uncategorized</option>{cats.map((c: any) => <option key={c.id} value={c.id}>{c.name}</option>)}</select></td></tr>)}</tbody></table></div>
      </Panel>
    </div>
  );
}
