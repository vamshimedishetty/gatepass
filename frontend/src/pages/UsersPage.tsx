import {useEffect,useState} from 'react';
import {Link} from 'react-router-dom';
import {Trash2,UserPlus,Users} from 'lucide-react';
import {createUser,deleteUser,getUser,listUsers,setUserActive} from '../services/authService';
import type {AuthUser,Role} from '../types/auth';
export default function UsersPage(){
 const [users,setUsers]=useState<AuthUser[]>([]);const [error,setError]=useState('');
 const [username,setUsername]=useState('');const [display,setDisplay]=useState('');
 const [password,setPassword]=useState('');const [role,setRole]=useState<Role>('volunteer');
 const current=getUser();
 const load=()=>listUsers().then(setUsers).catch(e=>setError(e.message));
 useEffect(()=>{load()},[]);
 async function submit(e:React.FormEvent){e.preventDefault();setError('');
  try{await createUser({username,display_name:display,password,role});
   setUsername('');setDisplay('');setPassword('');await load();
  }catch(err){setError(err instanceof Error?err.message:'Failed')}}
 const input='w-full rounded-lg border border-cyan-200 px-3 py-2 text-sm';
 return <main className="mx-auto w-full max-w-4xl px-6 py-10">
  <Link to="/" className="text-sm font-semibold text-[#0891B2]">← Home</Link>
  <h1 className="mt-2 flex items-center gap-2 text-3xl font-bold text-[#0B1220]"><Users className="text-[#0891B2]"/> Users</h1>
  <p className="mt-1 text-sm text-[#52627A]">Create supervisor and volunteer accounts. Share each password privately. Deleting an account is permanent; attendance and audit history stay, anonymized as “Deleted user”.</p>
  {error&&<p className="mt-4 rounded-lg bg-red-50 px-4 py-3 text-sm text-[#DC2626]">{error}</p>}
  <form onSubmit={submit} className="mt-6 grid gap-3 cyber-card rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:grid-cols-2">
   <input className={input} placeholder="Username" value={username} onChange={e=>setUsername(e.target.value)} required/>
   <input className={input} placeholder="Display name" value={display} onChange={e=>setDisplay(e.target.value)} required/>
   <input className={input} type="password" placeholder="Password (min 8 chars)" value={password} onChange={e=>setPassword(e.target.value)} required/>
   <select className={input} value={role} onChange={e=>setRole(e.target.value as Role)}>
    <option value="volunteer">Volunteer — scanner only</option>
    <option value="supervisor">Supervisor — scanner + dashboard</option>
    <option value="admin">Admin — everything</option></select>
   <button className="flex items-center justify-center gap-1 rounded-lg bg-[#0891B2] px-4 py-2 text-sm font-semibold text-white sm:col-span-2"><UserPlus size={16}/> Create account</button>
  </form>
  <section className="mt-8 space-y-3">{users.map(u=>
   <article key={u.id} className="flex flex-wrap items-center gap-3 cyber-card rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
    <div className="flex-1"><p className="font-semibold text-[#0B1220]">{u.display_name} <span className="text-sm font-normal text-[#52627A]">@{u.username}</span></p>
    <p className="text-sm capitalize text-[#52627A]">{u.role} · {u.is_active?'Active':'Inactive'}</p></div>
    <button onClick={async()=>{try{await setUserActive(u.id,!u.is_active);await load()}catch(err){setError(err instanceof Error?err.message:'Failed')}}}
     className="rounded-lg border border-cyan-200 px-3 py-2 text-sm font-semibold">{u.is_active?'Deactivate':'Activate'}</button>
    <button disabled={current?.id===u.id} title={current?.id===u.id?'You cannot delete yourself':'Delete this account permanently'}
     onClick={async()=>{if(!window.confirm(`Delete ${u.display_name} (@${u.username}) permanently?\n\nThey will no longer be able to log in. Attendance and audit history will be kept, but shown as “Deleted user”. This cannot be undone.`))return;
      setError('');try{await deleteUser(u.id);await load()}catch(err){setError(err instanceof Error?err.message:'Failed')}}}
     className="flex items-center gap-1 rounded-lg border border-red-200 px-3 py-2 text-sm font-semibold text-[#DC2626] disabled:cursor-not-allowed disabled:opacity-40"><Trash2 size={15}/> Delete</button>
   </article>)}</section></main>;
}
