import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Megaphone } from 'lucide-react';
import HelpAlerts from '../components/HelpAlerts';
import { getUser } from '../services/authService';
import {
  fetchAnnouncements, fetchHelpRequests, markAnnouncementRead, postAnnouncement,
} from '../services/commsService';
import { HELP_LABELS, type Announcement, type HelpRequest } from '../types/comms';

export default function CommsPage() {
  const role = getUser()?.role;
  const canPost = role === 'admin' || role === 'supervisor';
  const [items, setItems] = useState<Announcement[]>([]);
  const [unread, setUnread] = useState(0);
  const [resolved, setResolved] = useState<HelpRequest[]>([]);
  const [title, setTitle] = useState(''); const [body, setBody] = useState('');
  const [priority, setPriority] = useState('normal');
  const [msg, setMsg] = useState(''); const [error, setError] = useState('');

  async function load() {
    try {
      const d = await fetchAnnouncements();
      setItems(d.announcements); setUnread(d.unread_count);
      if (canPost) setResolved(await fetchHelpRequests('resolved'));
    } catch (e) { setError(e instanceof Error ? e.message : 'Could not load'); }
  }
  useEffect(() => {
    void load();
    const id = setInterval(() => { void load(); }, 15000);
    return () => clearInterval(id);
  }, []); // eslint-disable-line

  const input = 'w-full rounded-lg border border-cyan-200 px-3 py-2.5 text-sm bg-white';
  return (
    <main className="mx-auto w-full max-w-4xl px-4 py-8">
      <Link to="/" className="text-sm font-semibold text-[#0891B2]">← Home</Link>
      <h1 className="mt-2 flex items-center gap-2 text-3xl font-bold text-[#0B1220]">
        <Megaphone className="text-[#0891B2]" /> Announcements
        {unread > 0 && <span className="rounded-full bg-[#DC2626] px-2.5 py-0.5 text-xs font-bold text-white">{unread} unread</span>}
      </h1>
      <p className="mt-1 text-sm text-[#52627A]">
        Admin/supervisor broadcasts reach every logged-in volunteer as a banner.
        Volunteers ask for help from the Scanner page.
      </p>
      {error && <p className="mt-4 rounded-lg bg-red-50 px-4 py-3 text-sm font-semibold text-[#DC2626]">{error}</p>}
      {canPost && (
        <form className="mt-6 cyber-card rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
          onSubmit={async (e) => {
            e.preventDefault(); setError(''); setMsg('');
            try {
              await postAnnouncement(title, body, priority);
              setTitle(''); setBody(''); setPriority('normal');
              setMsg('Announcement posted — volunteers see it within 15 seconds.');
              await load();
            } catch (err) { setError(err instanceof Error ? err.message : 'Post failed'); }
          }}>
          <h2 className="font-bold text-[#0B1220]">Post announcement</h2>
          <input className={`${input} mt-3`} placeholder="Title (e.g. Gate 2 open)"
            value={title} onChange={(e) => setTitle(e.target.value)} required maxLength={160} />
          <textarea className={`${input} mt-3`} placeholder="Message for all volunteers"
            value={body} onChange={(e) => setBody(e.target.value)} required rows={3} maxLength={2000} />
          <div className="mt-3 flex flex-wrap items-center gap-3">
            <select className="rounded-lg border border-cyan-200 px-3 py-2.5 text-sm bg-white"
              value={priority} onChange={(e) => setPriority(e.target.value)}>
              <option value="normal">Normal</option>
              <option value="urgent">Urgent (red banner)</option>
            </select>
            <button className="rounded-lg bg-[#0891B2] px-5 py-2.5 text-sm font-semibold text-white">
              Post to all volunteers</button>
            {msg && <span className="text-sm font-semibold text-[#16A34A]">{msg}</span>}
          </div>
        </form>)}
      <section className="mt-6 space-y-3">
        {items.length === 0 && <p className="text-sm text-[#52627A]">No announcements yet.</p>}
        {items.map((a) => (
          <article key={a.id} className={`rounded-xl border p-5 shadow-sm ${
            a.is_read ? 'border-slate-200 bg-white' : a.priority === 'urgent'
              ? 'border-red-300 bg-red-50' : 'border-blue-200 bg-cyan-50'}`}>
            <h3 className="font-bold text-[#0B1220]">
              {a.priority === 'urgent' ? 'URGENT: ' : ''}{a.title}
              {!a.is_read && <span className="ml-2 rounded-full bg-[#0891B2] px-2 py-0.5 text-xs font-bold text-white">NEW</span>}
            </h3>
            <p className="mt-1 text-sm text-[#0B1220]">{a.body}</p>
            <p className="mt-2 text-xs text-[#52627A]">
              {a.author_name} ({a.author_role}) · {a.created_at_ist}</p>
            {!a.is_read && (
              <button type="button"
                onClick={async () => { await markAnnouncementRead(a.id).catch(() => {}); await load(); }}
                className="mt-3 rounded-lg bg-[#0891B2] px-4 py-2 text-sm font-semibold text-white">
                Mark read</button>)}
          </article>))}
      </section>
      {canPost && <HelpAlerts />}
      {canPost && resolved.length > 0 && (
        <section className="mt-6 cyber-card rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-lg font-bold text-[#0B1220]">Recently resolved help requests</h2>
          <ul className="mt-3 divide-y divide-slate-50">
            {resolved.slice(0, 10).map((h) => (
              <li key={h.id} className="py-2.5 text-sm">
                <b>{HELP_LABELS[h.category]}</b> — {h.message}
                <span className="block text-xs text-[#52627A]">
                  {h.requester_name} · resolved by {h.resolved_by_name} · {h.resolved_at_ist}
                  {h.resolution_note ? ` · ${h.resolution_note}` : ''}</span>
              </li>))}
          </ul>
        </section>)}
    </main>
  );
}
