import type { QrPass, Team } from '../types/team';
import { authHeaders } from './authService';
export async function listTeams(): Promise<Team[]> {
  const r = await fetch('/api/teams',{headers:authHeaders()}); if (!r.ok) throw new Error('Could not load teams');
  return r.json();
}
export async function createTeam(payload: unknown): Promise<Team> {
  const r = await fetch('/api/teams', { method:'POST', headers:authHeaders({'Content-Type':'application/json'}), body:JSON.stringify(payload) });
  const data = await r.json().catch(()=>({}));
  if (!r.ok) throw new Error(typeof data.detail==='string'?data.detail:JSON.stringify(data.detail??'Could not create team'));
  return data;
}
export async function generateQrPass(teamId:number): Promise<QrPass> {
  const r = await fetch(`/api/teams/${teamId}/qr-pass`, { method:'POST', headers:authHeaders() });
  const data = await r.json().catch(()=>({}));
  if (!r.ok) throw new Error(typeof data.detail==='string'?data.detail:'Could not generate QR pass');
  return data;
}
export async function qrPassObjectUrl(teamId:number):Promise<string>{
  const r=await fetch(`/api/teams/${teamId}/qr-pass.png`,{headers:authHeaders()});
  if(!r.ok)throw new Error('Could not load pass image');
  return URL.createObjectURL(await r.blob());
}
export async function downloadQrPass(teamId:number,ext:'png'|'pdf',name:string){
  const r=await fetch(`/api/teams/${teamId}/qr-pass.${ext}`,{headers:authHeaders()});
  if(!r.ok)throw new Error('Download failed');
  const url=URL.createObjectURL(await r.blob());
  const a=document.createElement('a');a.href=url;a.download=`${name}-entry-pass.${ext}`;a.click();
  URL.revokeObjectURL(url);
}

async function mgmt<T>(r:Response,fb:string):Promise<T>{
  const d=await r.json().catch(()=>({}));
  if(!r.ok)throw new Error(typeof d.detail==='string'?d.detail:fb);
  return d as T;
}
const send=(method:string,url:string,body?:unknown)=>fetch(url,{method,
  headers:authHeaders({'Content-Type':'application/json'}),
  body:body===undefined?undefined:JSON.stringify(body)});
export const updateTeam=(id:number,patch:unknown)=>send('PATCH',`/api/teams/${id}`,patch).then(r=>mgmt<Team>(r,'Update failed'));
export const deleteTeam=(id:number)=>send('DELETE',`/api/teams/${id}`).then(r=>mgmt(r,'Delete failed'));
export const cancelTeam=(id:number)=>send('POST',`/api/teams/${id}/cancel`).then(r=>mgmt<Team>(r,'Cancel failed'));
export const reactivateTeam=(id:number)=>send('POST',`/api/teams/${id}/reactivate`).then(r=>mgmt<Team>(r,'Reactivate failed'));
export const addParticipant=(id:number,p:unknown)=>send('POST',`/api/teams/${id}/participants`,p).then(r=>mgmt<Team>(r,'Add member failed'));
export const removeParticipant=(id:number,pid:number)=>send('DELETE',`/api/teams/${id}/participants/${pid}`).then(r=>mgmt<Team>(r,'Remove failed'));
export const replaceLeader=(id:number,pid:number)=>send('POST',`/api/teams/${id}/leader`,{participant_id:pid}).then(r=>mgmt<Team>(r,'Leader replace failed'));
export const revokeQr=(id:number)=>send('POST',`/api/teams/${id}/qr-pass/revoke`).then(r=>mgmt(r,'Revoke failed'));
export const reissueQr=(id:number)=>send('POST',`/api/teams/${id}/qr-pass/reissue`).then(r=>mgmt<QrPass>(r,'Reissue failed'));
