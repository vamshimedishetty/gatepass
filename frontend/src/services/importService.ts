import { authHeaders } from './authService';
import type { BulkQrResult, ImportCommit, ImportHistoryItem, ImportPreview, QrLookup } from '../types/importer';

async function postFile<T>(path: string, file: File, format: string,
                           mapping?: Record<string, string | null>): Promise<T> {
  const form = new FormData();
  form.append('file', file);
  form.append('sheet_format', format);
  if (mapping) form.append('mapping', JSON.stringify(mapping));
  const r = await fetch(path, { method: 'POST', body: form, headers: authHeaders() });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Request failed');
  return data as T;
}

export const previewImport = (file: File, format: string,
                              mapping?: Record<string, string | null>) =>
  postFile<ImportPreview>('/api/import/preview', file, format, mapping);

export const commitImport = (file: File, format: string,
                             mapping: Record<string, string | null>) =>
  postFile<ImportCommit>('/api/import/commit', file, format, mapping);

export async function importHistory(): Promise<ImportHistoryItem[]> {
  const r = await fetch('/api/import/history',{headers:authHeaders()});
  if (!r.ok) throw new Error('Could not load import history');
  return r.json();
}

export async function bulkGenerateQr(): Promise<BulkQrResult> {
  const r = await fetch('/api/import/bulk-qr', { method: 'POST', headers: authHeaders() });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Bulk QR failed');
  return data;
}

/** Extract the token from a scanned QR payload or pasted text. */
export function parseQrToken(raw: string): string {
  const text = raw.trim();
  // New GatePass payloads plus legacy passes issued before the rename.
  for (const prefix of ['GATEPASS:v1:', 'HACKENTRY:v1:']) {
    if (text.startsWith(prefix)) return text.slice(prefix.length).trim();
  }
  return text;
}

export async function lookupQr(raw: string): Promise<QrLookup> {
  const token = parseQrToken(raw);
  if (!token) throw new Error('Empty QR code');
  const r = await fetch(`/api/qr-lookup/${encodeURIComponent(token)}`,{headers:authHeaders()});
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Invalid QR pass');
  return data;
}
