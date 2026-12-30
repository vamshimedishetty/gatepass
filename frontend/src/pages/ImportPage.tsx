import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { AlertTriangle, CheckCircle2, FileSpreadsheet, QrCode, Upload } from 'lucide-react';
import {
  bulkGenerateQr, commitImport, importHistory, previewImport,
} from '../services/importService';
import type { ImportCommit, ImportHistoryItem, ImportPreview } from '../types/importer';

const FIELD_LABELS: Record<string, string> = {
  registration_id: 'Registration ID', team_name: 'Team name', college: 'College',
  leader_name: 'Leader name', leader_email: 'Leader email', leader_phone: 'Leader phone',
  participant_name: 'Participant name', email: 'Email', phone: 'Phone',
  is_leader: 'Is leader (yes/no)',
};
const label = (f: string) => FIELD_LABELS[f] ??
  f.replace(/member(\d)_(name|email|phone)/, 'Member $1 $2');

export default function ImportPage() {
  const [file, setFile] = useState<File | null>(null);
  const [format, setFormat] = useState('auto');
  const [preview, setPreview] = useState<ImportPreview | null>(null);
  const [mapping, setMapping] = useState<Record<string, string | null>>({});
  const [result, setResult] = useState<ImportCommit | null>(null);
  const [history, setHistory] = useState<ImportHistoryItem[]>([]);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState('');
  const [bulkMsg, setBulkMsg] = useState('');

  const loadHistory = () => importHistory().then(setHistory).catch(() => {});
  useEffect(() => { loadHistory(); }, []);

  async function runPreview(withMapping?: Record<string, string | null>) {
    if (!file) { setError('Choose an Excel (.xlsx) or CSV file first'); return; }
    setError(''); setResult(null); setBusy('preview');
    try {
      const p = await previewImport(file, format, withMapping);
      setPreview(p); setMapping(p.mapping);
    } catch (e) { setError(e instanceof Error ? e.message : 'Preview failed'); }
    finally { setBusy(''); }
  }

  async function runCommit() {
    if (!file || !preview) return;
    setError(''); setBusy('commit');
    try {
      const r = await commitImport(file, preview.sheet_format, mapping);
      setResult(r); setPreview(null); await loadHistory();
    } catch (e) { setError(e instanceof Error ? e.message : 'Import failed'); }
    finally { setBusy(''); }
  }

  async function runBulk() {
    setError(''); setBulkMsg(''); setBusy('bulk');
    try {
      const r = await bulkGenerateQr();
      setBulkMsg(`QR passes ready for all ${r.total_teams} teams ` +
        `(${r.created} newly generated, ${r.already_existing} already had one). ` +
        'Email/WhatsApp sending comes in a later milestone — nothing was sent.');
    } catch (e) { setError(e instanceof Error ? e.message : 'Bulk QR failed'); }
    finally { setBusy(''); }
  }

  const input = 'w-full rounded-lg border border-cyan-200 px-3 py-2 text-sm bg-white';
  return (
    <main className="mx-auto w-full max-w-5xl px-6 py-10">
      <Link to="/" className="text-sm font-semibold text-[#0891B2]">← Home</Link>
      <h1 className="mt-2 flex items-center gap-2 text-3xl font-bold text-[#0B1220]">
        <FileSpreadsheet className="text-[#0891B2]" /> Import teams
      </h1>
      <p className="mt-1 text-sm text-[#52627A]">
        Milestone 4 — upload the registration Excel/CSV, check the preview,
        fix column mapping if needed, then import. Nothing is saved until you
        click Import. The same file cannot be imported twice.
      </p>
      {error && <p className="mt-4 rounded-lg bg-red-50 px-4 py-3 text-sm text-[#DC2626]">{error}</p>}
      {bulkMsg && <p className="mt-4 rounded-lg bg-green-50 px-4 py-3 text-sm text-[#16A34A]">{bulkMsg}</p>}
      {result && (
        <p className="mt-4 flex items-start gap-2 rounded-lg bg-green-50 px-4 py-3 text-sm text-[#16A34A]">
          <CheckCircle2 size={18} className="mt-0.5 shrink-0" />
          Imported {result.teams_created} teams ({result.participants_created} participants)
          from {result.filename}. {result.teams_skipped > 0 &&
            `${result.teams_skipped} team(s) skipped due to errors.`}
        </p>
      )}

      <section className="mt-6 cyber-card rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="grid gap-3 sm:grid-cols-[1fr_auto_auto]">
          <input type="file" accept=".xlsx,.xlsm,.csv" className={input}
            onChange={(e) => { setFile(e.target.files?.[0] ?? null); setPreview(null); }} />
          <select className={input} value={format} onChange={(e) => setFormat(e.target.value)}>
            <option value="auto">Auto-detect format</option>
            <option value="team">One row per team</option>
            <option value="participant">One row per participant</option>
          </select>
          <button type="button" disabled={!file || busy === 'preview'}
            onClick={() => runPreview()}
            className="flex items-center gap-1 rounded-lg bg-[#0891B2] px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">
            <Upload size={16} /> {busy === 'preview' ? 'Reading…' : 'Preview'}
          </button>
        </div>
        <p className="mt-3 text-xs text-[#52627A]">
          Team format columns: Registration ID, Team Name, College, Leader Name,
          Leader Email/Phone, Member 2–4 Name. Participant format: one row per
          member with an “Is Leader” yes/no column.
        </p>
      </section>

      {preview && (
        <section className="mt-6 cyber-card rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="font-semibold text-[#0B1220]">
            Preview — {preview.filename} ({preview.rows_total} rows,{' '}
            {preview.sheet_format === 'team' ? 'one row per team' : 'one row per participant'})
          </h2>
          {preview.already_imported && (
            <p className="mt-3 flex items-center gap-2 rounded-lg bg-amber-50 px-4 py-3 text-sm text-[#F59E0B]">
              <AlertTriangle size={18} /> This exact file was already imported.
              Importing again is blocked.
            </p>
          )}

          <h3 className="mt-5 text-sm font-semibold text-[#0B1220]">Column mapping</h3>
          <div className="mt-2 grid gap-3 sm:grid-cols-2">
            {preview.fields.map((f) => (
              <label key={f} className="text-sm text-[#52627A]">
                {label(f)}{preview.required_fields.includes(f) ? ' *' : ''}
                <select className={`${input} mt-1`} value={mapping[f] ?? ''}
                  onChange={(e) => setMapping({ ...mapping, [f]: e.target.value || null })}>
                  <option value="">— not in sheet —</option>
                  {preview.headers.map((h) => <option key={h} value={h}>{h}</option>)}
                </select>
              </label>
            ))}
          </div>
          <button type="button" disabled={busy === 'preview'}
            onClick={() => runPreview(mapping)}
            className="mt-3 rounded-lg border border-cyan-200 px-4 py-2 text-sm disabled:opacity-50">
            Re-check with this mapping
          </button>

          <h3 className="mt-6 text-sm font-semibold text-[#0B1220]">
            Valid teams: {preview.valid_teams.length}
          </h3>
          <ul className="mt-2 space-y-1 text-sm text-[#52627A]">
            {preview.valid_teams.slice(0, 20).map((t) => (
              <li key={t.registration_id}>
                <span className="font-medium text-[#0B1220]">{t.name}</span>{' '}
                ({t.registration_id}) · {t.college} ·{' '}
                {t.participants.map((p) => p.name + (p.is_leader ? ' (Leader)' : '')).join(', ')}
              </li>
            ))}
            {preview.valid_teams.length > 20 &&
              <li>…and {preview.valid_teams.length - 20} more</li>}
          </ul>

          {preview.errors.length > 0 && (
            <>
              <h3 className="mt-6 flex items-center gap-1 text-sm font-semibold text-[#DC2626]">
                <AlertTriangle size={16} /> Problems ({preview.errors.length}) —
                these teams will be skipped
              </h3>
              <ul className="mt-2 space-y-1 text-sm text-[#DC2626]">
                {preview.errors.map((e, i) => (
                  <li key={i}>Row {e.row}{e.registration_id ? ` (${e.registration_id})` : ''}: {e.message}</li>
                ))}
              </ul>
            </>
          )}

          <button type="button"
            disabled={busy === 'commit' || preview.valid_teams.length === 0 || preview.already_imported}
            onClick={runCommit}
            className="mt-6 rounded-lg bg-[#16A34A] px-5 py-2.5 text-sm font-semibold text-white disabled:opacity-50">
            {busy === 'commit' ? 'Importing…' :
              `Import ${preview.valid_teams.length} valid team(s)`}
          </button>
        </section>
      )}

      <section className="mt-6 cyber-card rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="font-semibold text-[#0B1220]">QR passes for all teams</h2>
        <p className="mt-1 text-sm text-[#52627A]">
          Generates a pass for every team that does not have one yet. Teams that
          already have a pass keep the same QR. Sending by email/WhatsApp is a
          later milestone — this only generates.
        </p>
        <button type="button" disabled={busy === 'bulk'} onClick={runBulk}
          className="mt-3 flex items-center gap-1 rounded-lg bg-[#0891B2] px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">
          <QrCode size={16} /> {busy === 'bulk' ? 'Generating…' : 'Generate QR for all teams'}
        </button>
      </section>

      {history.length > 0 && (
        <section className="mt-6 cyber-card rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="font-semibold text-[#0B1220]">Import history</h2>
          <ul className="mt-2 space-y-1 text-sm text-[#52627A]">
            {history.map((h) => (
              <li key={h.id}>
                {h.filename} — {h.teams_created} teams, {h.participants_created}{' '}
                participants, {h.teams_skipped} skipped ·{' '}
                {new Date(h.created_at).toLocaleString('en-IN')}
              </li>
            ))}
          </ul>
        </section>
      )}
    </main>
  );
}
