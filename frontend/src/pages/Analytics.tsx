import { useState } from "react";
import { api } from "../api";
import { Empty, Err, Panel, fmtMap, inputCls, useLoad } from "../ui";

export default function Analytics() {
  const [from, setFrom] = useState(""); const [to, setTo] = useState("");
  const q = (() => { const p = new URLSearchParams(); from && p.set("date_from", from); to && p.set("date_to", to); const s = p.toString(); return s ? `?${s}` : ""; })();
  const { data, err, loading } = useLoad(async () => {
    const [o, m, s] = await Promise.all([api(`/api/analytics/overview${q}`), api(`/api/analytics/monthly${q}`), api(`/api/analytics/suppliers${q}`)]);
    return { o, m, s };
  }, [q]);
  const o = data?.o, max = Math.max(1, ...Object.values<number>(o?.by_status || {}));
  const mmax = Math.max(1, ...(data?.m || []).map((x: any) => x.count));
  return (
    <div className="space-y-4"><div className="flex flex-wrap items-end gap-2"><h1 className="mr-auto text-xl font-semibold">Analytics</h1>
      <label className="text-xs text-slate-600">From<input type="date" className={inputCls + " ml-1"} value={from} onChange={e => setFrom(e.target.value)} /></label>
      <label className="text-xs text-slate-600">To<input type="date" className={inputCls + " ml-1"} value={to} onChange={e => setTo(e.target.value)} /></label></div>
      <Err msg={err} />{loading && !data && <p className="text-slate-500">Loading…</p>}
      {o && <>
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-3">
          <Panel title="Processing success rate">{o.processing_success_rate == null ? <Empty>No processed invoices yet.</Empty> : <p className="text-2xl font-semibold">{(o.processing_success_rate * 100).toFixed(1)}%</p>}</Panel>
          <Panel title="Pending invoice value"><p className="text-sm">{fmtMap(o.pending_value_by_currency)}</p></Panel>
          <Panel title="Approved + pending value"><p className="text-sm">{fmtMap(o.value_by_currency)}</p></Panel></div>
        <Panel title="Status distribution">{o.total_invoices === 0 ? <Empty>No invoices in this range.</Empty> : Object.entries<number>(o.by_status).map(([s, n]) =>
          <div key={s} className="mb-1 flex items-center gap-2 text-sm"><span className="w-32">{s.replace("_", " ")}</span><div className="h-4 rounded bg-accent" style={{ width: `${(n / max) * 60}%` }} /><span>{n}</span></div>)}</Panel>
        <Panel title="Monthly invoice volume and value">{data!.m.length === 0 ? <Empty>No dated invoices in this range.</Empty> :
          <table className="w-full text-sm"><tbody>{data!.m.map((x: any) => <tr key={x.month} className="border-t first:border-0"><td className="w-24 py-1">{x.month}</td>
            <td><div className="h-3 rounded bg-accent" style={{ width: `${(x.count / mmax) * 100}%` }} /></td><td className="w-10 text-right">{x.count}</td><td className="pl-3 text-right">{fmtMap(x.value_by_currency)}</td></tr>)}</tbody></table>}</Panel>
        <Panel title="Supplier totals (approved invoices)">{data!.s.length === 0 ? <Empty>No approved invoices yet.</Empty> :
          <table className="w-full text-sm"><tbody>{data!.s.map((x: any) => <tr key={x.supplier} className="border-t first:border-0"><td className="py-1">{x.supplier}</td><td className="text-right">{x.count}</td><td className="pl-3 text-right">{fmtMap(x.value_by_currency)}</td></tr>)}</tbody></table>}</Panel>
        <p className="text-xs text-slate-500">Charts are simple bars drawn from live API data. Currencies are shown separately, never summed.</p></>}
    </div>
  );
}
