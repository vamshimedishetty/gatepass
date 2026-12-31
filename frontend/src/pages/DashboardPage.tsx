import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  CheckCircle2, Clock, LayoutDashboard, QrCode, RefreshCw, Search,
  UserCheck, Users, UsersRound,
} from 'lucide-react';
import {
  fetchAttendance, fetchDashboardTeams, fetchStats,
} from '../services/attendanceService';
import type {
  AttendanceItem, DashboardStats, DashboardTeam,
} from '../types/attendance';
import { getRules, putRules, type EntryRules } from '../services/operationsService';
import { getUser } from '../services/authService';
import HelpAlerts from '../components/HelpAlerts';
import { foodStats } from '../services/foodService';
import type { FoodStats } from '../types/food';
import SpotlightCard from '../components/SpotlightCard';

const STATUS_LABEL: Record<string, string> = {
  not_arrived: 'Not arrived', partial: 'Partial', full: 'Full',
};
const STATUS_CLASS: Record<string, string> = {
  not_arrived: 'bg-slate-100 text-[#52627A]',
  partial: 'bg-amber-100 text-[#92400E]',
  full: 'bg-green-100 text-[#16A34A]',
};

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [teams, setTeams] = useState<DashboardTeam[]>([]);
  const [attendance, setAttendance] = useState<AttendanceItem[]>([]);
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('all');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [rules, setRules] = useState<EntryRules | null>(null);
  const [rulesMsg, setRulesMsg] = useState('');
  const [food, setFood] = useState<FoodStats | null>(null);
  const isAdmin = getUser()?.role === 'admin';
  useEffect(() => { getRules().then(setRules).catch(() => {}); }, []);

  async function load() {
    setLoading(true); setError('');
    try {
      const [s, t, a] = await Promise.all([
        fetchStats(), fetchDashboardTeams(search, status),
        fetchAttendance(search),
      ]);
      setStats(s); setTeams(t); setAttendance(a);
      foodStats().then(setFood).catch(() => {});
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not load dashboard');
    } finally { setLoading(false); }
  }

  useEffect(() => { void load(); }, [status]); // eslint-disable-line
  useEffect(() => {
    const id = setInterval(() => { void load(); }, 15000);
    return () => clearInterval(id);
  }, [search, status]); // eslint-disable-line

  const cards = stats ? [
    { icon: UsersRound, label: 'Total teams', value: stats.total_teams },
    { icon: Users, label: 'Total participants', value: stats.total_participants },
    { icon: QrCode, label: 'QR passes generated', value: stats.passes_generated },
    { icon: UserCheck, label: 'Checked in', value: stats.checked_in },
    { icon: Clock, label: 'Yet to arrive', value: stats.yet_to_arrive },
    { icon: Users, label: 'Partial teams', value: stats.partial_teams },
    { icon: CheckCircle2, label: 'Fully checked-in teams', value: stats.fully_checked_in_teams },
    { icon: Clock, label: 'Teams not arrived', value: stats.not_arrived_teams },
    { icon: UserCheck, label: 'Currently inside', value: stats.currently_inside },
    { icon: Clock, label: 'Currently outside (exited)', value: stats.currently_outside },
    { icon: RefreshCw, label: 'Exits / re-entries', value: `${stats.exit_count} / ${stats.reentry_count}` },
  ] : [];

  const input = 'rounded-lg border border-cyan-200 px-3 py-2.5 text-sm bg-white';
  return (
    <main className="mx-auto w-full max-w-6xl px-4 py-8">
      <Link to="/" className="text-sm font-semibold text-[#0891B2]">← Home</Link>
      <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
        <h1 className="flex items-center gap-2 text-3xl font-bold text-[#0B1220]">
          <LayoutDashboard className="text-[#0891B2]" /> Dashboard
        </h1>
        <button type="button" onClick={() => void load()} disabled={loading}
          className="flex items-center gap-2 rounded-lg border border-cyan-200 bg-white px-4 py-2.5 text-sm font-semibold disabled:opacity-50">
          <RefreshCw size={16} className={loading ? 'animate-spin' : ''} /> Refresh
        </button>
      </div>
      <p className="mt-1 text-sm text-[#52627A]">
        Live counts from the database. Auto-refreshes every 15 seconds.
      </p>
      {error && (
        <p className="mt-4 rounded-lg bg-red-50 px-4 py-3 text-sm font-semibold text-[#DC2626]">
          {error}
        </p>
      )}

      <section className="mt-6 grid grid-cols-2 gap-3 md:grid-cols-4">
        {cards.map(({ icon: Icon, label, value }) => (
          <SpotlightCard key={label}>
            <Icon size={20} className="text-[#0891B2]" />
            <p className="brand-text mt-2 font-mono text-3xl font-bold">{value}</p>
            <p className="text-xs font-semibold uppercase tracking-wide text-[#52627A]">{label}</p>
          </SpotlightCard>
        ))}
        {!stats && !error && <p className="text-sm text-[#52627A]">Loading…</p>}
      </section>
      {food && food.meals.length > 0 && (
        <section className="mt-6 cyber-card rounded-2xl border border-orange-200 bg-white p-5 shadow-sm">
          <h2 className="font-bold text-[#0B1220]">Food coupons
            {food.open_meal ? ` · open now: ${food.open_meal}` : ' · no meal open'}</h2>
          <div className="mt-3 grid grid-cols-2 gap-3 md:grid-cols-4">
            {food.meals.map((m) => (
              <div key={m.id} className="rounded-xl bg-orange-50 px-4 py-3">
                <p className="text-xs font-semibold uppercase tracking-wide text-[#9A3412]">{m.name} · {m.status}</p>
                <p className="mt-1 font-mono text-2xl font-bold">{m.redeemed_count}/{m.eligible_count}</p>
                <p className="text-xs text-[#52627A]">{m.remaining_count} remaining · {m.starts_at_ist} – {m.ends_at_ist}</p>
              </div>))}
          </div>
        </section>)}
      <HelpAlerts />
      {rules && (
        <section className="mt-6 cyber-card rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="font-bold text-[#0B1220]">Entry rules</h2>
          <p className="mt-1 text-sm text-[#52627A]">Re-entry {rules.reentry_enabled ? 'enabled' : 'disabled'}
            {rules.reentry_start || rules.reentry_end ? ` · window ${rules.reentry_start ?? 'any'} – ${rules.reentry_end ?? 'any'} IST` : ' · no time window'}.
            {!isAdmin && ' Admin can change this.'}</p>
          {isAdmin && (
            <form className="mt-3 flex flex-wrap items-center gap-3 text-sm"
              onSubmit={async (e) => { e.preventDefault(); setRulesMsg('');
                try { setRules(await putRules(rules)); setRulesMsg('Rules saved.'); }
                catch (err) { setRulesMsg(err instanceof Error ? err.message : 'Save failed'); } }}>
              <label className="flex items-center gap-2 font-semibold">
                <input type="checkbox" checked={rules.reentry_enabled}
                  onChange={(e) => setRules({ ...rules, reentry_enabled: e.target.checked })} />
                Allow re-entry</label>
              <label>From <input type="time" value={rules.reentry_start ?? ''}
                onChange={(e) => setRules({ ...rules, reentry_start: e.target.value || null })}
                className="rounded-lg border border-cyan-200 px-2 py-1.5" /></label>
              <label>To <input type="time" value={rules.reentry_end ?? ''}
                onChange={(e) => setRules({ ...rules, reentry_end: e.target.value || null })}
                className="rounded-lg border border-cyan-200 px-2 py-1.5" /></label>
              <button className="rounded-lg bg-[#0891B2] px-4 py-2 font-semibold text-white">Save rules</button>
              {rulesMsg && <span className="font-semibold text-[#16A34A]">{rulesMsg}</span>}
            </form>)}
        </section>)}


      <form className="mt-6 flex flex-wrap gap-3"
        onSubmit={(e) => { e.preventDefault(); void load(); }}>
        <span className="relative flex-1 min-w-56">
          <Search size={16} className="absolute left-3 top-3 text-[#52627A]" />
          <input className={`${input} w-full pl-9`}
            placeholder="Search team, registration ID, college, member…"
            value={search} onChange={(e) => setSearch(e.target.value)} />
        </span>
        <select className={input} value={status}
          onChange={(e) => setStatus(e.target.value)}>
          <option value="all">All teams</option>
          <option value="not_arrived">Not arrived</option>
          <option value="partial">Partial</option>
          <option value="full">Full</option>
        </select>
        <button type="submit"
          className="rounded-lg bg-[#0891B2] px-5 py-2.5 text-sm font-semibold text-white">
          Search
        </button>
      </form>

      <section className="mt-6 overflow-x-auto cyber-card rounded-2xl border border-slate-200 bg-white shadow-sm">
        <h2 className="px-5 pt-4 text-lg font-bold text-[#0B1220]">Teams</h2>
        <table className="w-full min-w-[640px] text-left text-sm">
          <thead>
            <tr className="border-b border-slate-100 text-xs uppercase tracking-wide text-[#52627A]">
              <th className="px-5 py-3">Team</th><th className="px-3 py-3">College</th>
              <th className="px-3 py-3">Leader</th><th className="px-3 py-3">Entered</th>
              <th className="px-3 py-3">QR pass</th><th className="px-5 py-3">Status</th>
            </tr>
          </thead>
          <tbody>
            {teams.map((t) => (
              <tr key={t.id} className="border-b border-slate-50">
                <td className="px-5 py-3">
                  <span className="font-semibold text-[#0B1220]">{t.name}</span>
                  <span className="block text-xs text-[#52627A]">{t.registration_id}</span>
                </td>
                <td className="px-3 py-3">{t.college}</td>
                <td className="px-3 py-3">{t.leader_name ?? '—'}</td>
                <td className="px-3 py-3 font-semibold">{t.checked_in_count}/{t.member_count}</td>
                <td className="px-3 py-3">{t.pass_generated ? 'Generated' : 'Pending'}</td>
                <td className="px-5 py-3">
                  <span className={`rounded-full px-3 py-1 text-xs font-semibold ${STATUS_CLASS[t.status]}`}>
                    {STATUS_LABEL[t.status]}
                  </span>
                </td>
              </tr>
            ))}
            {teams.length === 0 && (
              <tr><td colSpan={6} className="px-5 py-6 text-[#52627A]">No teams match.</td></tr>
            )}
          </tbody>
        </table>
      </section>

      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        <section className="cyber-card rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-lg font-bold text-[#0B1220]">Recent activity</h2>
          <ul className="mt-3 divide-y divide-slate-50">
            {stats?.recent_activity.map((a, i) => (
              <li key={i} className="py-2.5 text-sm">
                <span className="font-semibold text-[#0B1220]">{a.participant_name}</span>
                {' '}({a.team_name} · {a.registration_id}) entered
                <span className="block text-xs text-[#52627A]">
                  {a.checked_in_at_ist} · by {a.volunteer_name}
                </span>
              </li>
            ))}
            {stats && stats.recent_activity.length === 0 && (
              <li className="py-3 text-sm text-[#52627A]">No entries yet.</li>
            )}
          </ul>
        </section>
        <section className="cyber-card rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-lg font-bold text-[#0B1220]">Attendance</h2>
          <ul className="mt-3 max-h-96 divide-y divide-slate-50 overflow-y-auto">
            {attendance.map((a) => (
              <li key={a.id} className="py-2.5 text-sm">
                <span className="font-semibold text-[#0B1220]">
                  {a.participant_name}{a.is_leader ? ' — Leader' : ''}
                </span>
                {' '}· {a.team_name} ({a.registration_id})
                <span className="block text-xs text-[#52627A]">
                  {a.checked_in_at_ist} · verified by {a.volunteer_name}
                </span>
              </li>
            ))}
            {attendance.length === 0 && (
              <li className="py-3 text-sm text-[#52627A]">No attendance records match.</li>
            )}
          </ul>
        </section>
      </div>
    </main>
  );
}
