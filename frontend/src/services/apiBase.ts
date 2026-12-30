// Production (Vercel): set VITE_API_BASE_URL=https://your-api.onrender.com
// Development: leave empty, Vite proxy forwards /api to 127.0.0.1:8000.
const base = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, '') ?? '';
if (base) {
  const original = window.fetch.bind(window);
  window.fetch = (input: RequestInfo | URL, init?: RequestInit) => {
    if (typeof input === 'string' && input.startsWith('/api/')) {
      return original(base + input, init);
    }
    return original(input, init);
  };
}
export {};
