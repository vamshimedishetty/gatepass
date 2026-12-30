export type Role='admin'|'supervisor'|'volunteer';
export interface AuthUser{id:number;username:string;display_name:string;role:Role;is_active:boolean}
