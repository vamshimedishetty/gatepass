import { useEffect, useState } from 'react';
import { LifeBuoy } from 'lucide-react';
import { fetchHelpRequests, resolveHelpRequest } from '../services/commsService';
import { HELP_LABELS, type HelpRequest } from '../types/comms';

/** Open volunteer help alerts for admin/supervisor, with resolve. */
export default function HelpAlerts() {
  const [items, setItems] = useState<HelpRequest[]>([]);
  const [error, setError] = useState('');
  async function load() {
    try { setItems(await fetchHelpRequests('open')); }
    catch (e) { setError(e instanceof Error ? e.message : 'Could not load alerts'); }
  }
  useEffect(() => {
    void load();
    const id = setInterval(() => { void load(); }, 15000);
    return () => clearInterval(id);
  }, []); // eslint-disable-line
  return (
    <section className="mt-6 cyber-card rounded-2xl border border-red-200 bg-white p-5 shadow-sm">
      <h2 className="flex items-center gap-2 text-lg font-bold text-[#0B1220]">
        <LifeBuoy className="text-[#DC2626]" /> Volunteer help alerts
        {items.length > 0 && (
          <span className="rounded-full bg-[#DC2626] px-2.5 py-0.5 text-xs font-bold text-white">
            {items.length} open</span>)}
      </h2>
      {error && <p className="mt-2 text-sm font-semibold text-[#DC2626]">{error}</p>}
      {items.length === 0 && !error && (
        <p className="mt-2 text-sm text-[#52627A]">No open help requests. Volunteers raise them from the Scanner page.</p>)}
      <ul className="mt-3 space-y-3">
        {items.map((h) => (
          <li key={h.id} className="rounded-lg border border-red-100 bg-red-50 px-4 py-3 text-sm">
            <p><b className="text-[#DC2626]">{HELP_LABELS[h.category]}</b> — {h.message}</p>
            <p className="mt-1 text-xs text-[#52627A]">
              {h.requester_name} ({h.requester_role}) · {h.created_at_ist}
              {h.team_name ? ` · Team: ${h.team_name} (${h.registration_id})` : ''}
            </p>
            <button type="button"
              onClick={async () => {
                const note = prompt('Resolution note (optional)', '') ?? '';
                try { await resolveHelpRequest(h.id, note); await load(); }
                catch (e) { setError(e instanceof Error ? e.message : 'Resolve failed'); }
              }}
              className="mt-2 rounded-lg bg-[#16A34A] px-4 py-2 text-sm font-semibold text-white">
              Mark resolved</button>
          </li>))}
      </ul>
    </section>
  );
}
