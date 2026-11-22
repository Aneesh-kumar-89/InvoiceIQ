import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";

const MAX_MB = 15;
export default function Upload() {
  const [busy, setBusy] = useState(false); const [res, setRes] = useState<any>(null); const [err, setErr] = useState("");
  const send = async (files: FileList | File[]) => {
    setErr(""); setRes(null);
    const list = Array.from(files).filter(f => { if (f.size > MAX_MB * 1048576) { setErr(`${f.name} is over ${MAX_MB} MB and was skipped.`); return false; } return true; });
    if (!list.length) return;
    const fd = new FormData(); list.forEach(f => fd.append("files", f)); setBusy(true);
    try { setRes(await api("/api/invoices/upload", { method: "POST", body: fd })); } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };
  return (
    <div className="max-w-2xl space-y-4"><h1 className="text-xl font-semibold">Upload invoice</h1>
      <label onDragOver={e => e.preventDefault()} onDrop={e => { e.preventDefault(); send(e.dataTransfer.files); }}
        className="flex h-40 cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed bg-white text-slate-600">
        <span>{busy ? "Uploading…" : "Drop PDF, JPG or PNG files here, or click to choose"}</span>
        <span className="text-xs text-slate-400">Up to {MAX_MB} MB each. Files are checked by content, not by name.</span>
        <input type="file" multiple accept=".pdf,.jpg,.jpeg,.png" className="sr-only" onChange={e => e.target.files && send(e.target.files)} /></label>
      {err && <p role="alert" className="text-red-600">{err}</p>}
      {res?.ai_warning && <p className="rounded bg-amber-50 p-3 text-sm text-amber-900">{res.ai_warning}</p>}
      {res && <ul className="divide-y rounded-xl border bg-white">{res.results.map((r: any, i: number) => <li key={i} className="flex justify-between p-3 text-sm">
        <span>{r.filename}</span>{r.ok ? <Link className="text-accent" to={`/invoices/${r.invoice_id}`}>Processing — open</Link> : <span className="text-red-600">{r.error}</span>}</li>)}</ul>}
    </div>
  );
}
