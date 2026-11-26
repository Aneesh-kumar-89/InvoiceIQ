import { useEffect, useMemo, useState } from "react";
import { api, blobUrl } from "../api";

type Item = { description: string; quantity: string; unit: string; unit_price: string; discount: string; tax_rate: string };
const blankItem = (): Item => ({ description: "", quantity: "1", unit: "unit", unit_price: "0", discount: "0", tax_rate: "18" });
const today = new Date().toISOString().slice(0, 10);
const currencies = ["INR", "USD", "EUR", "GBP", "AED", "CAD", "AUD", "SGD", "JPY"];

export default function CreateInvoice() {
  const [sellerName, setSellerName] = useState(""); const [sellerAddress, setSellerAddress] = useState("");
  const [sellerGstin, setSellerGstin] = useState(""); const [sellerState, setSellerState] = useState("");
  const [sellerCountry, setSellerCountry] = useState("IN"); const [sellerEmail, setSellerEmail] = useState("");
  const [customerName, setCustomerName] = useState(""); const [customerAddress, setCustomerAddress] = useState("");
  const [customerGstin, setCustomerGstin] = useState(""); const [customerState, setCustomerState] = useState("");
  const [customerCountry, setCustomerCountry] = useState("IN"); const [customerEmail, setCustomerEmail] = useState("");
  const [invoiceDate, setInvoiceDate] = useState(today); const [dueDate, setDueDate] = useState("");
  const [invoiceNumber, setInvoiceNumber] = useState(""); const [currency, setCurrency] = useState("INR");
  const [taxMode, setTaxMode] = useState("india_gst"); const [taxLabel, setTaxLabel] = useState("Tax");
  const [notes, setNotes] = useState(""); const [items, setItems] = useState<Item[]>([blankItem()]);
  const [saving, setSaving] = useState(false); const [error, setError] = useState(""); const [created, setCreated] = useState<any>(null);
  const [recent, setRecent] = useState<any[]>([]);
  const refresh = () => api("/api/sales-invoices").then((r:any) => setRecent(r.items || [])).catch(() => {});
  useEffect(() => { refresh(); }, []);
  const totals = useMemo(() => {
    const subtotal = items.reduce((s,x) => s + Math.max(0, Number(x.quantity)||0) * Math.max(0, Number(x.unit_price)||0), 0);
    const discount = items.reduce((s,x) => s + Math.max(0, Number(x.discount)||0), 0);
    const taxable = Math.max(0, subtotal-discount);
    const tax = items.reduce((s,x) => s + Math.max(0, (Number(x.quantity)||0)*(Number(x.unit_price)||0)-(Number(x.discount)||0)) * Math.max(0,Number(x.tax_rate)||0)/100, 0);
    return { subtotal, discount, taxable, tax, total: taxable + tax };
  }, [items]);
  const setItem = (i:number, patch:Partial<Item>) => setItems(old => old.map((x,n)=>n===i?{...x,...patch}:x));
  const download = async (id:string, name:string) => {
    const url = await blobUrl(`/api/sales-invoices/${id}/pdf`);
    const a = document.createElement("a"); a.href=url; a.download=`${name}.pdf`; a.click(); URL.revokeObjectURL(url);
  };
  const submit = async () => {
    setError(""); setSaving(true);
    try {
      const result = await api("/api/sales-invoices", { method:"POST", json:{
        invoice_number: invoiceNumber || null, invoice_date: invoiceDate, due_date: dueDate || null, currency,
        seller_name:sellerName, seller_address:sellerAddress || null, seller_email:sellerEmail || null,
        seller_gstin:sellerGstin || null, seller_country:sellerCountry, seller_state_code:sellerState || null,
        customer_name:customerName, customer_address:customerAddress || null, customer_email:customerEmail || null,
        customer_gstin:customerGstin || null, customer_country:customerCountry, customer_state_code:customerState || null,
        tax_mode:taxMode, tax_label:taxLabel, notes:notes || null, line_items:items.map(x=>({...x, unit:x.unit || null}))
      }});
      setCreated(result); refresh();
    } catch(e:any) { setError(e.message || "Could not create invoice"); }
    finally { setSaving(false); }
  };
  const field = (label:string, value:string, onChange:(v:string)=>void, placeholder="", type="text") =>
    <label className="grid gap-1 text-sm text-slate-300">{label}<input type={type} className="rounded-lg border border-slate-600 bg-slate-900 px-3 py-2 text-white" value={value} placeholder={placeholder} onChange={e=>onChange(e.target.value)}/></label>;
  const money = (v:number) => `${currency} ${v.toFixed(2)}`;
  return <div className="space-y-6 text-slate-100">
    <div className="flex flex-wrap items-center justify-between gap-3"><div><p className="text-xs uppercase tracking-widest text-violet-300">Sales invoicing</p><h1 className="text-2xl font-semibold">Create Invoice</h1><p className="mt-1 text-sm text-slate-400">Create a customer invoice without changing supplier invoice processing.</p></div></div>
    {created && <div className="rounded-xl border border-emerald-700 bg-emerald-950/40 p-4"><strong>Invoice {created.invoice_number} created.</strong><div className="mt-3 flex gap-2"><button className="primary-btn" onClick={()=>download(created.id,created.invoice_number)}>Download PDF</button><button className="secondary-btn" onClick={()=>{setCreated(null);setItems([blankItem()]);setCustomerName("");setCustomerAddress("");setCustomerEmail("");setCustomerGstin("");setCustomerState("");setNotes("");}}>Create another</button></div></div>}
    <section className="grid gap-4 lg:grid-cols-2">
      <div className="panel space-y-3"><h2 className="font-semibold">Your business</h2>{field("Business / seller name",sellerName,setSellerName)}{field("Address",sellerAddress,setSellerAddress)}<div className="grid gap-3 sm:grid-cols-2">{field("Email",sellerEmail,setSellerEmail)}{field("GSTIN / Tax ID",sellerGstin,setSellerGstin)}</div><div className="grid gap-3 sm:grid-cols-2">{field("Country code",sellerCountry,setSellerCountry,"IN")}{field("State code (GST)",sellerState,setSellerState,"e.g. 36")}</div></div>
      <div className="panel space-y-3"><h2 className="font-semibold">Customer</h2>{field("Customer / business name",customerName,setCustomerName)}{field("Billing address",customerAddress,setCustomerAddress)}<div className="grid gap-3 sm:grid-cols-2">{field("Email",customerEmail,setCustomerEmail)}{field("GSTIN / Tax ID",customerGstin,setCustomerGstin)}</div><div className="grid gap-3 sm:grid-cols-2">{field("Country code",customerCountry,setCustomerCountry,"IN")}{field("State code (GST)",customerState,setCustomerState,"e.g. 36")}</div></div>
    </section>
    <section className="panel space-y-4"><h2 className="font-semibold">Invoice details</h2><div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">{field("Invoice number (optional)",invoiceNumber,setInvoiceNumber,"Auto-generated")}{field("Invoice date",invoiceDate,setInvoiceDate,"","date")}{field("Due date",dueDate,setDueDate,"","date")}<label className="grid gap-1 text-sm text-slate-300">Currency<select className="rounded-lg border border-slate-600 bg-slate-900 px-3 py-2 text-white" value={currency} onChange={e=>setCurrency(e.target.value)}>{currencies.map(c=><option key={c}>{c}</option>)}</select></label></div>
      <div className="grid gap-3 sm:grid-cols-2"><label className="grid gap-1 text-sm text-slate-300">Tax treatment<select className="rounded-lg border border-slate-600 bg-slate-900 px-3 py-2 text-white" value={taxMode} onChange={e=>setTaxMode(e.target.value)}><option value="india_gst">India GST</option><option value="international">International tax</option><option value="none">No tax</option></select></label>{taxMode==="international" && field("Tax label",taxLabel,setTaxLabel,"VAT / Sales tax")}</div>
    </section>
    <section className="panel space-y-4"><div className="flex items-center justify-between"><h2 className="font-semibold">Products and services</h2><button className="secondary-btn" onClick={()=>setItems(x=>[...x,blankItem()])}>+ Add line</button></div>
      {items.map((x,i)=><div key={i} className="grid gap-2 rounded-lg border border-slate-700 p-3 md:grid-cols-12"><label className="grid gap-1 text-xs text-slate-400 md:col-span-4">Description<input className="rounded border border-slate-600 bg-slate-900 p-2 text-sm text-white" value={x.description} onChange={e=>setItem(i,{description:e.target.value})}/></label>{(["quantity","unit","unit_price","discount","tax_rate"] as const).map(k=><label key={k} className="grid gap-1 text-xs capitalize text-slate-400 md:col-span-1">{k.replace("_"," ")}<input className="w-full rounded border border-slate-600 bg-slate-900 p-2 text-sm text-white" value={x[k]} onChange={e=>setItem(i,{[k]:e.target.value})}/></label>)}<div className="flex items-end md:col-span-1"><button className="rounded border border-red-800 px-3 py-2 text-xs text-red-300" disabled={items.length===1} onClick={()=>setItems(old=>old.filter((_,n)=>n!==i))}>Remove</button></div></div>)}
      <div className="ml-auto max-w-sm space-y-2 border-t border-slate-700 pt-3 text-sm"><div className="flex justify-between"><span>Subtotal</span><span>{money(totals.subtotal)}</span></div><div className="flex justify-between"><span>Discount</span><span>-{money(totals.discount)}</span></div><div className="flex justify-between"><span>Estimated tax</span><span>{money(taxMode==="none"?0:totals.tax)}</span></div><div className="flex justify-between border-t border-slate-700 pt-2 text-base font-semibold"><span>Estimated total</span><span>{money(totals.taxable+(taxMode==="none"?0:totals.tax))}</span></div></div>
      {field("Notes / payment terms",notes,setNotes,"")}
      {error && <p role="alert" className="text-sm text-red-400">{error}</p>}
      <button className="primary-btn" disabled={saving || !sellerName.trim() || !customerName.trim() || items.some(x=>!x.description.trim() || Number(x.quantity)<=0 || Number(x.unit_price)<0)} onClick={submit}>{saving?"Creating…":"Create invoice"}</button>
    </section>
    <section className="panel"><h2 className="mb-3 font-semibold">Recently created invoices</h2>{recent.length===0?<p className="text-sm text-slate-400">No sales invoices yet.</p>:<div className="space-y-2">{recent.slice(0,8).map(x=><div key={x.id} className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 py-2 text-sm"><div><strong>{x.invoice_number}</strong><span className="ml-3 text-slate-400">{x.customer_name}</span></div><div className="flex items-center gap-3"><span>{x.currency} {x.total_amount}</span><button className="secondary-btn" onClick={()=>download(x.id,x.invoice_number)}>PDF</button></div></div>)}</div>}</section>
  </div>;
}
