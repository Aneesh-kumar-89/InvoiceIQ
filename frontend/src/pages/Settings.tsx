import { useEffect, useState } from "react";
import { api } from "../api";
import { Err, Panel, inputCls, useLoad } from "../ui";

export default function Settings() {
  const { data, err } = useLoad<any>(() => api("/api/organizations/current"));
  const [f, setF] = useState<any>(null); const [msg, setMsg] = useState(""); const [e2, setE2] = useState("");
  useEffect(() => { if (data) setF({ name: data.name, address: data.address || "", country: data.country, currency: data.currency, timezone: data.timezone, tax_id: data.tax_id || "", gstin: data.gstin || "" }); }, [data]);
  if (err) return <Err msg={err} />;
  if (!f) return <p className="text-slate-500">Loading…</p>;
  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setF({ ...f, [k]: e.target.value });
  const save = async (ev: React.FormEvent) => { ev.preventDefault(); setMsg(""); setE2("");
    try { await api("/api/organizations/current", { method: "PUT", json: { ...f, address: f.address || null, tax_id: f.tax_id || null, gstin: f.gstin ? f.gstin.toUpperCase() : null } }); setMsg("Settings saved"); }
    catch (x: any) { setE2(x.message); } };
  const field = (k: string, label: string) => <label className="text-xs text-slate-600">{label}<input className={inputCls + " mt-0.5 block w-full text-slate-900"} value={f[k]} onChange={set(k)} /></label>;
  return (
    <div className="max-w-2xl space-y-4"><h1 className="text-xl font-semibold">Settings</h1>
      <Panel title="Business workspace"><form onSubmit={save} className="grid gap-3 sm:grid-cols-2">
        {field("name", "Business name")}{field("timezone", "Timezone (e.g. Asia/Kolkata)")}
        <label className="text-xs text-slate-600">Country<select className={inputCls + " mt-0.5 block w-full text-slate-900"} value={f.country} onChange={set("country")}>{["IN", "US", "GB", "DE", "FR"].map(c => <option key={c}>{c}</option>)}</select></label>
        <label className="text-xs text-slate-600">Currency<select className={inputCls + " mt-0.5 block w-full text-slate-900"} value={f.currency} onChange={set("currency")}>{["INR", "USD", "EUR", "GBP"].map(c => <option key={c}>{c}</option>)}</select></label>
        {field("tax_id", "Tax ID")}{field("gstin", "GSTIN (India)")}
        <label className="text-xs text-slate-600 sm:col-span-2">Address<textarea className={inputCls + " mt-0.5 block w-full text-slate-900"} rows={3} value={f.address} onChange={e => setF({ ...f, address: e.target.value })} /></label>
        <div className="sm:col-span-2"><Err msg={e2} />{msg && <p role="status" className="mb-2 text-sm text-green-700">{msg}</p>}<button className="rounded bg-accent px-3 py-2 text-sm text-white">Save settings</button>
          <p className="mt-2 text-xs text-slate-500">Plan: {data.plan}. Only owners and administrators can change these settings. Country controls which tax checks run on invoices.</p></div></form></Panel></div>
  );
}
