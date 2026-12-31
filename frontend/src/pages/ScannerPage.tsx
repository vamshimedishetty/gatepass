import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { Html5Qrcode } from 'html5-qrcode';
import {
  Camera, CameraOff, CheckCircle2, ImageUp, ScanLine, XCircle,
} from 'lucide-react';
import { lookupQr, parseQrToken } from '../services/importService';
import { confirmEntry } from '../services/attendanceService';
import { manualAdmission, manualLookup, movement } from '../services/operationsService';
import { getUser } from '../services/authService';
import { createHelpRequest } from '../services/commsService';
import { HELP_LABELS, type HelpCategory } from '../types/comms';
import type { ConfirmEntryResult } from '../types/attendance';
import type { QrLookup } from '../types/importer';
import { listMeals, overrideFood, redeemFood } from '../services/foodService';
import type { Meal, RedeemResult } from '../types/food';

const READER_ID = 'qr-reader';

export default function ScannerPage() {
  const scannerRef = useRef<Html5Qrcode | null>(null);
  const lastTokenRef = useRef('');
  const [cameraOn, setCameraOn] = useState(false);
  const [manual, setManual] = useState('');
  const [result, setResult] = useState<QrLookup | null>(null);
  const [invalid, setInvalid] = useState('');
  const [busy, setBusy] = useState(false);
  const [rawToken, setRawToken] = useState('');
  const [selected, setSelected] = useState<number[]>([]);
  const volunteer = getUser()?.display_name ?? '';
  const [confirming, setConfirming] = useState(false);
  const [confirmResult, setConfirmResult] = useState<ConfirmEntryResult | null>(null);
  const [confirmError, setConfirmError] = useState('');
  const [moveSelected, setMoveSelected] = useState<number[]>([]);
  const [moveMsg, setMoveMsg] = useState('');
  const role = getUser()?.role;
  const [manualQ, setManualQ] = useState('');
  const [manualTeams, setManualTeams] = useState<QrLookup[]>([]);
  const [manualTeam, setManualTeam] = useState<QrLookup | null>(null);
  const [manualIds, setManualIds] = useState<number[]>([]);
  const [manualReason, setManualReason] = useState('');
  const [manualMsg, setManualMsg] = useState('');
  const [helpCategory, setHelpCategory] = useState<HelpCategory>('other');
  const [helpMsg, setHelpMsg] = useState('');
  const [helpSent, setHelpSent] = useState('');
  const [mode, setMode] = useState<'entry' | 'food'>('entry');
  const [foodResult, setFoodResult] = useState<RedeemResult | null>(null);
  const [foodToken, setFoodToken] = useState('');
  const [meals, setMeals] = useState<Meal[]>([]);
  const [overrideMeal, setOverrideMeal] = useState<number | ''>('');
  const [overrideReason, setOverrideReason] = useState('');
  useEffect(() => { if (mode === 'food') listMeals().then(setMeals).catch(() => {}); }, [mode]);

  async function handleRaw(raw: string) {
    if (mode === 'food') {
      const key = raw.trim();
      if (!key || key === lastTokenRef.current) return;
      lastTokenRef.current = key;
      setBusy(true); setInvalid(''); setFoodResult(null);
      try {
        const res = await redeemFood(raw);
        setFoodResult(res); setFoodToken(raw);
        navigator.vibrate?.(res.status === 'redeemed' ? 200 : [80, 60, 80]);
      } catch (e) {
        setInvalid(e instanceof Error ? e.message : 'Food redeem failed');
        navigator.vibrate?.([80, 60, 80]);
      } finally { setBusy(false); }
      return;
    }
    const token = parseQrToken(raw);
    if (!token || token === lastTokenRef.current) return; // ignore repeat scans
    lastTokenRef.current = token;
    setBusy(true); setInvalid(''); setResult(null);
    setConfirmResult(null); setConfirmError('');
    try {
      const lookup = await lookupQr(raw);
      setResult(lookup); setRawToken(raw);
      setSelected(lookup.members.filter((m) => m.entry_status !== 'entered')
        .map((m) => m.id));
      navigator.vibrate?.(120);
    } catch (e) {
      setInvalid(e instanceof Error ? e.message : 'Invalid QR pass');
      navigator.vibrate?.([80, 60, 80]);
    } finally { setBusy(false); }
  }

  async function startCamera() {
    setInvalid('');
    try {
      const scanner = new Html5Qrcode(READER_ID);
      scannerRef.current = scanner;
      await scanner.start(
        { facingMode: 'environment' },
        { fps: 10, qrbox: { width: 260, height: 260 } },
        (decoded) => { void handleRaw(decoded); },
        () => { /* per-frame decode misses are normal */ },
      );
      setCameraOn(true);
    } catch {
      setInvalid('Camera could not start. Allow camera permission, or use ' +
        'manual entry / image upload below. Camera needs HTTPS or localhost.');
    }
  }

  async function stopCamera() {
    try { await scannerRef.current?.stop(); } catch { /* already stopped */ }
    scannerRef.current = null;
    setCameraOn(false);
  }

  useEffect(() => () => { void stopCamera(); }, []);

  async function onImage(file: File | undefined) {
    if (!file) return;
    setInvalid('');
    try {
      const scanner = new Html5Qrcode(READER_ID);
      const decoded = await scanner.scanFile(file, false);
      lastTokenRef.current = '';
      await handleRaw(decoded);
    } catch {
      setInvalid('No QR code found in that image');
    }
  }

  function reset() {
    lastTokenRef.current = '';
    setFoodResult(null); setFoodToken(''); setOverrideReason('');
    setResult(null); setInvalid(''); setManual('');
    setSelected([]); setConfirmResult(null); setConfirmError('');
  }

  async function onMovement(action: 'exit' | 'reentry') {
    if (!result || moveSelected.length === 0) return;
    setConfirmError(''); setMoveMsg('');
    try {
      const res = await movement(rawToken, moveSelected, action);
      setResult(res.lookup); setMoveSelected([]);
      setMoveMsg(`${action === 'exit' ? 'Exit' : 'Re-entry'} recorded: ${res.moved.join(', ') || 'nobody'}` +
        (res.skipped.length ? `. Skipped: ${res.skipped.join(', ')}` : ''));
      navigator.vibrate?.(200);
    } catch (e) {
      setConfirmError(e instanceof Error ? e.message : 'Movement failed');
    }
  }
  async function onManualSearch() {
    setManualMsg('');
    try { setManualTeams(await manualLookup(manualQ)); }
    catch (e) { setManualMsg(e instanceof Error ? e.message : 'Search failed'); }
  }
  async function onManualAdmit() {
    if (!manualTeam || manualIds.length === 0 || manualReason.trim().length < 3) {
      setManualMsg('Select members and type the reason (ID verified etc.)'); return;
    }
    try {
      const res = await manualAdmission(manualTeam.team_id, manualIds, manualReason);
      setManualTeam(res.lookup); setManualIds([]);
      setManualMsg(`Admitted: ${res.admitted.map((a) => a.name).join(', ') || 'nobody new'}` +
        (res.already_entered.length ? `. Already entered: ${res.already_entered.map((a) => a.name).join(', ')}` : ''));
    } catch (e) { setManualMsg(e instanceof Error ? e.message : 'Manual admission failed'); }
  }
  function toggle(id: number) {
    setSelected((prev) => prev.includes(id)
      ? prev.filter((x) => x !== id) : [...prev, id]);
  }

  async function onConfirm() {
    if (!result || selected.length === 0) return;
    setConfirming(true); setConfirmError('');
    try {
      const res = await confirmEntry(rawToken, selected);
      setConfirmResult(res); setResult(res.lookup); setSelected([]);
      navigator.vibrate?.(200);
    } catch (e) {
      setConfirmError(e instanceof Error ? e.message
        : 'Confirm failed — do not admit until this succeeds');
      navigator.vibrate?.([80, 60, 80]);
    } finally { setConfirming(false); }
  }

  const input = 'w-full rounded-lg border border-cyan-200 px-3 py-3 text-base bg-white';
  return (
    <main className="mx-auto w-full max-w-xl px-4 py-8">
      <Link to="/" className="text-sm font-semibold text-[#0891B2]">← Home</Link>
      <h1 className="mt-2 flex items-center gap-2 text-3xl font-bold text-[#0B1220]">
        <ScanLine className="text-[#0891B2]" /> Scanner
      </h1>
      <p className="mt-1 text-sm text-[#52627A]">
        {mode === 'entry'
          ? 'Scan a team QR, verify college IDs, select who is present, then Confirm Entry. Scanning alone admits nobody.'
          : 'Scan a member food QR — the meal open right now is redeemed automatically. No ticking.'}
      </p>
      <div className="mt-4 grid grid-cols-2 gap-2 rounded-xl border border-cyan-200 bg-white p-1.5">
        <button type="button" onClick={() => { setMode('entry'); reset(); }}
          className={`rounded-lg px-4 py-3 text-base font-bold ${mode === 'entry' ? 'bg-[#0891B2] text-white' : 'text-[#52627A]'}`}>
          Entry mode</button>
        <button type="button" onClick={() => { setMode('food'); reset(); }}
          className={`rounded-lg px-4 py-3 text-base font-bold ${mode === 'food' ? 'bg-[#EA580C] text-white' : 'text-[#52627A]'}`}>
          Food mode</button>
      </div>
      {mode === 'food' && (
        <p className="mt-3 rounded-lg bg-orange-50 px-4 py-3 text-sm font-semibold text-[#9A3412]">
          {meals.find((m) => m.status === 'open')
            ? `Open now: ${meals.find((m) => m.status === 'open')!.name} (until ${meals.find((m) => m.status === 'open')!.ends_at_ist})`
            : 'No meal session open right now.'}
        </p>)}

      <div id={READER_ID} className="scanner-frame mt-5 overflow-hidden rounded-2xl bg-black/90" />
      <div className="mt-4 flex gap-3">
        {!cameraOn ? (
          <button type="button" onClick={startCamera}
            className="flex flex-1 items-center justify-center gap-2 rounded-lg bg-[#0891B2] px-4 py-3.5 text-base font-semibold text-white">
            <Camera size={20} /> Start camera
          </button>
        ) : (
          <button type="button" onClick={stopCamera}
            className="flex flex-1 items-center justify-center gap-2 rounded-lg border border-cyan-200 bg-white px-4 py-3.5 text-base font-semibold">
            <CameraOff size={20} /> Stop camera
          </button>
        )}
        <label className="flex flex-1 cursor-pointer items-center justify-center gap-2 rounded-lg border border-cyan-200 bg-white px-4 py-3.5 text-base font-semibold">
          <ImageUp size={20} /> QR image
          <input type="file" accept="image/*" className="hidden"
            onChange={(e) => void onImage(e.target.files?.[0])} />
        </label>
      </div>

      <form className="mt-4 flex gap-3"
        onSubmit={(e) => { e.preventDefault(); lastTokenRef.current = ''; void handleRaw(manual); }}>
        <input className={input} placeholder="Or paste QR code / token"
          value={manual} onChange={(e) => setManual(e.target.value)} />
        <button type="submit" disabled={busy}
          className="rounded-lg bg-[#0B1220] px-5 py-3 text-base font-semibold text-white disabled:opacity-50">
          Check
        </button>
      </form>

      {busy && <p className="mt-4 text-sm text-[#52627A]">Checking…</p>}

      {invalid && (
        <section className="mt-5 rounded-xl border border-red-200 bg-red-50 p-5">
          <p className="flex items-center gap-2 text-lg font-bold text-[#DC2626]">
            <XCircle /> Invalid QR pass
          </p>
          <p className="mt-1 text-sm text-[#DC2626]">{invalid}. Do not admit.
            Ask the team to show the original pass, or call a supervisor.</p>
          <button type="button" onClick={reset}
            className="mt-4 rounded-lg bg-[#DC2626] px-5 py-3 font-semibold text-white">
            Scan next
          </button>
        </section>
      )}

      {result && (
        <section className="mt-5 success-pop cyber-card rounded-2xl border border-green-300 bg-white p-5 shadow-sm">
          <p className="flex items-center gap-2 text-lg font-bold text-[#16A34A]">
            <CheckCircle2 /> Valid pass
          </p>
          <h2 className="mt-2 text-2xl font-bold text-[#0B1220]">{result.team_name}</h2>
          <p className="text-sm text-[#52627A]">
            {result.registration_id} · {result.college} · {result.member_count} member(s)
            {result.leader_name ? ` · Leader: ${result.leader_name}` : ''}
          </p>
          {result.admin_note && (
            <p className="mt-3 rounded-lg bg-red-50 px-4 py-3 text-sm font-semibold text-[#DC2626]">
              Admin note: {result.admin_note}</p>)}
          <ul className="mt-4 divide-y divide-slate-100">
            {result.members.map((m) => {
              const entered = m.entry_status === 'entered';
              return (
                <li key={m.id}>
                  <label className={`flex items-center gap-3 py-3 ${entered ? 'opacity-70' : 'cursor-pointer'}`}>
                    <input type="checkbox"
                      checked={entered ? moveSelected.includes(m.id) : selected.includes(m.id)}
                      onChange={() => entered
                        ? setMoveSelected((prev) => prev.includes(m.id) ? prev.filter((x) => x !== m.id) : [...prev, m.id])
                        : toggle(m.id)}
                      className="h-6 w-6 shrink-0 accent-[#16A34A]" />
                    <span className="flex-1">
                      <span className="block text-base font-medium text-[#0B1220]">
                        {m.name}{m.is_leader ? ' — Leader' : ''}
                      </span>
                      {entered && m.checked_in_at_ist && (
                        <span className="block text-xs text-[#52627A]">
                          Entered {m.checked_in_at_ist}
                          {m.volunteer_name ? ` · by ${m.volunteer_name}` : ''}
                        </span>
                      )}
                    </span>
                    <span className={`rounded-full px-3 py-1 text-xs font-semibold ${
                      m.presence === 'inside' ? 'bg-green-100 text-[#16A34A]'
                        : m.presence === 'outside' ? 'bg-amber-100 text-[#92400E]'
                        : 'bg-slate-100 text-[#52627A]'}`}>
                      {m.presence === 'inside' ? 'Inside' : m.presence === 'outside' ? 'Outside' : 'Not entered'}
                    </span>
                  </label>
                </li>
              );
            })}
          </ul>
          <p className="mt-3 rounded-lg bg-amber-50 px-4 py-3 text-sm text-[#92400E]">
            Verify each selected member's college ID before confirming.
            {result.inside_count} inside now · {result.checked_in_count} of {result.member_count} entered at least once. Tick entered members for exit / re-entry.
          </p>
          {confirmResult && (
            <p className="mt-3 rounded-lg bg-green-50 px-4 py-3 text-sm font-semibold text-[#16A34A]">
              {confirmResult.admitted.length > 0
                ? `Admitted: ${confirmResult.admitted.map((a) => a.name).join(', ')}. `
                : ''}
              {confirmResult.already_entered.length > 0
                ? `Already entered earlier: ${confirmResult.already_entered.map((a) => a.name).join(', ')}.`
                : ''}
            </p>
          )}
          {confirmError && (
            <p className="mt-3 rounded-lg bg-red-50 px-4 py-3 text-sm font-semibold text-[#DC2626]">
              {confirmError}
            </p>
          )}
          <p className="mt-4 text-sm text-[#52627A]">Confirming as <b>{volunteer}</b> (logged in)</p>
          <button type="button" onClick={onConfirm}
            disabled={confirming || selected.length === 0}
            className="mt-3 w-full rounded-lg bg-[#16A34A] px-5 py-4 text-base font-bold text-white disabled:opacity-50">
            {confirming ? 'Confirming…'
              : selected.length === 0 ? 'All selected members entered'
              : `Confirm Entry (${selected.length})`}
          </button>
          {moveMsg && <p className="mt-3 rounded-lg bg-cyan-50 px-4 py-3 text-sm font-semibold text-[#0891B2]">{moveMsg}</p>}
          <div className="mt-3 flex gap-3">
            <button type="button" disabled={moveSelected.length === 0} onClick={() => onMovement('exit')}
              className="flex-1 rounded-lg bg-[#F59E0B] px-4 py-3.5 text-base font-bold text-white disabled:opacity-50">
              Record Exit ({moveSelected.length})</button>
            <button type="button" disabled={moveSelected.length === 0} onClick={() => onMovement('reentry')}
              className="flex-1 rounded-lg bg-[#0891B2] px-4 py-3.5 text-base font-bold text-white disabled:opacity-50">
              Re-entry ({moveSelected.length})</button>
          </div>
          <button type="button" onClick={reset}
            className="mt-3 w-full rounded-lg border border-cyan-200 bg-white px-5 py-3.5 text-base font-semibold">
            Scan next team
          </button>
        </section>
      )}
      {mode === 'food' && foodResult && (
        <section className={`mt-5 rounded-2xl border p-5 shadow-sm ${foodResult.status === 'redeemed'
          ? 'success-pop border-green-300 bg-green-50' : 'border-red-200 bg-red-50'}`}>
          <p className={`flex items-center gap-2 text-xl font-bold ${foodResult.status === 'redeemed' ? 'text-[#16A34A]' : 'text-[#DC2626]'}`}>
            {foodResult.status === 'redeemed' ? <CheckCircle2 /> : <XCircle />}
            {foodResult.status === 'redeemed' ? `${foodResult.meal_name} redeemed`
              : foodResult.status === 'already_redeemed' ? 'Already taken — do not serve again'
              : foodResult.status === 'no_session' ? 'No meal open — do not serve'
              : foodResult.status === 'not_eligible' ? 'Not entered yet — do not serve'
              : 'Invalid food pass — do not serve'}
          </p>
          <p className="mt-1 text-sm font-semibold">{foodResult.message}</p>
          {foodResult.participant_name && (
            <p className="mt-2 text-base">
              <b>{foodResult.participant_name}</b>{foodResult.is_leader ? ' — Leader' : ''}
              {' · '}{foodResult.team_name} ({foodResult.registration_id}) · {foodResult.college}
            </p>)}
          {foodResult.redeemed_at_ist && (
            <p className="text-sm text-[#52627A]">{foodResult.redeemed_at_ist}
              {foodResult.volunteer_name ? ` · by ${foodResult.volunteer_name}` : ''}
              {foodResult.is_override ? ' · supervisor override' : ''}</p>)}
          {foodResult.meals.length > 0 && (
            <ul className="mt-3 space-y-1.5">
              {foodResult.meals.map((m) => (
                <li key={m.meal_id} className="flex items-center justify-between rounded-lg bg-white px-3 py-2 text-sm">
                  <span className="font-semibold">{m.name}</span>
                  <span className={m.redeemed ? 'font-semibold text-[#16A34A]' : 'text-[#52627A]'}>
                    {m.redeemed ? `Taken ${m.redeemed_at_ist ?? ''}` : m.status}</span>
                </li>))}
            </ul>)}
          {foodResult.remaining_meals.length > 0 && (
            <p className="mt-2 text-sm">Remaining: <b>{foodResult.remaining_meals.join(', ')}</b></p>)}
          {(role === 'admin' || role === 'supervisor') && foodResult.status !== 'redeemed'
            && foodResult.status !== 'invalid' && (
            <div className="mt-4 rounded-lg bg-white p-4">
              <p className="font-bold text-[#92400E]">Supervisor override</p>
              <select className={`${input} mt-2`} value={overrideMeal}
                onChange={(e) => setOverrideMeal(e.target.value ? Number(e.target.value) : '')}>
                <option value="">Select meal…</option>
                {meals.filter((m) => m.is_active).map((m) =>
                  <option key={m.id} value={m.id}>{m.name} ({m.status})</option>)}
              </select>
              <input className={`${input} mt-2`} placeholder="Reason (required, audit log)"
                value={overrideReason} onChange={(e) => setOverrideReason(e.target.value)} />
              <button type="button" disabled={!overrideMeal || overrideReason.trim().length < 3}
                onClick={async () => {
                  try {
                    const res = await overrideFood(foodToken, Number(overrideMeal), overrideReason);
                    setFoodResult(res); setOverrideReason('');
                    navigator.vibrate?.(res.status === 'redeemed' ? 200 : [80, 60, 80]);
                  } catch (e) { setInvalid(e instanceof Error ? e.message : 'Override failed'); }
                }}
                className="mt-3 w-full rounded-lg bg-[#92400E] px-5 py-3.5 font-bold text-white disabled:opacity-50">
                Override redeem</button>
            </div>)}
          <button type="button" onClick={reset}
            className="mt-4 w-full rounded-lg bg-[#0B1220] px-5 py-3.5 text-base font-bold text-white">
            Scan next member</button>
        </section>)}
      <section className="mt-6 cyber-card rounded-2xl border border-red-200 bg-white p-5 shadow-sm">
        <h2 className="text-lg font-bold text-[#DC2626]">Request help</h2>
        <p className="mt-1 text-sm text-[#52627A]">Problem at the gate? Send an alert to admin/supervisor.
          {result ? ` It will mention team ${result.team_name} (${result.registration_id}).` : ''}</p>
        <form className="mt-3 space-y-3" onSubmit={async (e) => {
          e.preventDefault(); setHelpSent('');
          try {
            const h = await createHelpRequest(helpCategory, helpMsg, result?.team_id ?? null);
            setHelpSent(`Help request sent (#${h.id}, ${HELP_LABELS[h.category]}). Supervisor will come / reply via announcement.`);
            setHelpMsg(''); navigator.vibrate?.(200);
          } catch (err) { setHelpSent(err instanceof Error ? err.message : 'Could not send'); }
        }}>
          <select className={input} value={helpCategory}
            onChange={(e) => setHelpCategory(e.target.value as HelpCategory)}>
            {Object.entries(HELP_LABELS).map(([v, label]) =>
              <option key={v} value={v}>{label}</option>)}
          </select>
          <input className={input} placeholder="What happened? (gate number, details)"
            value={helpMsg} onChange={(e) => setHelpMsg(e.target.value)} required minLength={3} />
          <button className="w-full rounded-lg bg-[#DC2626] px-5 py-3.5 text-base font-bold text-white">
            Send help alert</button>
        </form>
        {helpSent && <p className="mt-3 rounded-lg bg-red-50 px-4 py-3 text-sm font-semibold text-[#DC2626]">{helpSent}</p>}
      </section>
      {(role === 'admin' || role === 'supervisor') && (
        <section className="mt-6 rounded-xl border border-amber-200 bg-amber-50 p-5">
          <h2 className="text-lg font-bold text-[#92400E]">Supervisor manual admission</h2>
          <p className="mt-1 text-sm text-[#92400E]">QR not accessible? Search the team, verify college ID physically, select members, give the reason. Recorded in the audit log.</p>
          <form className="mt-3 flex gap-2" onSubmit={(e) => { e.preventDefault(); void onManualSearch(); }}>
            <input className={input} placeholder="Team name / registration ID / member" value={manualQ}
              onChange={(e) => setManualQ(e.target.value)} />
            <button className="rounded-lg bg-[#92400E] px-4 py-3 font-semibold text-white">Search</button>
          </form>
          <div className="mt-3 space-y-2">
            {manualTeams.map((t) => (
              <button key={t.team_id} type="button" onClick={() => { setManualTeam(t); setManualIds(t.members.filter((m) => m.entry_status !== 'entered').map((m) => m.id)); }}
                className="block w-full rounded-lg bg-white px-4 py-3 text-left text-sm shadow-sm">
                <b>{t.team_name}</b> · {t.registration_id} · {t.college} · {t.checked_in_count}/{t.member_count} entered
              </button>))}
          </div>
          {manualTeam && (
            <div className="mt-4 rounded-lg bg-white p-4">
              <p className="font-bold">{manualTeam.team_name} ({manualTeam.registration_id})</p>
              <ul className="mt-2 divide-y divide-slate-100">
                {manualTeam.members.map((m) => (
                  <li key={m.id}><label className="flex items-center gap-3 py-2.5">
                    <input type="checkbox" disabled={m.entry_status === 'entered'}
                      checked={m.entry_status === 'entered' || manualIds.includes(m.id)}
                      onChange={() => setManualIds((prev) => prev.includes(m.id) ? prev.filter((x) => x !== m.id) : [...prev, m.id])}
                      className="h-6 w-6 accent-[#92400E]" />
                    <span className="flex-1">{m.name}{m.is_leader ? ' — Leader' : ''}</span>
                    <span className="text-xs font-semibold text-[#52627A]">{m.presence}</span>
                  </label></li>))}
              </ul>
              <input className={`${input} mt-3`} placeholder="Reason (required, goes to audit log)"
                value={manualReason} onChange={(e) => setManualReason(e.target.value)} />
              <button type="button" onClick={onManualAdmit}
                className="mt-3 w-full rounded-lg bg-[#92400E] px-5 py-3.5 font-bold text-white">
                Confirm manual admission ({manualIds.length})</button>
            </div>)}
          {manualMsg && <p className="mt-3 rounded-lg bg-white px-4 py-3 text-sm font-semibold text-[#92400E]">{manualMsg}</p>}
        </section>)}
    </main>
  );
}
