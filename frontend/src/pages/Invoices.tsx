import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";

const badge: Record<string, string> = { approved: "bg-green-100 text-green-800", rejected: "bg-red-100 text-red-800",
  failed: "bg-red-100 text-red-800", pending_review: "bg-amber-100 text-amber-800", processing: "bg-blue-100 text-blue-800", uploaded: "bg-slate-100 text-slate-700" };

export default function Invoices() {
  const [q, setQ] = useState(""); const [status, setStatus] = useState(""); const [page, setPage] = useState(1);
  const [data, setData] = useState<any>({ items: [], total: 0 }); const [err, setErr] = useState("");
  useEffect(() => {
    const p = new URLSearchParams({ page: String(page) }); if (q) p.set("q", q); if (status) p.set("status", status);
    api(`/api/invoices?${p}`).then(setData).catch(e => setErr(e.message));
  }, [q, status, page]);
  const csv = async () => {
    const { blobUrl } = await import("../api"); const u = await blobUrl("/api/exports/invoices/csv");
    Object.assign(document.createElement("a"), { href: u, download: "invoices.csv" }).click();
  };
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-2"><h1 className="mr-auto text-xl font-semibold">Invoices</h1>
        <input aria-label="Search" className="rounded border p-2 text-sm" placeholder="Search number or supplier" value={q} onChange={e => { setQ(e.target.value); setPage(1); }} />
        <select aria-label="Status" className="rounded border p-2 text-sm" value={status} onChange={e => { setStatus(e.target.value); setPage(1); }}>
          <option value="">All statuses</option>{Object.keys(badge).map(s => <option key={s} value={s}>{s.replace("_", " ")}</option>)}</select>
        <button className="rounded border bg-white px-3 py-2 text-sm" onClick={csv}>Export approved (CSV)</button></div>
      {err && <p role="alert" className="text-red-600">{err}</p>}
      <div className="overflow-x-auto rounded-xl border bg-white"><table className="w-full text-sm">
        <thead className="bg-slate-50 text-left text-slate-600"><tr>{["Invoice", "Supplier", "Date", "Amount", "Status"].map(h => <th key={h} className="p-3 font-medium">{h}</th>)}</tr></thead>
        <tbody>{data.items.map((i: any) => <tr key={i.id} className="border-t hover:bg-slate-50">
          <td className="p-3"><Link className="text-accent" to={`/invoices/${i.id}`}>{i.invoice_number || i.filename || "(unnamed)"}</Link>
            {i.has_duplicate_warning && <span className="ml-2 rounded bg-amber-100 px-1.5 text-xs text-amber-800">possible duplicate</span>}</td>
          <td className="p-3">{i.supplier_name || "—"}</td><td className="p-3">{i.invoice_date || "—"}</td>
          <td className="p-3">{i.total_amount ? `${i.currency || ""} ${i.total_amount}` : "—"}</td>
          <td className="p-3"><span className={`rounded px-2 py-0.5 text-xs ${badge[i.status]}`}>{i.status.replace("_", " ")}</span></td></tr>)}
          {data.items.length === 0 && <tr><td colSpan={5} className="p-6 text-center text-slate-500">No invoices match. <Link className="text-accent" to="/upload">Upload one</Link>.</td></tr>}</tbody></table></div>
      <div className="flex items-center justify-between text-sm"><span>{data.total} invoices</span><div className="space-x-2">
        <button disabled={page === 1} className="rounded border px-3 py-1 disabled:opacity-40" onClick={() => setPage(page - 1)}>Previous</button>
        <button disabled={page * 25 >= data.total} className="rounded border px-3 py-1 disabled:opacity-40" onClick={() => setPage(page + 1)}>Next</button></div></div>
    </div>
  );
}
