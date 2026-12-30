import type {AuthUser} from '../types/auth';
const KEY='gatepass_auth_token'; const USER='gatepass_auth_user';
const LEGACY_KEY='hackathon_auth_token'; const LEGACY_USER='hackathon_auth_user';
function migrated(key:string,legacy:string){const v=localStorage.getItem(key)??localStorage.getItem(legacy);if(v&&!localStorage.getItem(key))localStorage.setItem(key,v);localStorage.removeItem(legacy);return v;}
export const getToken=()=>migrated(KEY,LEGACY_KEY);
export const getUser=():AuthUser|null=>{try{return JSON.parse(migrated(USER,LEGACY_USER)??'null')}catch{return null}};
export function authHeaders(extra:Record<string,string>={}):Record<string,string>{
  const t=getToken(); return t?{...extra,Authorization:`Bearer ${t}`}:extra;
}
export async function login(username:string,password:string):Promise<AuthUser>{
  const r=await fetch('/api/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username,password})});
  const d=await r.json().catch(()=>({}));
  if(!r.ok)throw new Error(typeof d.detail==='string'?d.detail:'Login failed');
  localStorage.setItem(KEY,d.access_token); localStorage.setItem(USER,JSON.stringify(d.user));
  return d.user;
}
export async function logout(){try{await fetch('/api/auth/logout',{method:'POST',headers:authHeaders()})}catch{} localStorage.removeItem(KEY);localStorage.removeItem(USER);localStorage.removeItem(LEGACY_KEY);localStorage.removeItem(LEGACY_USER);}
export async function listUsers():Promise<AuthUser[]>{
  const r=await fetch('/api/users',{headers:authHeaders()}); const d=await r.json().catch(()=>[]);
  if(!r.ok)throw new Error('Could not load users'); return d;
}
export async function createUser(payload:unknown):Promise<AuthUser>{
  const r=await fetch('/api/users',{method:'POST',headers:authHeaders({'Content-Type':'application/json'}),body:JSON.stringify(payload)});
  const d=await r.json().catch(()=>({})); if(!r.ok)throw new Error(typeof d.detail==='string'?d.detail:'Could not create user'); return d;
}
export async function setUserActive(id:number,active:boolean){
  const r=await fetch(`/api/users/${id}/${active?'activate':'deactivate'}`,{method:'POST',headers:authHeaders()});
  const d=await r.json().catch(()=>({})); if(!r.ok)throw new Error(typeof d.detail==='string'?d.detail:'Failed'); return d;
}

export async function deleteUser(id:number){
  const r=await fetch(`/api/users/${id}`,{method:'DELETE',headers:authHeaders()});
  const d=await r.json().catch(()=>({})); if(!r.ok)throw new Error(typeof d.detail==='string'?d.detail:'Could not delete user'); return d;
}
