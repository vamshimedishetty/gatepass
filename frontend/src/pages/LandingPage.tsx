import { LayoutDashboard, QrCode, ScanLine, Users } from 'lucide-react';
import { Link } from 'react-router-dom';
import BackendStatus from '../components/BackendStatus';
import { useBackendHealth } from '../hooks/useBackendHealth';

const PLANNED = [
  {
    icon: Users,
    title: 'Teams & participants',
    text: 'Import registered teams from Excel/CSV with preview. (Milestone 4)',
  },
  {
    icon: QrCode,
    title: 'QR entry passes',
    text: 'One unique QR pass per team, bulk-generate for all teams. (Milestone 3+4)',
  },
  {
    icon: ScanLine,
    title: 'Scanner & attendance',
    text: 'Volunteer scanning with individual entry confirmation. (Milestones 5+6)',
  },
];

export default function LandingPage() {
  const { state, health, lastCheckedAt } = useBackendHealth();

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-3xl flex-col justify-center px-6 py-16">
      <p className="text-sm font-semibold uppercase tracking-wide text-[#0891B2]">
        Milestone 12 — Interface Refresh
      </p>
      <h1 className="brand-text mt-2 text-4xl font-bold tracking-tight">
        GatePass
      </h1>
      <p className="mt-3 max-w-xl text-base leading-relaxed text-[#52627A]">
        QR-based entry management for a 24-hour hackathon. Import teams from Excel/CSV, generate QR passes, scan at the gate, confirm individual entry, and watch live counts.
      </p>

      <div className="mt-8">
        <BackendStatus state={state} health={health} lastCheckedAt={lastCheckedAt} />
      </div>

      <div className="mt-6 flex flex-wrap gap-3">
        <Link to="/login" className="rounded-lg bg-[#0891B2] px-4 py-2 text-sm font-semibold text-white">Login</Link>
        <Link to="/teams" className="rounded-lg bg-[#0891B2] px-4 py-2 text-sm font-semibold text-white">Open Teams</Link>
        <Link to="/import" className="rounded-lg border border-cyan-200 bg-white px-4 py-2 text-sm font-semibold">Import Excel</Link>
        <Link to="/scanner" className="rounded-lg border border-cyan-200 bg-white px-4 py-2 text-sm font-semibold">Scanner</Link>
        <Link to="/distribution" className="rounded-lg border border-cyan-200 bg-white px-4 py-2 text-sm font-semibold">Distribution</Link>
        <Link to="/users" className="rounded-lg border border-cyan-200 bg-white px-4 py-2 text-sm font-semibold">Users</Link>
        <Link to="/dashboard" className="flex items-center gap-1.5 rounded-lg border border-cyan-200 bg-white px-4 py-2 text-sm font-semibold"><LayoutDashboard size={16} /> Dashboard</Link>
      </div>
      <div className="mt-8 grid gap-4 sm:grid-cols-3">
        {PLANNED.map(({ icon: Icon, title, text }) => (
          <section
            key={title}
            className="cyber-card rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
          >
            <Icon className="h-6 w-6 text-[#0891B2]" aria-hidden />
            <h2 className="mt-3 text-sm font-semibold text-[#0B1220]">{title}</h2>
            <p className="mt-1 text-sm leading-relaxed text-[#52627A]">{text}</p>
          </section>
        ))}
      </div>
    </main>
  );
}
