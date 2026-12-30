import {useState} from 'react';
import {useNavigate} from 'react-router-dom';
import {LogIn} from 'lucide-react';
import {login} from '../services/authService';
export default function LoginPage(){
 const [username,setUsername]=useState('');const [password,setPassword]=useState('');
 const [error,setError]=useState('');const [busy,setBusy]=useState(false);const nav=useNavigate();
 async function submit(e:React.FormEvent){e.preventDefault();setBusy(true);setError('');
  try{const u=await login(username.trim(),password);
   nav(u.role==='volunteer'?'/scanner':u.role==='supervisor'?'/dashboard':'/teams');
  }catch(err){setError(err instanceof Error?err.message:'Login failed')}finally{setBusy(false)}}
 const input='w-full rounded-lg border border-cyan-200 px-3 py-3 text-base';
 return <main className="mx-auto flex min-h-screen w-full max-w-md flex-col justify-center px-6">
  <h1 className="flex items-center gap-2 brand-text text-3xl font-bold"><LogIn className="text-[#0891B2]"/> GatePass Login</h1>
  <p className="mt-1 text-sm text-[#52627A]">Admin, supervisor and volunteer accounts only.</p>
  {error&&<p className="mt-4 rounded-lg bg-red-50 px-4 py-3 text-sm text-[#DC2626]">{error}</p>}
  <form onSubmit={submit} className="mt-6 space-y-3 cyber-card rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
   <input className={input} placeholder="Username" value={username} onChange={e=>setUsername(e.target.value)} required autoComplete="username"/>
   <input className={input} type="password" placeholder="Password" value={password} onChange={e=>setPassword(e.target.value)} required autoComplete="current-password"/>
   <button disabled={busy} className="w-full rounded-lg bg-[#0891B2] px-4 py-3 font-semibold text-white disabled:opacity-50">{busy?'Logging in…':'Login'}</button>
  </form></main>;
}
