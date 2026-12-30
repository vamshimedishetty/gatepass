import { useEffect, useState } from 'react';
import { fetchHealth } from '../services/healthService';
import type { ConnectionState, HealthResponse } from '../types/health';

interface BackendHealth {
  state: ConnectionState;
  health: HealthResponse | null;
  lastCheckedAt: Date | null;
}

const POLL_INTERVAL_MS = 5000;

export function useBackendHealth(): BackendHealth {
  const [state, setState] = useState<ConnectionState>('checking');
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [lastCheckedAt, setLastCheckedAt] = useState<Date | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function check() {
      try {
        const result = await fetchHealth();
        if (cancelled) return;
        setHealth(result);
        setState(result.status === 'ok' ? 'connected' : 'disconnected');
      } catch {
        if (cancelled) return;
        setHealth(null);
        setState('disconnected');
      } finally {
        if (!cancelled) setLastCheckedAt(new Date());
      }
    }

    check();
    const timer = window.setInterval(check, POLL_INTERVAL_MS);
    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, []);

  return { state, health, lastCheckedAt };
}
