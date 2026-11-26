import { Navigate, NavLink, Outlet, Route, Routes, useNavigate } from "react-router-dom";
import { BarChart3, Building2, FileUp, FileText, FileSpreadsheet, LayoutDashboard, LogOut, Receipt, Settings as Cog, Users, Bell, Search, CircleHelp } from "lucide-react";
import { useEffect, useState } from "react";
import { api, getOrg, isAuthed, setOrg, setToken } from "./api";
import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import Invoices from "./pages/Invoices";
import Upload from "./pages/Upload";
import Review from "./pages/Review";
import Suppliers from "./pages/Suppliers";
import Expenses from "./pages/Expenses";
import Reports from "./pages/Reports";
import Analytics from "./pages/Analytics";
import Team from "./pages/Team";
import Settings from "./pages/Settings";
import CreateInvoice from "./pages/CreateInvoice";

const NAV: [string, string, any][] = [["/", "Dashboard", LayoutDashboard], ["/invoices", "Invoices", FileText], ["/upload", "Upload Invoice", FileUp], ["/create-invoice", "Create Invoice", Receipt],
  ["/suppliers", "Suppliers", Building2], ["/expenses", "Expenses", Receipt], ["/reports", "Reports", FileSpreadsheet],
  ["/analytics", "Analytics", BarChart3], ["/team", "Team", Users], ["/settings", "Settings", Cog]];

function Shell() {
  const nav = useNavigate(); const [me, setMe] = useState<any>(null); const [loadingMe, setLoadingMe] = useState(true);
  useEffect(() => { api("/api/auth/me").then((user) => { const memberships = user.organizations || []; if (!memberships.some((o: any) => o.id === getOrg())) setOrg(memberships[0]?.id || ""); setMe(user); }).catch(() => nav("/login")).finally(() => setLoadingMe(false)); }, [nav]);
  if (!isAuthed()) return <Navigate to="/login" />;
  if (loadingMe) return <div className="loading-screen">Loading your workspace…</div>;
  if (!me) return <Navigate to="/login" />;
  if (me.organizations.length === 0) return <CreateWorkspace onDone={() => api("/api/auth/me").then((u) => { const memberships = u.organizations || []; if (memberships[0]) setOrg(memberships[0].id); setMe(u); })} />;
  const logout = async () => { await api("/api/auth/logout", { method: "POST" }).catch(() => {}); setToken(""); nav("/login"); };
  return <div className="app-shell">
    <aside className="sidebar">
      <div className="brand"><img src="/assets/invoiceiq-logo.svg" alt="InvoiceIQ logo"/><span>Invoice<span className="brand-accent">IQ</span></span></div>
      <div className="nav-caption">WORKSPACE</div><nav className="side-nav">{NAV.map(([to,label,Icon])=><NavLink key={to} to={to} end={to==="/"} className={({isActive})=>`nav-item ${isActive?"active":""}`}><Icon size={18}/><span>{label}</span></NavLink>)}</nav>
      <div className="sidebar-bottom"><button className="nav-item muted"><CircleHelp size={18}/>Help & Support</button><button className="nav-item muted" onClick={logout}><LogOut size={18}/>Sign out</button><div className="profile-mini"><div className="avatar">{(me.name||me.email||"U").slice(0,1).toUpperCase()}</div><div className="profile-info"><strong>{me.name||"Workspace user"}</strong><small>{me.email||"Account"}</small></div></div></div>
    </aside>
    <div className="main-column"><header className="topbar"><div className="breadcrumb"><span>Workspace</span><span className="crumb-slash">/</span><strong>Dashboard</strong></div><div className="top-actions"><label className="search-box"><Search size={16}/><input placeholder="Search invoices..."/></label><button className="icon-btn" aria-label="Notifications"><Bell size={18}/><i className="notification-dot"/></button>{me.organizations.length>1&&<select className="workspace-select" aria-label="Workspace" value={getOrg()} onChange={e=>{setOrg(e.target.value);location.reload();}}>{me.organizations.map((o:any)=><option key={o.id} value={o.id}>{o.name}</option>)}</select>}</div></header><main className="page-content"><Outlet context={{me}}/></main></div>
  </div>;
}
function CreateWorkspace({ onDone }: { onDone: () => void }) { const [name,setName]=useState("");const [country,setCountry]=useState("IN");const [currency,setCurrency]=useState("INR");const [err,setErr]=useState("");return <div className="workspace-create"><h1>Create your workspace</h1><p>Keep invoices organized by business.</p><input placeholder="Business name" value={name} onChange={e=>setName(e.target.value)}/><div className="create-row"><select value={country} onChange={e=>setCountry(e.target.value)}>{["IN","US","GB","DE","FR"].map(c=><option key={c}>{c}</option>)}</select><select value={currency} onChange={e=>setCurrency(e.target.value)}>{["INR","USD","EUR","GBP"].map(c=><option key={c}>{c}</option>)}</select></div>{err&&<p className="error-text">{err}</p>}<button className="primary-btn" disabled={!name.trim()} onClick={async()=>{try{const o=await api("/api/organizations",{method:"POST",json:{name,country,currency}});setOrg(o.id);onDone();}catch(e:any){setErr(e.message);}}}>Create workspace</button></div>}
export default function App(){return <Routes><Route path="/login" element={<Login/>}/><Route element={<Shell/>}><Route index element={<Dashboard/>}/><Route path="invoices" element={<Invoices/>}/><Route path="upload" element={<Upload/>}/><Route path="create-invoice" element={<CreateInvoice/>}/><Route path="invoices/:id" element={<Review/>}/><Route path="suppliers" element={<Suppliers/>}/><Route path="expenses" element={<Expenses/>}/><Route path="reports" element={<Reports/>}/><Route path="analytics" element={<Analytics/>}/><Route path="team" element={<Team/>}/><Route path="settings" element={<Settings/>}/></Route></Routes>}
