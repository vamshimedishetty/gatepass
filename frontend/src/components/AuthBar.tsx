import { Link, NavLink, useNavigate } from 'react-router-dom';
import {
  FileSpreadsheet, LayoutDashboard, LogOut, Megaphone, QrCode, ScanLine,
  ScrollText, Send, UserCog, Users, UtensilsCrossed,
} from 'lucide-react';
import { getUser, logout } from '../services/authService';
import type { Role } from '../types/auth';

type NavItem = { to: string; label: string; icon: typeof Users; roles: Role[] };

const NAV: NavItem[] = [
  { to: '/scanner', label: 'Scanner', icon: ScanLine, roles: ['admin', 'supervisor', 'volunteer'] },
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard, roles: ['admin', 'supervisor'] },
  { to: '/teams', label: 'Teams', icon: Users, roles: ['admin'] },
  { to: '/import', label: 'Import', icon: FileSpreadsheet, roles: ['admin'] },
  { to: '/distribution', label: 'Distribution', icon: Send, roles: ['admin'] },
  { to: '/food', label: 'Food', icon: UtensilsCrossed, roles: ['admin'] },
  { to: '/comms', label: 'Announce', icon: Megaphone, roles: ['admin', 'supervisor', 'volunteer'] },
  { to: '/users', label: 'Users', icon: UserCog, roles: ['admin'] },
  { to: '/audit', label: 'Audit', icon: ScrollText, roles: ['admin', 'supervisor'] },
];

/* Milestone 12 shell: left sidebar on desktop, bottom nav on phone.
   Same routes/roles as before — presentation only. */
export default function AuthBar() {
  const user = getUser();
  const nav = useNavigate();
  if (!user) return null;
  const items = NAV.filter((i) => i.roles.includes(user.role));
  const doLogout = async () => { await logout(); nav('/login'); };

  return (
    <>
      {/* Desktop sidebar */}
      <aside className="fixed inset-y-0 left-0 z-40 hidden w-60 flex-col border-r border-cyan-200/70 bg-white/85 backdrop-blur lg:flex">
        <Link to="/" className="flex items-center gap-2 px-5 pb-4 pt-6">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#0891B2] text-white">
            <QrCode size={22} />
          </span>
          <span className="leading-tight">
            <span className="brand-text block font-mono text-base font-bold uppercase">GatePass</span>
            <span className="block font-mono text-xs font-semibold uppercase tracking-widest text-[#52627A]">
              QR Entry
            </span>
          </span>
        </Link>
        <nav className="flex-1 space-y-1 overflow-y-auto px-3">
          {items.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-xl px-3.5 py-3 text-sm font-semibold transition ${
                  isActive
                    ? 'bg-[#0891B2] text-white'
                    : 'text-[#334155] hover:bg-cyan-50 hover:text-[#0E7490]'
                }`
              }
            >
              <Icon size={19} /> {label}
            </NavLink>
          ))}
        </nav>
        <div className="border-t border-cyan-100 px-5 py-4">
          <p className="truncate text-sm font-bold text-[#0B1220]">{user.display_name}</p>
          <p className="font-mono text-xs uppercase tracking-widest text-[#C026D3]">{user.role}</p>
          <button
            onClick={doLogout}
            className="mt-3 flex items-center gap-2 text-sm font-semibold text-[#DC2626] hover:underline"
          >
            <LogOut size={16} /> Logout
          </button>
        </div>
      </aside>

      {/* Phone / tablet: top brand bar + bottom nav with big touch targets */}
      <header className="sticky top-0 z-40 flex items-center gap-2 border-b border-cyan-200/70 bg-white/90 px-4 py-3 backdrop-blur lg:hidden">
        <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#0891B2] text-white">
          <QrCode size={18} />
        </span>
        <span className="brand-text font-mono text-sm font-bold uppercase">GatePass</span>
        <span className="flex-1" />
        <span className="text-xs font-semibold text-[#52627A]">
          {user.display_name} · <span className="capitalize">{user.role}</span>
        </span>
        <button onClick={doLogout} aria-label="Logout" className="p-1.5 text-[#DC2626]">
          <LogOut size={18} />
        </button>
      </header>
      <nav className="fixed inset-x-0 bottom-0 z-40 flex overflow-x-auto border-t border-cyan-200/80 bg-white/95 pb-[env(safe-area-inset-bottom)] backdrop-blur lg:hidden">
        {items.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              `flex min-w-[72px] flex-1 flex-col items-center gap-0.5 px-1 py-2.5 text-[11px] font-bold ${
                isActive ? 'text-[#0E7490]' : 'text-[#64748B]'
              }`
            }
          >
            {({ isActive }) => (
              <>
                <span
                  className={`flex h-8 w-12 items-center justify-center rounded-full ${
                    isActive ? 'bg-[#0891B2] text-white' : ''
                  }`}
                >
                  <Icon size={19} />
                </span>
                {label}
              </>
            )}
          </NavLink>
        ))}
      </nav>
    </>
  );
}
