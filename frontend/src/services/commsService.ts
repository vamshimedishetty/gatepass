import { authHeaders } from './authService';
import type { Announcement, AnnouncementList, HelpCategory, HelpRequest } from '../types/comms';

async function j<T>(r: Response, fb: string): Promise<T> {
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(typeof d.detail === 'string' ? d.detail : fb);
  return d as T;
}
const post = (url: string, body: unknown) => fetch(url, {
  method: 'POST', headers: authHeaders({ 'Content-Type': 'application/json' }),
  body: JSON.stringify(body),
});

export const fetchAnnouncements = () =>
  fetch('/api/announcements', { headers: authHeaders() })
    .then((r) => j<AnnouncementList>(r, 'Could not load announcements'));
export const postAnnouncement = (title: string, body: string, priority: string) =>
  post('/api/announcements', { title, body, priority })
    .then((r) => j<Announcement>(r, 'Could not post announcement'));
export const markAnnouncementRead = (id: number) =>
  post(`/api/announcements/${id}/read`, {}).then((r) => j(r, 'Failed'));
export const createHelpRequest = (category: HelpCategory, message: string, teamId: number | null) =>
  post('/api/help-requests', { category, message, team_id: teamId })
    .then((r) => j<HelpRequest>(r, 'Could not send help request'));
export const fetchHelpRequests = (status: 'open' | 'resolved' | 'all' = 'open') =>
  fetch(`/api/help-requests?status=${status}`, { headers: authHeaders() })
    .then((r) => j<HelpRequest[]>(r, 'Could not load help requests'));
export const fetchMyHelpRequests = () =>
  fetch('/api/help-requests/mine', { headers: authHeaders() })
    .then((r) => j<HelpRequest[]>(r, 'Could not load your requests'));
export const resolveHelpRequest = (id: number, note: string) =>
  post(`/api/help-requests/${id}/resolve`, { resolution_note: note })
    .then((r) => j<HelpRequest>(r, 'Could not resolve'));
export const setTeamNote = (teamId: number, adminNote: string) =>
  fetch(`/api/teams/${teamId}/note`, {
    method: 'PUT', headers: authHeaders({ 'Content-Type': 'application/json' }),
    body: JSON.stringify({ admin_note: adminNote }),
  }).then((r) => j<{ admin_note: string }>(r, 'Could not save note'));
