import { authHeaders } from './authService';
import type { QrLookup } from '../types/importer';
async function j<T>(r:Response,fb:string):Promise<T>{
  const d=await r.json().catch(()=>({}));
  if(!r.ok)throw new Error(typeof d.detail==='string'?d.detail:fb);
  return d as T;
}
const post=(url:string,body:unknown)=>fetch(url,{method:'POST',
  headers:authHeaders({'Content-Type':'application/json'}),body:JSON.stringify(body)});
export interface MovementResult{action:string;moved:string[];skipped:string[];lookup:QrLookup}
export const movement=(token:string,ids:number[],action:'exit'|'reentry')=>
  post('/api/movement',{token,participant_ids:ids,action}).then(r=>j<MovementResult>(r,'Movement failed'));
export interface EntryRules{reentry_enabled:boolean;reentry_start:string|null;reentry_end:string|null}
export const getRules=()=>fetch('/api/settings/entry-rules',{headers:authHeaders()}).then(r=>j<EntryRules>(r,'Could not load rules'));
export const putRules=(rules:EntryRules)=>fetch('/api/settings/entry-rules',{method:'PUT',
  headers:authHeaders({'Content-Type':'application/json'}),body:JSON.stringify(rules)}).then(r=>j<EntryRules>(r,'Could not save rules'));
export const manualLookup=(q:string)=>fetch(`/api/manual-lookup?search=${encodeURIComponent(q)}`,
  {headers:authHeaders()}).then(r=>j<QrLookup[]>(r,'Search failed'));
export interface ManualResult{admitted:{name:string}[];already_entered:{name:string}[];lookup:QrLookup}
export const manualAdmission=(teamId:number,ids:number[],reason:string)=>
  post('/api/manual-admission',{team_id:teamId,participant_ids:ids,reason}).then(r=>j<ManualResult>(r,'Manual admission failed'));
export interface AuditItem{id:number;actor_name:string;actor_role:string;action:string;entity:string;details:string;created_at_ist:string}
export const fetchAudit=(q:string)=>fetch(`/api/audit?search=${encodeURIComponent(q)}`,
  {headers:authHeaders()}).then(r=>j<AuditItem[]>(r,'Could not load audit log'));
export interface HistoryItem{id:number;participant_name:string;team_name:string;registration_id:string;event_type:string;volunteer_name:string;created_at_ist:string}
export const fetchHistory=()=>fetch('/api/movement/history',{headers:authHeaders()}).then(r=>j<HistoryItem[]>(r,'Could not load history'));
