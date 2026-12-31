import { authHeaders } from './authService';
import type { FoodStats, Meal, RedeemResult } from '../types/food';

async function ok<T>(r: Response, fb: string): Promise<T> {
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(typeof d.detail === 'string' ? d.detail : fb);
  return d as T;
}
const json = (body: unknown) => ({
  method: 'POST', headers: authHeaders({ 'Content-Type': 'application/json' }),
  body: JSON.stringify(body),
});

export const listMeals = () =>
  fetch('/api/food/meals', { headers: authHeaders() }).then((r) => ok<Meal[]>(r, 'Could not load meals'));
export const createMeal = (body: { name: string; starts_at: string; ends_at: string; only_entered: boolean }) =>
  fetch('/api/food/meals', json(body)).then((r) => ok<Meal>(r, 'Could not create meal'));
export const updateMeal = (id: number, body: Partial<{ name: string; starts_at: string; ends_at: string; only_entered: boolean; is_active: boolean }>) =>
  fetch(`/api/food/meals/${id}`, { method: 'PATCH', headers: authHeaders({ 'Content-Type': 'application/json' }), body: JSON.stringify(body) })
    .then((r) => ok<Meal>(r, 'Could not update meal'));
export const deleteMeal = (id: number) =>
  fetch(`/api/food/meals/${id}`, { method: 'DELETE', headers: authHeaders() })
    .then((r) => ok<{ deleted: boolean; name: string }>(r, 'Could not delete meal'));
export const bulkGenerateFood = () =>
  fetch('/api/food/passes/bulk-generate', { method: 'POST', headers: authHeaders() })
    .then((r) => ok<{ total_participants: number; created: number; already_existing: number }>(r, 'Bulk generate failed'));
export const redeemFood = (token: string) =>
  fetch('/api/food/redeem', json({ token })).then((r) => ok<RedeemResult>(r, 'Redeem failed'));
export const overrideFood = (token: string, meal_session_id: number, reason: string) =>
  fetch('/api/food/override', json({ token, meal_session_id, reason })).then((r) => ok<RedeemResult>(r, 'Override failed'));
export const foodStats = () =>
  fetch('/api/food/stats', { headers: authHeaders() }).then((r) => ok<FoodStats>(r, 'Could not load food stats'));
export const sendFoodEmail = () =>
  fetch('/api/food/distribution/send-email', json({}))
    .then((r) => ok<{ sent: number; mock_sent: number; failed: number; skipped: number }>(r, 'Food email failed'));
export const resendFoodEmail = (teamId: number) =>
  fetch(`/api/food/distribution/teams/${teamId}/resend-email`, { method: 'POST', headers: authHeaders() })
    .then((r) => ok<{ rows: { status: string }[] }>(r, 'Food resend failed'));
export const foodWhatsappLink = (teamId: number) =>
  fetch(`/api/food/distribution/teams/${teamId}/whatsapp-link`, { method: 'POST', headers: authHeaders() })
    .then((r) => ok<{ wa_link: string }>(r, 'WhatsApp link failed'));
export async function downloadFoodZip() {
  const r = await fetch('/api/food/distribution/bulk-download.zip', { headers: authHeaders() });
  if (!r.ok) throw new Error('Food bulk download failed');
  const url = URL.createObjectURL(await r.blob());
  const a = document.createElement('a'); a.href = url; a.download = 'all-food-passes.zip'; a.click();
  URL.revokeObjectURL(url);
}
export async function downloadTeamFoodPdf(teamId: number, reg: string) {
  const r = await fetch(`/api/food/teams/${teamId}/food-passes.pdf`, { headers: authHeaders() });
  if (!r.ok) throw new Error('Food PDF download failed');
  const url = URL.createObjectURL(await r.blob());
  const a = document.createElement('a'); a.href = url; a.download = `${reg}-food-passes.pdf`; a.click();
  URL.revokeObjectURL(url);
}
