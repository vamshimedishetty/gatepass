import { CheckCircle2, Loader2, XCircle } from 'lucide-react';
import type { ConnectionState, HealthResponse } from '../types/health';

interface Props {
  state: ConnectionState;
  health: HealthResponse | null;
  lastCheckedAt: Date | null;
}

const LABELS: Record<ConnectionState, string> = {
  checking: 'Checking backend…',
  connected: 'Backend connected',
  disconnected: 'Backend not reachable',
};

export default function BackendStatus({ state, health, lastCheckedAt }: Props) {
  const icon =
    state === 'connected' ? (
      <CheckCircle2 className="h-5 w-5 text-[#16A34A]" aria-hidden />
    ) : state === 'disconnected' ? (
      <XCircle className="h-5 w-5 text-[#DC2626]" aria-hidden />
    ) : (
      <Loader2 className="h-5 w-5 animate-spin text-[#52627A]" aria-hidden />
    );

  return (
    <div className="cyber-card rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex items-center gap-3">
        {icon}
        <p className="text-base font-semibold text-[#0B1220]">{LABELS[state]}</p>
      </div>
      <dl className="mt-4 space-y-1 text-sm text-[#52627A]">
        <div className="flex justify-between gap-4">
          <dt>Endpoint</dt>
          <dd className="font-mono text-[#0B1220]">GET /api/health</dd>
        </div>
        {health && (
          <>
            <div className="flex justify-between gap-4">
              <dt>Service</dt>
              <dd className="font-mono text-[#0B1220]">{health.service}</dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt>Version</dt>
              <dd className="font-mono text-[#0B1220]">{health.version}</dd>
            </div>
          </>
        )}
        {lastCheckedAt && (
          <div className="flex justify-between gap-4">
            <dt>Last checked</dt>
            <dd className="text-[#0B1220]">
              {lastCheckedAt.toLocaleTimeString('en-IN')}
            </dd>
          </div>
        )}
      </dl>
      {state === 'disconnected' && (
        <p className="mt-4 text-sm text-[#52627A]">
          Start the backend, then this indicator updates automatically:
          <code className="mt-1 block rounded bg-slate-100 px-2 py-1 font-mono text-xs text-[#0B1220]">
            uvicorn app.main:app --reload --port 8000
          </code>
        </p>
      )}
    </div>
  );
}
