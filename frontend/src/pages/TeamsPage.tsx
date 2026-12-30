import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Download, Plus, QrCode, Trash2, Users } from 'lucide-react';
import { addParticipant, cancelTeam, createTeam, deleteTeam, downloadQrPass, generateQrPass, listTeams, qrPassObjectUrl, reactivateTeam, reissueQr, removeParticipant, replaceLeader, revokeQr, updateTeam } from '../services/teamService';
import { bulkGenerateQr } from '../services/importService';
import { setTeamNote } from '../services/commsService';
import type { ParticipantInput, Team } from '../types/team';
function PassImage({teamId,name}:{teamId:number;name:string}){
  const [src,setSrc]=useState('');
  useEffect(()=>{let live=true;qrPassObjectUrl(teamId).then(u=>{if(live)setSrc(u)}).catch(()=>{});
    return ()=>{live=false}},[teamId]);
  return src?<img src={src} alt={`Entry pass for ${name}`} className="w-40 rounded-lg border border-slate-200"/>
    :<div className="flex h-40 w-40 items-center justify-center rounded-lg border border-slate-200 text-xs text-[#52627A]">Loading pass…</div>;
}
const blank=():ParticipantInput=>({name:'',email:'',phone:'',is_leader:false});
export default function TeamsPage(){
  const [teams,setTeams]=useState<Team[]>([]);
  const [registrationId,setRegistrationId]=useState('');
  const [name,setName]=useState(''); const [college,setCollege]=useState('');
  const [members,setMembers]=useState<ParticipantInput[]>([{...blank(),is_leader:true}]);
  const [error,setError]=useState(''); const [saving,setSaving]=useState(false);
  const [generatingId,setGeneratingId]=useState<number|null>(null);
  async function genPass(teamId:number){setError('');setGeneratingId(teamId);
    try{await generateQrPass(teamId);await load();}
    catch(err){setError(err instanceof Error?err.message:'Failed')}finally{setGeneratingId(null)}}
  const load=()=>listTeams().then(setTeams).catch(e=>setError(e.message));
  useEffect(()=>{load()},[]);
  const setMember=(i:number,patch:Partial<ParticipantInput>)=>setMembers(ms=>ms.map((m,j)=>j===i?{...m,...patch}:patch.is_leader?{...m,is_leader:false}:m));
  async function submit(e:React.FormEvent){e.preventDefault();setError('');setSaving(true);
    try{await createTeam({registration_id:registrationId,name,college,participants:members.map(m=>({...m,email:m.email||null,phone:m.phone||null}))});
      setRegistrationId('');setName('');setCollege('');setMembers([{...blank(),is_leader:true}]);await load();
    }catch(err){setError(err instanceof Error?err.message:'Failed')}finally{setSaving(false)}}
  const input="w-full rounded-lg border border-cyan-200 px-3 py-2 text-sm";
  return <main className="mx-auto w-full max-w-5xl px-6 py-10">
    <Link to="/" className="text-sm font-semibold text-[#0891B2]">← Home</Link>
    <h1 className="mt-2 flex items-center gap-2 text-3xl font-bold text-[#0B1220]"><Users className="text-[#0891B2]"/> Teams</h1>
    <p className="mt-1 text-sm text-[#52627A]">Add teams manually or via Import, generate QR passes per team or for all teams at once.</p>
    {error&&<p className="mt-4 rounded-lg bg-red-50 px-4 py-3 text-sm text-[#DC2626]">{error}</p>}
    <div className="mt-4 flex flex-wrap gap-3">
      <Link to="/import" className="rounded-lg border border-cyan-200 bg-white px-4 py-2 text-sm font-semibold">Import Excel / CSV</Link>
      <Link to="/scanner" className="rounded-lg border border-cyan-200 bg-white px-4 py-2 text-sm font-semibold">Scanner</Link>
      <button type="button" disabled={generatingId!==null} onClick={async()=>{setError('');setGeneratingId(-1);try{const r=await bulkGenerateQr();await load();alert(`QR passes ready for all ${r.total_teams} teams (${r.created} new, ${r.already_existing} already had one).`)}catch(err){setError(err instanceof Error?err.message:'Failed')}finally{setGeneratingId(null)}}}
        className="flex items-center gap-1 rounded-lg bg-[#0891B2] px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">
        <QrCode size={16}/> {generatingId===-1?'Generating…':'Generate QR for all teams'}</button>
    </div>
    <form onSubmit={submit} className="mt-6 cyber-card rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="grid gap-3 sm:grid-cols-3">
        <input className={input} placeholder="Registration ID" value={registrationId} onChange={e=>setRegistrationId(e.target.value)} required/>
        <input className={input} placeholder="Team name" value={name} onChange={e=>setName(e.target.value)} required/>
        <input className={input} placeholder="College" value={college} onChange={e=>setCollege(e.target.value)} required/>
      </div>
      <div className="mt-4 space-y-3">{members.map((m,i)=><div key={i} className="grid items-center gap-3 sm:grid-cols-[1fr_1fr_1fr_auto_auto]">
        <input className={input} placeholder={`Member ${i+1} name`} value={m.name} onChange={e=>setMember(i,{name:e.target.value})} required/>
        <input className={input} placeholder="Email (optional)" value={m.email} onChange={e=>setMember(i,{email:e.target.value})}/>
        <input className={input} placeholder="Phone (optional)" value={m.phone} onChange={e=>setMember(i,{phone:e.target.value})}/>
        <label className="flex items-center gap-1 text-sm"><input type="radio" name="leader" checked={m.is_leader} onChange={()=>setMember(i,{is_leader:true})}/> Leader</label>
        <button type="button" aria-label="Remove member" disabled={members.length===1} onClick={()=>setMembers(ms=>ms.filter((_,j)=>j!==i))} className="text-[#DC2626] disabled:opacity-30"><Trash2 size={18}/></button>
      </div>)}</div>
      <div className="mt-4 flex gap-3">
        <button type="button" disabled={members.length>=4} onClick={()=>setMembers(ms=>[...ms,blank()])} className="flex items-center gap-1 rounded-lg border border-cyan-200 px-3 py-2 text-sm disabled:opacity-40"><Plus size={16}/> Add member</button>
        <button disabled={saving} className="rounded-lg bg-[#0891B2] px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">{saving?'Saving…':'Save team'}</button>
      </div>
    </form>
    <section className="mt-8 space-y-3">{teams.length===0?<p className="text-sm text-[#52627A]">No teams yet.</p>:teams.map(t=>
      <article key={t.id} className="cyber-card rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="font-semibold text-[#0B1220]">{t.name} <span className="text-sm font-normal text-[#52627A]">({t.registration_id}) · {t.college}</span>
          {t.status==='cancelled'&&<span className="ml-2 rounded-full bg-red-100 px-2 py-0.5 text-xs font-bold text-[#DC2626]">CANCELLED</span>}</h2>
        {t.admin_note&&<p className="mt-2 rounded-lg bg-red-50 px-3 py-2 text-sm font-semibold text-[#DC2626]">Admin note (volunteer sees on scan): {t.admin_note}</p>}
        <ul className="mt-2 space-y-1 text-sm text-[#52627A]">{t.participants.map(p=><li key={p.id} className="flex flex-wrap items-center gap-2">
          <span>{p.name}{p.is_leader?' — Leader':''}</span>
          {!p.is_leader&&<button type="button" className="text-xs font-semibold text-[#0891B2]"
            onClick={async()=>{try{await replaceLeader(t.id,p.id);await load();}catch(e){setError(e instanceof Error?e.message:'Failed')}}}>Make leader</button>}
          <button type="button" className="text-xs font-semibold text-[#DC2626]"
            onClick={async()=>{if(!confirm(`Remove ${p.name} from ${t.name}?`))return;try{await removeParticipant(t.id,p.id);await load();}catch(e){setError(e instanceof Error?e.message:'Failed')}}}>Remove</button>
        </li>)}</ul>
        <div className="mt-3 flex flex-wrap gap-2 text-sm">
          <button type="button" className="rounded-lg border border-cyan-200 px-3 py-1.5 font-semibold"
            onClick={async()=>{const name=prompt('Team name',t.name);if(!name)return;const college=prompt('College',t.college);if(!college)return;
              try{await updateTeam(t.id,{name,college});await load();}catch(e){setError(e instanceof Error?e.message:'Failed')}}}>Edit team</button>
          <button type="button" disabled={t.participants.length>=4} className="rounded-lg border border-cyan-200 px-3 py-1.5 font-semibold disabled:opacity-40"
            onClick={async()=>{const name=prompt('New member name');if(!name)return;
              try{await addParticipant(t.id,{name});await load();}catch(e){setError(e instanceof Error?e.message:'Failed')}}}>Add member</button>
          {t.status==='cancelled'
            ?<button type="button" className="rounded-lg border border-green-300 px-3 py-1.5 font-semibold text-[#16A34A]"
              onClick={async()=>{await reactivateTeam(t.id);await load();}}>Reactivate</button>
            :<button type="button" className="rounded-lg border border-amber-300 px-3 py-1.5 font-semibold text-[#92400E]"
              onClick={async()=>{if(!confirm(`Cancel registration of ${t.name}? QR stops working.`))return;await cancelTeam(t.id);await load();}}>Cancel registration</button>}
          <button type="button" className="rounded-lg border border-red-300 px-3 py-1.5 font-semibold text-[#DC2626]"
            onClick={async()=>{if(!confirm(`Delete team ${t.name} permanently?`))return;await deleteTeam(t.id);await load();}}>Delete team</button>
          <button type="button" className="rounded-lg border border-blue-300 px-3 py-1.5 font-semibold text-[#0891B2]"
            onClick={async()=>{const note=prompt('Admin note shown to volunteer on QR scan (empty clears)',t.admin_note??'');if(note===null)return;
              try{await setTeamNote(t.id,note);await load();}catch(e){setError(e instanceof Error?e.message:'Failed')}}}>Set team note</button>
        </div>
        <div className="mt-4 border-t border-slate-100 pt-4">
          {t.qr_pass ? <div className="flex flex-wrap items-start gap-4">
            <PassImage teamId={t.id} name={t.name}/>
            <div className="space-y-2">
              <p className="flex items-center gap-1 text-sm font-semibold text-[#16A34A]"><QrCode size={16}/> QR pass active</p>
              <p className="max-w-xs text-sm text-[#52627A]">One pass for the whole team. Send it to the leader; members are verified individually at the gate.</p>
              <div className="flex gap-2">
                <button type="button" onClick={()=>downloadQrPass(t.id,'png',t.registration_id)} className="flex items-center gap-1 rounded-lg border border-cyan-200 px-3 py-2 text-sm"><Download size={16}/> PNG</button>
                <button type="button" onClick={()=>downloadQrPass(t.id,'pdf',t.registration_id)} className="flex items-center gap-1 rounded-lg border border-cyan-200 px-3 py-2 text-sm"><Download size={16}/> PDF</button>
                <button type="button" className="rounded-lg border border-amber-300 px-3 py-2 text-sm font-semibold text-[#92400E]"
                  onClick={async()=>{if(!confirm('Reissue QR? Old pass stops working immediately.'))return;try{await reissueQr(t.id);await load();}catch(e){setError(e instanceof Error?e.message:'Failed')}}}>Reissue QR</button>
                <button type="button" className="rounded-lg border border-red-300 px-3 py-2 text-sm font-semibold text-[#DC2626]"
                  onClick={async()=>{if(!confirm('Revoke QR? Team cannot enter with this pass.'))return;try{await revokeQr(t.id);await load();}catch(e){setError(e instanceof Error?e.message:'Failed')}}}>Revoke QR</button>
              </div>
            </div>
          </div> : <button type="button" disabled={generatingId===t.id} onClick={()=>genPass(t.id)}
            className="flex items-center gap-1 rounded-lg bg-[#0891B2] px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">
            <QrCode size={16}/> {generatingId===t.id?'Generating…':'Generate QR pass'}</button>}
        </div>
      </article>)}</section>
  </main>;
}
