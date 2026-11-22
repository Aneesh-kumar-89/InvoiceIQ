import { useState } from "react";
import { api } from "../api";
import { Err, Panel, inputCls, useLoad } from "../ui";

export default function Suppliers() {
  const { data, err, loading, reload } = useLoad<any[]>(() => api("/api/suppliers"));
  const [f, setF] = useState({ name: "", gstin: "", tax_id: "", address: "" }); const [e2, setE2] = useState("");
  const add = async (ev: React.FormEvent) => {
    ev.preventDefault(); setE2("");
    try { await api("/api/suppliers", { method: "POST", json: { ...f, gstin: f.gstin || null, tax_id: f.tax_id || null, address: f.address || null } }); setF({ name: "", gstin: "", tax_id: "", address: "" }); reload(); }
    catch (x: any) { setE2(x.message); }
  };
  return (
    <div className="space-y-4"><h1 className="text-xl font-semibold">Suppliers</h1>
      <p className="text-sm text-slate-600">Suppliers are added automatically when an invoice is processed. You can also add one by hand.</p>
      <Err msg={err} />
      <div className="overflow-x-auto rounded-xl border bg-white"><table className="w-full text-sm">
        <thead className="bg-slate-50 text-left text-slate-600"><tr>{["Name", "GSTIN", "Tax ID", "Address"].map(h => <th key={h} className="p-3 font-medium">{h}</th>)}</tr></thead>
        <tbody>{(data || []).map(s => <tr key={s.id} className="border-t"><td className="p-3">{s.name}</td><td className="p-3">{s.gstin || "—"}</td><td className="p-3">{s.tax_id || "—"}</td><td className="p-3">{s.address || "—"}</td></tr>)}
          {!loading && data?.length === 0 && <tr><td colSpan={4} className="p-6 text-center text-slate-500">No suppliers yet.</td></tr>}</tbody></table></div>
      <Panel title="Add supplier"><form onSubmit={add} className="grid gap-2 sm:grid-cols-2">
        <input aria-label="Name" required placeholder="Name" className={inputCls} value={f.name} onChange={e => setF({ ...f, name: e.target.value })} />
        <input aria-label="GSTIN" placeholder="GSTIN (optional)" className={inputCls} value={f.gstin} onChange={e => setF({ ...f, gstin: e.target.value })} />
        <input aria-label="Tax ID" placeholder="Tax ID (optional)" className={inputCls} value={f.tax_id} onChange={e => setF({ ...f, tax_id: e.target.value })} />
        <input aria-label="Address" placeholder="Address (optional)" className={inputCls} value={f.address} onChange={e => setF({ ...f, address: e.target.value })} />
        <div className="sm:col-span-2"><Err msg={e2} /><button className="mt-2 rounded bg-accent px-3 py-2 text-sm text-white">Add supplier</button></div></form></Panel>
    </div>
  );
}
