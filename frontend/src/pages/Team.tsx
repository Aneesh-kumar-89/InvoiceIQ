import { useState } from "react";
import { api } from "../api";
import { Err, Panel, inputCls, useLoad } from "../ui";

const ROLES = [["admin", "Administrator"], ["finance_manager", "Finance Manager"], ["accountant", "Accountant"], ["viewer", "Viewer"]];
export default function Team() {
  const { data, err, reload } = useLoad<any[]>(() => api("/api/team"));
  const [email, setEmail] = useState(""); const [role, setRole] = useState("accountant");
  const [token, setToken] = useState(""); const [e2, setE2] = useState("");
  const [acc, setAcc] = useState(""); const [e3, setE3] = useState(""); const [ok, setOk] = useState("");
  const invite = async (ev: React.FormEvent) => { ev.preventDefault(); setE2(""); setToken("");
    try { const r = await api("/api/team/invitations", { method: "POST", json: { email, role } }); setToken(r.invitation_token); setEmail(""); } catch (x: any) { setE2(x.message); } };
  const accept = async (ev: React.FormEvent) => { ev.preventDefault(); setE3(""); setOk("");
    try { const r = await api("/api/team/invitations/accept", { method: "POST", json: { token: acc } }); setOk(`Joined as ${r.role}. Reload to switch workspace.`); setAcc(""); } catch (x: any) { setE3(x.message); } };
  return (
    <div className="max-w-3xl space-y-4"><h1 className="text-xl font-semibold">Team</h1><Err msg={err} />
      <div className="overflow-x-auto rounded-xl border bg-white"><table className="w-full text-sm"><thead className="bg-slate-50 text-left text-slate-600"><tr>{["Name", "Email", "Role"].map(h => <th key={h} className="p-3 font-medium">{h}</th>)}</tr></thead>
        <tbody>{(data || []).map(m => <tr key={m.user_id} className="border-t"><td className="p-3">{m.full_name || "—"}</td><td className="p-3">{m.email}</td><td className="p-3">{m.role.replace("_", " ")}</td></tr>)}</tbody></table></div>
      <Panel title="Invite a teammate"><form onSubmit={invite} className="flex flex-wrap gap-2">
        <input aria-label="Email" type="email" required placeholder="name@company.com" className={inputCls + " flex-1"} value={email} onChange={e => setEmail(e.target.value)} />
        <select aria-label="Role" className={inputCls} value={role} onChange={e => setRole(e.target.value)}>{ROLES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
        <button className="rounded bg-accent px-3 py-2 text-sm text-white">Create invitation</button></form><Err msg={e2} />
        {token && <div className="mt-3 rounded bg-amber-50 p-3 text-sm text-amber-900">Email delivery is not set up. Send this one-time code to the invitee yourself; it is shown only now and expires in 7 days.<code className="mt-1 block break-all rounded bg-white p-2">{token}</code>
          <button className="mt-2 text-accent" onClick={() => { reload(); navigator.clipboard?.writeText(token); }}>Copy code</button></div>}</Panel>
      <Panel title="Accept an invitation"><form onSubmit={accept} className="flex gap-2">
        <input aria-label="Invitation code" required placeholder="Paste invitation code" className={inputCls + " flex-1"} value={acc} onChange={e => setAcc(e.target.value)} />
        <button className="rounded border bg-white px-3 py-2 text-sm">Join workspace</button></form><Err msg={e3} />{ok && <p role="status" className="mt-2 text-sm text-green-700">{ok}</p>}</Panel>
    </div>
  );
}
