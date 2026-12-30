export interface ImportMember { name: string; email: string | null; phone: string | null; is_leader: boolean }
export interface ImportTeam { registration_id: string; name: string; college: string; participants: ImportMember[] }
export interface ImportError { row: number; registration_id: string | null; message: string }
export interface ImportPreview {
  filename: string; file_hash: string; already_imported: boolean;
  sheet_format: 'team' | 'participant'; headers: string[]; fields: string[];
  required_fields: string[]; mapping: Record<string, string | null>;
  rows_total: number; valid_teams: ImportTeam[]; errors: ImportError[];
}
export interface ImportCommit {
  import_id: number; filename: string; sheet_format: string; rows_total: number;
  teams_created: number; participants_created: number; teams_skipped: number;
  errors: ImportError[];
}
export interface ImportHistoryItem {
  id: number; filename: string; sheet_format: string; rows_total: number;
  teams_created: number; participants_created: number; teams_skipped: number;
  status: string; created_at: string;
}
export interface BulkQrResult { total_teams: number; created: number; already_existing: number }

export interface LookupMember { id: number; name: string; is_leader: boolean; entry_status: string; checked_in_at: string | null; checked_in_at_ist: string | null; volunteer_name: string | null; presence: string; last_movement_ist: string | null }
export interface QrLookup {
  team_id: number; registration_id: string; team_name: string; college: string;
  leader_name: string | null; member_count: number; checked_in_count: number; pass_status: string; team_status: string; inside_count: number; admin_note?: string;
  members: LookupMember[];
}
