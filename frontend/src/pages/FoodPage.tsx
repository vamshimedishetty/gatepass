import { useCallback, useEffect, useState } from 'react';
import { Download, Mail, QrCode, RefreshCw, Send, Trash2, UtensilsCrossed } from 'lucide-react';
import {
  bulkGenerateFood, createMeal, deleteMeal, downloadFoodZip, foodStats,
  sendFoodEmail, updateMeal,
} from '../services/foodService';
import type { FoodStats, Meal } from '../types/food';

const STATUS_CLASS: Record<Meal['status'], string> = {
  open: 'bg-green-100 text-[#16A34A]', upcoming: 'bg-cyan-50 text-[#0891B2]',
  closed: 'bg-slate-100 text-[#52627A]', inactive: 'bg-red-50 text-[#DC2626]',
};

// datetime-local value (IST wall time typed by admin) -> ISO with +05:30
const istIso = (v: string) => (v ? `${v}:00+05:30` : '');

export default function FoodPage() {
  const [stats, setStats] = useState<FoodStats | null>(null);
  const [busy, setBusy] = useState('');
  const [msg, setMsg] = useState('');
  const [error, setError] = useState('');
  const [form, setForm] = useState({ name: '', starts: '', ends: '', only_entered: true });

  const load = useCallback(async () => {
    try { setStats(await foodStats()); }
    catch (e) { setError(e instanceof Error ? e.message : 'Load failed'); }
  }, []);
  useEffect(() => { void load(); }, [load]);
  useEffect(() => {
    const id = setInterval(() => { void load(); }, 15000);
    return () => clearInterval(id);
  }, [load]);

  const run = async (key: string, fn: () => Promise<string>) => {
    setBusy(key); setError(''); setMsg('');
    try { setMsg(await fn()); await load(); }
    catch (e) { setError(e instanceof Error ? e.message : 'Failed'); }
    finally { setBusy(''); }
  };

  const input = 'rounded-lg border border-cyan-200 px-3 py-2.5 text-sm bg-white';
  return (
    <main className="mx-auto w-full max-w-6xl px-6 py-10">
      <h1 className="flex items-center gap-2 text-3xl font-bold text-[#0B1220]">
        <UtensilsCrossed className="text-[#EA580C]" /> Food Coupons
      </h1>
      <p className="mt-2 text-[#52627A]">
        One food QR per member, sent to the team leader. At the counter the
        volunteer scans in Food mode — the meal open right now (IST) is
        redeemed automatically. Only one meal can be open at a time; overlaps
        are blocked.
      </p>
      {stats && (
        <div className="mt-6 grid gap-4 sm:grid-cols-4">
          {[['Open meal now', stats.open_meal ?? 'None'],
            ['Food passes generated', `${stats.food_passes_generated}/${stats.total_participants}`],
            ['Total redeemed', stats.total_redeemed],
            ['Meal sessions', stats.meals.length]].map(([k, v]) => (
            <section key={k} className="cyber-card rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <p className="text-sm text-[#52627A]">{k}</p>
              <p className="mt-1 text-3xl font-bold">{v}</p>
            </section>))}
        </div>)}
      {msg && <p className="mt-4 rounded-lg bg-green-50 px-4 py-3 text-sm text-[#16A34A]">{msg}</p>}
      {error && <p className="mt-4 rounded-lg bg-red-50 px-4 py-3 text-sm text-[#DC2626]">{error}</p>}

      <section className="mt-8 cyber-card rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-lg font-bold">Meal sessions (IST)</h2>
        <form className="mt-5 flex flex-wrap items-end gap-3" onSubmit={(e) => {
          e.preventDefault();
          void run('create', async () => {
            const m = await createMeal({ name: form.name, starts_at: istIso(form.starts),
              ends_at: istIso(form.ends), only_entered: form.only_entered });
            setForm({ name: '', starts: '', ends: '', only_entered: true });
            return `Meal '${m.name}' created.`;
          });
        }}>
          <label className="text-sm font-semibold">Name
            <input required className={`${input} ml-2`} placeholder="e.g. Lunch Day 1"
              value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></label>
          <label className="text-sm font-semibold">Starts (IST)
            <input required type="datetime-local" className={`${input} ml-2`} value={form.starts}
              onChange={(e) => setForm({ ...form, starts: e.target.value })} /></label>
          <label className="text-sm font-semibold">Ends (IST)
            <input required type="datetime-local" className={`${input} ml-2`} value={form.ends}
              onChange={(e) => setForm({ ...form, ends: e.target.value })} /></label>
          <label className="flex items-center gap-2 text-sm font-semibold">
            <input type="checkbox" checked={form.only_entered}
              onChange={(e) => setForm({ ...form, only_entered: e.target.checked })} />
            Only entered members</label>
          <button disabled={!!busy} className="rounded-lg bg-[#0B1220] px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-50">
            Add meal</button>
        </form>

        <div className="mt-5 overflow-x-auto">
          <table className="w-full min-w-[800px] text-left text-sm">
            <thead><tr className="border-b border-slate-100 text-xs uppercase tracking-wide text-[#52627A]">
              <th className="px-3 py-3">Meal</th><th className="px-3 py-3">Window (IST)</th>
              <th className="px-3 py-3">Status</th><th className="px-3 py-3">Redeemed</th>
              <th className="px-3 py-3">Remaining</th><th className="px-3 py-3">Entry required</th>
              <th className="px-3 py-3">Active</th><th className="px-3 py-3">Delete</th></tr></thead>
            <tbody>
              {stats?.meals.map((m) => (
                <tr key={m.id} className="border-b border-slate-50">
                  <td className="px-3 py-3 font-semibold">{m.name}</td>
                  <td className="px-3 py-3">{m.starts_at_ist} – {m.ends_at_ist}</td>
                  <td className="px-3 py-3"><span className={`rounded-full px-3 py-1 text-xs font-semibold ${STATUS_CLASS[m.status]}`}>{m.status}</span></td>
                  <td className="px-3 py-3 font-semibold">{m.redeemed_count}/{m.eligible_count}</td>
                  <td className="px-3 py-3">{m.remaining_count}</td>
                  <td className="px-3 py-3">
                    <input type="checkbox" checked={m.only_entered} aria-label="Only entered members"
                      onChange={(e) => void run(`tog${m.id}`, async () => {
                        await updateMeal(m.id, { only_entered: e.target.checked });
                        return `${m.name}: entry ${e.target.checked ? 'required' : 'not required'} for food.`;
                      })} /></td>
                  <td className="px-3 py-3">
                    <input type="checkbox" checked={m.is_active} aria-label="Meal active"
                      onChange={(e) => void run(`act${m.id}`, async () => {
                        await updateMeal(m.id, { is_active: e.target.checked });
                        return `${m.name} ${e.target.checked ? 'activated' : 'deactivated'}.`;
                      })} /></td>
                  <td className="px-3 py-3">
                    <button disabled={!!busy} aria-label={`Delete meal ${m.name}`}
                      title="Delete this meal session"
                      onClick={() => {
                        if (confirm(`Delete meal '${m.name}' (${m.starts_at_ist} – ${m.ends_at_ist}) permanently?\n\nA meal that already has redemptions cannot be deleted — deactivate it instead.`))
                          void run(`del${m.id}`, async () => {
                            await deleteMeal(m.id);
                            return `Meal '${m.name}' deleted.`;
                          });
                      }}
                      className="flex items-center gap-1.5 rounded-lg border border-red-200 bg-red-50 px-3 py-1.5 text-xs font-semibold text-[#DC2626] disabled:opacity-50">
                      <Trash2 size={14} /> Delete</button></td>
                </tr>))}
              {stats && stats.meals.length === 0 && (
                <tr><td colSpan={8} className="px-3 py-6 text-[#52627A]">
                  No meal sessions yet. Add each meal manually with its IST start and end time.</td></tr>)}
            </tbody>
          </table>
        </div>
      </section>

      <section className="mt-8 cyber-card rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-lg font-bold">Member food passes → team leaders</h2>
        <p className="mt-1 text-sm text-[#52627A]">
          Each leader gets one PDF with every member's food QR (plus PNGs by
          email) and shares each pass with its member.
        </p>
        <div className="mt-4 flex flex-wrap gap-3">
          <button disabled={!!busy} onClick={() => run('gen', async () => {
            const r = await bulkGenerateFood();
            return `Food passes ready for ${r.total_participants} members (${r.created} new).`;
          })} className="flex items-center gap-2 rounded-lg bg-[#EA580C] px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-50">
            <QrCode size={16} /> Generate food QR for all members</button>
          <button disabled={!!busy} onClick={() => {
            if (confirm('Email food passes to ALL team leaders now? (Mock mode records only.)'))
              void run('send', async () => {
                const r = await sendFoodEmail();
                return `Food email done: ${r.sent} sent, ${r.mock_sent} mock, ${r.failed} failed, ${r.skipped} skipped.`;
              });
          }} className="flex items-center gap-2 rounded-lg bg-[#0B1220] px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-50">
            <Send size={16} /> Send food passes to all leaders</button>
          <button disabled={!!busy} onClick={() => run('zip', async () => {
            await downloadFoodZip(); return 'Bulk food ZIP downloaded (PDF per team + manifest).';
          })} className="flex items-center gap-2 rounded-lg border border-cyan-200 bg-white px-4 py-2.5 text-sm font-semibold disabled:opacity-50">
            <Download size={16} /> Bulk download food ZIP</button>
          <button disabled={!!busy} onClick={() => void load()}
            className="flex items-center gap-2 rounded-lg border border-cyan-200 bg-white px-4 py-2.5 text-sm font-semibold">
            <RefreshCw size={16} /> Refresh</button>
        </div>
        <p className="mt-3 flex items-center gap-2 text-xs text-[#52627A]">
          <Mail size={14} /> Per-team resend / WhatsApp for food passes is on the Distribution page.
        </p>
      </section>
    </main>
  );
}
