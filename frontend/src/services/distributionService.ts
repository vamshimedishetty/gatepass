import {authHeaders} from './authService';
import type {Delivery,SendOut,VerifyOut} from '../types/distribution';
async function ok<T>(r:Response,fb:string):Promise<T>{const d=await r.json().catch(()=>({}));if(!r.ok)throw new Error(typeof d.detail==='string'?d.detail:fb);return d as T}
export const getVerify=()=>fetch('/api/distribution/verify',{headers:authHeaders()}).then(r=>ok<VerifyOut>(r,'Could not load verify list'));
export const bulkGenerate=()=>fetch('/api/distribution/bulk-generate',{method:'POST',headers:authHeaders()}).then(r=>ok<{total_teams:number;created:number;already_existing:number}>(r,'Bulk generate failed'));
export const sendAllEmail=()=>fetch('/api/distribution/send-email',{method:'POST',headers:authHeaders({'Content-Type':'application/json'}),body:'{}'}).then(r=>ok<SendOut>(r,'Send failed'));
export const resendEmail=(id:number)=>fetch(`/api/distribution/teams/${id}/resend-email`,{method:'POST',headers:authHeaders()}).then(r=>ok<SendOut>(r,'Resend failed'));
export const whatsappLink=(id:number)=>fetch(`/api/distribution/teams/${id}/whatsapp-link`,{method:'POST',headers:authHeaders()}).then(r=>ok<{wa_link:string;phone:string}>(r,'WhatsApp link failed'));
export const listDeliveries=()=>fetch('/api/distribution/deliveries',{headers:authHeaders()}).then(r=>ok<Delivery[]>(r,'Could not load deliveries'));
export async function downloadBulkZip(){const r=await fetch('/api/distribution/bulk-download.zip',{headers:authHeaders()});if(!r.ok)throw new Error('Bulk download failed');const url=URL.createObjectURL(await r.blob());const a=document.createElement('a');a.href=url;a.download='all-entry-passes.zip';a.click();URL.revokeObjectURL(url)}
