import {useCallback,useEffect,useState} from 'react';
import {Download,Mail,MessageCircle,QrCode,RefreshCw,Send} from 'lucide-react';
import {bulkGenerate,downloadBulkZip,getVerify,listDeliveries,resendEmail,sendAllEmail,whatsappLink} from '../services/distributionService';
import type {Delivery,VerifyOut} from '../types/distribution';
import {downloadTeamFoodPdf,foodWhatsappLink,resendFoodEmail} from '../services/foodService';

const badge=(s:string|null)=>!s?<span className="text-[#52627A]">not sent</span>:
 <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${s==='failed'||s==='skipped'?'bg-red-50 text-[#DC2626]':s==='mock_sent'?'bg-amber-50 text-[#F59E0B]':'bg-green-50 text-[#16A34A]'}`}>{s.replace('_',' ')}</span>;

export default function DistributionPage(){
 const [data,setData]=useState<VerifyOut|null>(null);
 const [deliveries,setDeliveries]=useState<Delivery[]>([]);
 const [busy,setBusy]=useState('');const [msg,setMsg]=useState('');const [error,setError]=useState('');
 const load=useCallback(async()=>{try{setData(await getVerify());setDeliveries(await listDeliveries())}catch(e){setError(e instanceof Error?e.message:'Load failed')}},[]);
 useEffect(()=>{load()},[load]);
 const run=async(key:string,fn:()=>Promise<string>)=>{setBusy(key);setError('');setMsg('');
  try{setMsg(await fn());await load()}catch(e){setError(e instanceof Error?e.message:'Failed')}finally{setBusy('')}};
 const mock=data?.mail_mode!=='smtp';
 return <main className="mx-auto w-full max-w-6xl px-6 py-10">
  <h1 className="text-3xl font-bold text-[#0B1220]">Pass Distribution</h1>
  <p className="mt-2 text-[#52627A]">Verify leaders, bulk-generate passes, then one-click email or manual WhatsApp. Passes go to team leaders only.</p>
  {data&&<div className={`mt-4 rounded-xl border px-4 py-3 text-sm font-semibold ${mock?'border-amber-200 bg-amber-50 text-[#92400E]':'border-green-200 bg-green-50 text-[#166534]'}`}>
   {mock?'MOCK MODE — emails are recorded only, nothing real is sent. Set MAIL_MODE=smtp in backend/.env to send for real.':'LIVE SMTP MODE — emails will really be sent to leaders.'}</div>}
  {data&&<div className="mt-6 grid gap-4 sm:grid-cols-4">
   {[['Teams',data.total_teams],['Ready email',data.ready_email],['Ready WhatsApp',data.ready_whatsapp],['Missing QR pass',data.missing_pass]].map(([k,v])=>
   <section key={k} className="cyber-card rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"><p className="text-sm text-[#52627A]">{k}</p><p className="mt-1 text-3xl font-bold">{v}</p></section>)}
  </div>}
  <div className="mt-6 flex flex-wrap gap-3">
   <button disabled={!!busy} onClick={()=>run('gen',async()=>{const r=await bulkGenerate();return `QR passes ready for ${r.total_teams} teams (${r.created} new).`})}
    className="flex items-center gap-2 rounded-lg bg-[#0891B2] px-4 py-2 font-semibold text-white disabled:opacity-50"><QrCode size={16}/> Generate QR for all teams</button>
   <button disabled={!!busy} onClick={()=>{if(confirm(mock?'Mock-send passes to all leaders? Nothing real will be sent.':'Send real emails to ALL team leaders now?'))
     run('send',async()=>{const r=await sendAllEmail();return `Email done: ${r.sent} sent, ${r.mock_sent} mock, ${r.failed} failed, ${r.skipped} skipped.`})}}
    className="flex items-center gap-2 rounded-lg bg-[#0B1220] px-4 py-2 font-semibold text-white disabled:opacity-50"><Send size={16}/> Send passes to all leaders</button>
   <button disabled={!!busy} onClick={()=>run('zip',async()=>{await downloadBulkZip();return 'Bulk ZIP downloaded (PNG + PDF per team + manifest).'})}
    className="flex items-center gap-2 rounded-lg border border-cyan-200 bg-white px-4 py-2 font-semibold disabled:opacity-50"><Download size={16}/> Bulk download ZIP</button>
   <button disabled={!!busy} onClick={load} className="flex items-center gap-2 rounded-lg border border-cyan-200 bg-white px-4 py-2 font-semibold"><RefreshCw size={16}/> Refresh</button>
  </div>
  {msg&&<p className="mt-4 rounded-lg bg-green-50 px-4 py-3 text-sm text-[#16A34A]">{msg}</p>}
  {error&&<p className="mt-4 rounded-lg bg-red-50 px-4 py-3 text-sm text-[#DC2626]">{error}</p>}
  <section className="mt-8 overflow-x-auto cyber-card rounded-2xl border border-slate-200 bg-white shadow-sm">
   <table className="w-full text-left text-sm"><thead className="bg-slate-50 text-[#52627A]"><tr>
    {['Team','Leader','Email status','WhatsApp status','Issues','Actions'].map(h=><th key={h} className="px-4 py-3 font-semibold">{h}</th>)}</tr></thead>
   <tbody>{data?.rows.map(r=><tr key={r.team_id} className="border-t border-slate-100">
    <td className="px-4 py-3"><b>{r.team_name}</b><br/><span className="text-[#52627A]">{r.registration_id} · {r.college} · {r.member_count} members{r.has_qr_pass?'':' · no QR yet'}</span></td>
    <td className="px-4 py-3">{r.leader_name}<br/><span className="text-[#52627A]">{r.leader_email??'no email'}<br/>{r.leader_phone??'no phone'}</span></td>
    <td className="px-4 py-3">{badge(r.email_status)}</td><td className="px-4 py-3">{badge(r.whatsapp_status)}</td>
    <td className="px-4 py-3 text-[#DC2626]">{r.issues.join('; ')||<span className="text-[#16A34A]">ready</span>}</td>
    <td className="px-4 py-3"><div className="flex gap-2">
     <button disabled={!!busy||!r.ready_email} title="Resend email" onClick={()=>run(`re${r.team_id}`,async()=>{const x=await resendEmail(r.team_id);return `${r.registration_id}: ${x.rows[0]?.status}`})}
      className="flex items-center gap-1 rounded-lg border border-cyan-200 px-2 py-1 font-semibold disabled:opacity-40"><Mail size={14}/> Resend</button>
     <button disabled={!!busy||!r.ready_email} title="Resend food passes email to leader" onClick={()=>run(`fre${r.team_id}`,async()=>{const x=await resendFoodEmail(r.team_id);return `${r.registration_id} food: ${x.rows[0]?.status}`})}
      className="flex items-center gap-1 rounded-lg border border-orange-200 px-2 py-1 font-semibold disabled:opacity-40"><Mail size={14}/> Food mail</button>
     <button disabled={!!busy||!r.ready_whatsapp} title="Open WhatsApp with food passes message (attach food PDF before sending)"
      onClick={()=>run(`fwa${r.team_id}`,async()=>{const x=await foodWhatsappLink(r.team_id);window.open(x.wa_link,'_blank');return `Food WhatsApp opened for ${r.registration_id}. Attach the food PDF before sending.`})}
      className="flex items-center gap-1 rounded-lg border border-orange-200 px-2 py-1 font-semibold disabled:opacity-40"><MessageCircle size={14}/> Food WA</button>
     <button disabled={!!busy} title="Download member food passes PDF" onClick={()=>run(`fpdf${r.team_id}`,async()=>{await downloadTeamFoodPdf(r.team_id,r.registration_id);return `${r.registration_id} food PDF downloaded.`})}
      className="flex items-center gap-1 rounded-lg border border-orange-200 px-2 py-1 font-semibold disabled:opacity-40"><Download size={14}/> Food PDF</button>
     <button disabled={!!busy||!r.ready_whatsapp} title="Open WhatsApp with message (attach pass PNG/PDF before sending)"
      onClick={()=>run(`wa${r.team_id}`,async()=>{const x=await whatsappLink(r.team_id);window.open(x.wa_link,'_blank');return `WhatsApp opened for ${r.registration_id}. Attach the pass file before sending.`})}
      className="flex items-center gap-1 rounded-lg border border-cyan-200 px-2 py-1 font-semibold disabled:opacity-40"><MessageCircle size={14}/> WhatsApp</button>
    </div></td></tr>)}</tbody></table>
   {data&&data.rows.length===0&&<p className="px-4 py-6 text-[#52627A]">No teams yet. Import Excel first.</p>}
  </section>
  <h2 className="mt-10 text-xl font-bold">Delivery history</h2>
  <section className="mt-3 overflow-x-auto cyber-card rounded-2xl border border-slate-200 bg-white shadow-sm">
   <table className="w-full text-left text-sm"><thead className="bg-slate-50 text-[#52627A]"><tr>
    {['Time','Team','Channel','Recipient','Status','By'].map(h=><th key={h} className="px-4 py-3 font-semibold">{h}</th>)}</tr></thead>
   <tbody>{deliveries.map(d=><tr key={d.id} className="border-t border-slate-100">
    <td className="px-4 py-2">{new Date(d.created_at).toLocaleString('en-IN',{timeZone:'Asia/Kolkata'})}</td>
    <td className="px-4 py-2">{d.registration_id}</td><td className="px-4 py-2 capitalize">{d.channel}</td>
    <td className="px-4 py-2">{d.recipient||'-'}{d.last_error&&<span className="block text-[#DC2626]">{d.last_error}</span>}</td>
    <td className="px-4 py-2">{badge(d.status)}</td><td className="px-4 py-2">{d.actor_name}</td></tr>)}</tbody></table>
   {deliveries.length===0&&<p className="px-4 py-6 text-[#52627A]">No deliveries yet.</p>}
  </section>
 </main>;
}
