import type {
  AttendanceItem, ConfirmEntryResult, DashboardStats, DashboardTeam,
} from '../types/attendance';
import { parseQrToken } from './importService';
import { authHeaders } from './authService';

async function jsonOrThrow<T>(r: Response, fallback: string): Promise<T> {
  const data = await r.json().catch(() => ({}));
  if (!r.ok) {
    throw new Error(typeof data.detail === 'string' ? data.detail : fallback);
  }
  return data as T;
}

export async function confirmEntry(
  rawToken: string, participantIds: number[],
): Promise<ConfirmEntryResult> {
  const r = await fetch('/api/attendance/confirm', {
    method: 'POST',
    headers: authHeaders({ 'Content-Type': 'application/json' }),
    body: JSON.stringify({
      token: parseQrToken(rawToken),
      participant_ids: participantIds,
      
    }),
  });
  return jsonOrThrow(r, 'Confirm entry failed — check connection and retry');
}

export async function fetchStats(): Promise<DashboardStats> {
  return jsonOrThrow(await fetch('/api/dashboard/stats',{headers:authHeaders()}), 'Could not load stats');
}

export async function fetchDashboardTeams(
  search: string, status: string,
): Promise<DashboardTeam[]> {
  const q = new URLSearchParams({ search, status });
  return jsonOrThrow(await fetch(`/api/dashboard/teams?${q}`,{headers:authHeaders()}), 'Could not load teams');
}

export async function fetchAttendance(search: string): Promise<AttendanceItem[]> {
  const q = new URLSearchParams({ search });
  return jsonOrThrow(await fetch(`/api/attendance?${q}`,{headers:authHeaders()}), 'Could not load attendance');
}
