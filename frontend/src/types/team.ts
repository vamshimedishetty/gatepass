export interface Participant { id:number; name:string; email:string|null; phone:string|null; is_leader:boolean }
export interface QrPass { id:number; token:string; is_active:boolean }
export interface Team { id:number; registration_id:string; name:string; college:string; status:string; admin_note?:string; created_at:string; participants:Participant[]; qr_pass:QrPass|null }
export interface ParticipantInput { name:string; email:string; phone:string; is_leader:boolean }
