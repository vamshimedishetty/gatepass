export interface Announcement {
  id: number; title: string; body: string; priority: 'normal' | 'urgent';
  author_name: string; author_role: string;
  created_at: string; created_at_ist: string; is_read: boolean;
}
export interface AnnouncementList { announcements: Announcement[]; unread_count: number }
export type HelpCategory = 'invalid_qr' | 'id_mismatch' | 'crowd' | 'technical' | 'medical' | 'other';
export interface HelpRequest {
  id: number; category: HelpCategory; message: string;
  team_id: number | null; team_name: string | null; registration_id: string | null;
  requester_name: string; requester_role: string; status: 'open' | 'resolved';
  resolved_by_name: string | null; resolution_note: string;
  created_at: string; created_at_ist: string;
  resolved_at: string | null; resolved_at_ist: string | null;
}
export const HELP_LABELS: Record<HelpCategory, string> = {
  invalid_qr: 'Invalid QR', id_mismatch: 'ID mismatch', crowd: 'Crowd / queue',
  technical: 'Technical issue', medical: 'Medical', other: 'Other',
};
