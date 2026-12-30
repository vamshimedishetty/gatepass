import {useEffect,useState} from 'react';
import {Link} from 'react-router-dom';
import {ScrollText} from 'lucide-react';
import {fetchAudit,fetchHistory,type AuditItem,type HistoryItem} from '../services/operationsService';
export default function AuditPage(){
  const [items,setItems]=useState<AuditItem[]>([]);
  const [history,setHistory]=useState<HistoryItem[]>([]);
  const [q,setQ]=useState('');const [error,setError]=useState('');
  const load=()=>{fetchAudit(q).then(setItems).catch(e=>setError(e.message));
    fetchHistory().then(setHistory).catch(()=>{});};
  useEffect(load,[]); // eslint-disable-line
  return <main className="mx-auto w-full max-w-5xl px-6 py-10">
    <Link to="/dashboard" className="text-sm font-semibold text-[#0891B2]">← Dashboard</Link>
    <h1 className="mt-2 flex items-center gap-2 text-3xl font-bold text-[#0B1220]"><ScrollText className="text-[#0891B2]"/> Audit log</h1>
    <p className="mt-1 text-sm text-[#52627A]">Who did what: manual admissions, QR revoke/reissue, team changes, entry-rule changes, exits and re-entries.</p>
    {error&&<p className="mt-4 rounded-lg bg-red-50 px-4 py-3 text-sm text-[#DC2626]">{error}</p>}
    <form className="mt-5 flex gap-3" onSubmit={e=>{e.preventDefault();load();}}>
      <input className="w-full rounded-lg border border-cyan-200 px-3 py-2 text-sm" placeholder="Search action, team, person…"
        value={q} onChange={e=>setQ(e.target.value)}/>
      <button className="rounded-lg bg-[#0891B2] px-4 py-2 text-sm font-semibold text-white">Search</button>
    </form>
    <section className="mt-6 overflow-x-auto cyber-card rounded-2xl border border-slate-200 bg-white shadow-sm">
      <table className="w-full text-left text-sm"><thead><tr className="border-b border-slate-200 text-[#52627A]">
        <th className="px-4 py-3">When (IST)</th><th className="px-4 py-3">Who</th><th className="px-4 py-3">Action</th><th className="px-4 py-3">Details</th></tr></thead>
      <tbody>{items.map(a=><tr key={a.id} className="border-b border-slate-100">
        <td className="whitespace-nowrap px-4 py-3">{a.created_at_ist}</td>
        <td className="px-4 py-3">{a.actor_name} <span className="text-[#52627A]">({a.actor_role})</span></td>
        <td className="px-4 py-3 font-semibold">{a.action}<span className="block font-normal text-[#52627A]">{a.entity}</span></td>
        <td className="px-4 py-3">{a.details}</td></tr>)}
        {items.length===0&&<tr><td colSpan={4} className="px-4 py-6 text-[#52627A]">No audit entries yet.</td></tr>}
      </tbody></table></section>
    <h2 className="mt-8 text-xl font-bold text-[#0B1220]">Exit / re-entry history</h2>
    <section className="mt-3 cyber-card rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      {history.length===0?<p className="text-sm text-[#52627A]">No exits or re-entries yet.</p>:
      <ul className="space-y-2 text-sm">{history.map(h=><li key={h.id}>
        <b className={h.event_type==='exit'?'text-[#F59E0B]':'text-[#16A34A]'}>{h.event_type==='exit'?'Exit':'Re-entry'}</b>
        {' '}{h.participant_name} · {h.team_name} ({h.registration_id}) · {h.created_at_ist} · by {h.volunteer_name}</li>)}</ul>}
    </section></main>;
}
