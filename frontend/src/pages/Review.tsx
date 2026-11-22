import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api, blobUrl } from "../api";

const FIELDS: [string, string][] = [["invoice_number", "Invoice number"], ["invoice_date", "Invoice date"], ["due_date", "Due date"],
  ["supplier_name", "Supplier"], ["supplier_gstin", "Supplier GSTIN"], ["supplier_contact", "Supplier contact"], ["customer_name", "Customer"], ["customer_gstin", "Customer GSTIN"],
  ["currency", "Currency"], ["subtotal", "Subtotal"], ["taxable_amount", "Taxable amount"], ["cgst", "CGST"], ["sgst", "SGST"], ["igst", "IGST"],
  ["total_tax", "Total tax"], ["total_amount", "Total amount"], ["amount_payable", "Amount payable"], ["notes", "Notes"]];

export default function Review() {
  const { id } = useParams(); const [inv, setInv] = useState<any>(null); const [form, setForm] = useState<any>({});
  const [doc, setDoc] = useState(""); const [msg, setMsg] = useState(""); const [ack, setAck] = useState(false);
  const load = async () => { const d = await api(`/api/invoices/${id}`); setInv(d); setForm(d); return d; };
  useEffect(() => { let t: any; (async () => {
    const d = await load();
    if (["uploaded", "processing"].includes(d.status)) t = setTimeout(function poll() { load().then(x => { if (["uploaded", "processing"].includes(x.status)) t = setTimeout(poll, 2000); }); }, 2000);
    blobUrl(`/api/invoices/${id}/document`).then(setDoc).catch(() => {});
  })().catch(e => setMsg(e.message)); return () => clearTimeout(t); }, [id]);
  if (!inv) return <p className="text-slate-500">{msg || "Loading…"}</p>;
  const mime = doc && inv.filename?.toLowerCase().endsWith(".pdf");
  const save = async () => { try { const body: any = {}; FIELDS.forEach(([k]) => { if (form[k] !== inv[k]) body[k] = form[k]; }); setInv(await api(`/api/invoices/${id}`, { method: "PUT", json: body })); await load(); setMsg("Saved"); } catch (e: any) { setMsg(e.message); } };
  const decide = async (d: "approve" | "reject") => { try { await api(`/api/invoices/${id}/${d}`, { method: "POST", json: { acknowledge_warnings: ack } }); await load(); setMsg(d === "approve" ? "Approved" : "Rejected"); } catch (e: any) { setMsg(e.message); } };
  const issues = inv.validation?.issues || [], dups = inv.validation?.duplicates || [];
  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <div className="h-[70vh] overflow-auto rounded-xl border bg-white">{doc ? (mime ? <iframe title="Invoice" src={doc} sandbox="" className="h-full w-full" /> : <img alt="Invoice" src={doc} className="w-full" />) : <p className="p-4 text-slate-500">Preview unavailable.</p>}</div>
      <div className="space-y-3">
        <div className="flex items-center justify-between"><h1 className="text-xl font-semibold">{inv.invoice_number || inv.filename}</h1><span className="rounded bg-slate-100 px-2 py-0.5 text-sm">{inv.status.replace("_", " ")}</span></div>
        {inv.extraction?.simulated && <p className="rounded bg-amber-50 p-3 text-sm text-amber-900">These values are simulated demo data, not read from your document. Replace them before approving.</p>}
        {inv.extraction?.warnings?.map((w: string, i: number) => <p key={i} className="rounded bg-amber-50 p-2 text-sm text-amber-900">{w}</p>)}
        {dups.length > 0 && <div className="rounded border border-amber-300 bg-amber-50 p-3 text-sm"><b>Possible duplicate</b>{dups.map((d: any) => <div key={d.invoice_id}>{d.reasons.join("; ")} ({d.confidence})</div>)}</div>}
        {issues.length > 0 && <ul className="space-y-1 rounded border bg-white p-3 text-sm">{issues.map((x: any, i: number) => <li key={i} className={x.severity === "error" ? "text-red-700" : "text-amber-800"}>{x.message}</li>)}</ul>}
        <div className="grid grid-cols-2 gap-2 rounded-xl border bg-white p-3">{FIELDS.map(([k, label]) => <label key={k} className="text-xs text-slate-600">{label}
          {inv.extraction?.confidence?.[k] != null && <span className="ml-1 text-slate-400">({Math.round(inv.extraction.confidence[k] * 100)}%)</span>}
          <input className="mt-0.5 w-full rounded border p-1.5 text-sm text-slate-900" value={form[k] ?? ""} onChange={e => setForm({ ...form, [k]: e.target.value })} disabled={inv.status === "approved"} /></label>)}</div>
        <div className="flex flex-wrap items-center gap-2">
          <button className="rounded border bg-white px-3 py-2 text-sm" onClick={save} disabled={inv.status === "approved"}>Save changes</button>
          <label className="flex items-center gap-1 text-sm"><input type="checkbox" checked={ack} onChange={e => setAck(e.target.checked)} />I reviewed the warnings above</label>
          <button className="rounded bg-accent px-3 py-2 text-sm text-white disabled:opacity-40" disabled={inv.status !== "pending_review"} onClick={() => decide("approve")}>Approve</button>
          <button className="rounded bg-red-600 px-3 py-2 text-sm text-white disabled:opacity-40" disabled={inv.status !== "pending_review"} onClick={() => decide("reject")}>Reject</button></div>
        {msg && <p role="status" className="text-sm">{msg}</p>}
      </div>
    </div>
  );
}
