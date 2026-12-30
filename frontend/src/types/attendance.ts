import type { QrLookup } from './importer';

export interface AdmittedMember {
  id: number; name: string; is_leader: boolean;
  checked_in_at: string; checked_in_at_ist: string; volunteer_name: string;
}
export interface ConfirmEntryResult {
  team_id: number; registration_id: string; team_name: string;
  admitted: AdmittedMember[]; already_entered: AdmittedMember[];
  checked_in_count: number; member_count: number; lookup: QrLookup;
}
export interface AttendanceItem {
  id: number; participant_id: number; participant_name: string;
  is_leader: boolean; team_id: number; team_name: string;
  registration_id: string; college: string; volunteer_name: string;
  checked_in_at: string; checked_in_at_ist: string;
}
export interface RecentActivity {
  participant_name: string; team_name: string; registration_id: string;
  volunteer_name: string; checked_in_at: string; checked_in_at_ist: string;
}
export interface DashboardStats {
  total_teams: number; total_participants: number; passes_generated: number;
  checked_in: number; yet_to_arrive: number; partial_teams: number;
  fully_checked_in_teams: number; not_arrived_teams: number;
  currently_inside: number; currently_outside: number; exit_count: number; reentry_count: number;
  recent_activity: RecentActivity[];
}
export interface DashboardTeam {
  id: number; registration_id: string; name: string; college: string;
  leader_name: string | null; member_count: number; checked_in_count: number;
  status: 'not_arrived' | 'partial' | 'full'; pass_generated: boolean;
}
