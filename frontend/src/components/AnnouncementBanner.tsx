import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Megaphone, X } from 'lucide-react';
import { getToken, getUser } from '../services/authService';
import { fetchAnnouncements, markAnnouncementRead } from '../services/commsService';
import type { Announcement } from '../types/comms';

/** Polls every 15s; shows unread announcements as a banner on every page. */
export default function AnnouncementBanner() {
  const [unread, setUnread] = useState<Announcement[]>([]);
  const loggedIn = Boolean(getToken() && getUser());

  async function load() {
    if (!getToken()) { setUnread([]); return; }
    try {
      const d = await fetchAnnouncements();
      setUnread(d.announcements.filter((a) => !a.is_read));
    } catch { /* banner is best-effort; page itself still works */ }
  }
  useEffect(() => {
    if (!loggedIn) return;
    void load();
    const id = setInterval(() => { void load(); }, 15000);
    return () => clearInterval(id);
  }, [loggedIn]); // eslint-disable-line

  if (!loggedIn || unread.length === 0) return null;
  const top = unread[0];
  const urgent = top.priority === 'urgent';
  return (
    <div className={urgent ? 'bg-[#DC2626] text-white' : 'bg-[#0891B2] text-white'}>
      <div className="mx-auto flex w-full max-w-6xl items-start gap-3 px-6 py-3 text-sm">
        <Megaphone size={18} className="mt-0.5 shrink-0" />
        <p className="flex-1">
          <b>{urgent ? 'URGENT: ' : ''}{top.title}</b> — {top.body}
          <span className="block text-xs opacity-80">
            {top.author_name} ({top.author_role}) · {top.created_at_ist}
            {unread.length > 1 ? ` · +${unread.length - 1} more unread` : ''}
          </span>
        </p>
        <Link to="/comms" className="shrink-0 font-semibold underline">View all</Link>
        <button type="button" aria-label="Mark read"
          onClick={async () => { await markAnnouncementRead(top.id).catch(() => {}); void load(); }}
          className="shrink-0 rounded p-1 hover:bg-white/20"><X size={16} /></button>
      </div>
    </div>
  );
}
