import { ChevronDown, CircleAlert, Clock, OctagonX, Download, FileJson, FileSpreadsheet, History, LoaderCircle, Pause, Play, Printer, RotateCcw, ShieldAlert, Square } from 'lucide-react';
import { useEffect, useMemo, useRef, useState } from 'react';
import { LogBody, LogTabs, Workspace } from '../../components/audit/Workspace';
import { GraphView } from '../../components/graph/GraphView';
import { FindingsView } from '../../components/report/Findings';
import { RepairsView, repairRows } from '../../components/report/Repairs';
import { AutomatedChecksView } from '../../components/report/AutomatedChecks';
import { FocusView, focusData } from '../../components/report/Focus';
import { ReviewView, reviewItems } from '../../components/report/Review';
import { Story } from '../../components/report/Story';
import { Impact, Summary, Workflows } from '../../components/report/Summary';
import { useShell } from '../../components/shell/Shell';
import { Empty, Tabs } from '../../components/ui';
import { api, exportUrl } from '../../lib/api';
import { type AuditModel, COUNT_DEFS, auditCounts, isRunning, phaseLabel } from '../../lib/audit';
import { clock, dateTime, host, usd } from '../../lib/format';
import { navigate, type Route } from '../../lib/router';
import { hostWord, useConfig } from '../../lib/config';
import { refreshLimits, startsText } from '../../lib/limits';
import { type ReplayPlayer, useAudit } from '../../lib/useAudit';

export type AuditTab = 'live' | 'story' | 'summary' | 'workflows' | 'graph' | 'findings' | 'repairs' | 'focus' | 'review' | 'checks' | 'impact' | 'logs';
const LABEL: Record<AuditTab, string> = {
  live: 'Live', story: 'Story', summary: 'Summary', workflows: 'Workflows', graph: 'Graph', findings: 'Findings', repairs: 'Repairs', focus: 'Focus visibility', review: 'Review', checks: 'Automated checks', impact: 'Impact', logs: 'Logs',
};

const STATUS: Record<string, { label: string; cls: string }> = {
  scheduled: { label: 'Waiting for reset', cls: 'plain' }, queued: { label: 'Queued', cls: 'plain' }, running: { label: 'Running', cls: 'accent' }, finished: { label: 'Finished', cls: 'success' },
  replaying: { label: 'Replaying', cls: 'warning' }, timelimit: { label: 'Time limit', cls: 'plain' }, error: { label: 'Error', cls: 'danger' }, cancelled: { label: 'Stopped', cls: 'warning' }, stopping: { label: 'Stopping…', cls: 'warning' },
};

export function StatusChip({ status }: { status: string }) {
  const s = STATUS[status] || { label: status, cls: 'plain' };
  return <span className={`badge ${s.cls}`}>{status === 'running' ? <span className="dot pulse" aria-hidden /> : <span className="dot" aria-hidden />}{s.label}</span>;
}

export function AuditPage({ id, route }: { id: string; route: Route }) {
  const asked = Number(route.query.get('replay')) || 0;
  const { model: m, loading, error, player } = useAudit(id, { replaySpeed: asked });
  // Play Live on an audit with no stored event log: say so and show the audit as it is.
  const noRecording = asked > 0 && !loading && !player;
  const speed = noRecording ? 0 : asked;
  const cfg = useConfig();
  const running = isRunning(m);
  const requested = route.parts[2] as AuditTab | undefined;
  const tab: AuditTab = requested && LABEL[requested] ? requested : running ? 'live' : 'story';
  const site = m.startUrl ? host(m.startUrl) : id;
  const counts = useMemo(() => auditCounts(m), [m.version]); // eslint-disable-line react-hooks/exhaustive-deps
  const findingsCount = counts.findings;
  const confirmed = counts.barriers.total;
  const repairsN = useMemo(() => repairRows([m]).length, [m.version]); // eslint-disable-line react-hooks/exhaustive-deps
  const reviewN = useMemo(() => reviewItems(m).length, [m.version]); // eslint-disable-line react-hooks/exhaustive-deps
  const hasTasks = m.depth !== 'quick' || m.findings.some((f) => f.isTask);

  useShell(
    [{ label: 'Audits', to: '/audits' }, { label: site, to: `/audits/${id}` }, { label: tab === 'live' && !running ? 'Investigation' : LABEL[tab] }],
    <AuditActions m={m} replaying={speed > 0} />,
    [site, tab, m.status, m.version > 0, m.recorded, speed],
  );

  const tabs = (['live', 'story', 'summary', ...(hasTasks ? ['workflows'] : []), 'graph', 'findings', 'repairs', 'focus', ...(running ? [] : ['review']), 'checks', 'impact', 'logs'] as AuditTab[]).map((t) => ({
    value: t,
    label: t === 'live' ? (running ? <><span className="dot pulse" style={{ color: 'var(--accent)' }} aria-hidden />Live</> : 'Investigation') : LABEL[t],
    count: t === 'findings' ? findingsCount : t === 'repairs' ? repairsN : t === 'review' ? reviewN : undefined,
    danger: t === 'findings' && confirmed > 0,
  }));

  if (error && !m.record) {
    return <div className="page"><Empty icon={<ShieldAlert size={28} aria-hidden />} level={1} title="This audit could not be opened" actions={<a className="btn" href="#/audits">All audits</a>}>{error}</Empty></div>;
  }
  return (
    <div className="audit">
      <AuditHeader m={m} loading={loading} />
      {speed > 0 && <ReplayBar m={m} player={player} />}
      {noRecording && <div className="queue-banner" role="status"><History size={14} aria-hidden />This audit has no stored recording, so it cannot be played back. Its results are shown instead.</div>}
      {m.status === 'queued' && !speed && (
        <div className="queue-banner" role="status">
          <Clock size={14} aria-hidden />Waiting in line: one audit runs at a time on {hostWord(cfg)}, and this one starts by itself when the current audit finishes. Stop removes it from the line; nothing has run yet.
        </div>
      )}
      {m.status === 'scheduled' && !speed && (
        <div className="queue-banner" role="status">
          <Clock size={14} aria-hidden /><span><b>Saved for after the daily reset.</b> {startsText(m.record?.run_after)} Today’s AI budget on this server is used up, so nothing has run yet.{m.record?.can_cancel !== false ? ' Remove takes it out of the queue.' : ''}</span>
        </div>
      )}
      {running && <div className="progress indeterminate" role="progressbar" aria-label="Audit in progress" />}
      {!running && !speed && m.record && (m.status === 'error' || m.status === 'cancelled') && (
        <div className={`stop-banner ${m.status === 'error' ? 'danger' : 'warning'}`} role="status">
          {m.status === 'error' ? <OctagonX size={14} aria-hidden /> : <CircleAlert size={14} aria-hidden />}
          <span><b>{m.status === 'error' ? 'This audit stopped early.' : 'This audit was stopped before it finished.'}</b>{' '}
            {m.error ? `${m.error.trim()}${/[.!?]$/.test(m.error.trim()) ? '' : '.'} ` : ''}{m.error && /\bkept\b/i.test(m.error) ? 'Anything not reached was not tested.' : 'Results gathered before then are shown; anything not reached was not tested.'}</span>
        </div>
      )}
      {m.handoff?.status === 'waiting' && <Handoff m={m} />}
      <Tabs idBase="audit" label="Audit sections" tabs={tabs} value={tab} onChange={(t) => navigate(`/audits/${id}/${t}${speed ? `?replay=${speed}` : ''}`)} />
      <div id="audit-panel" role="tabpanel" tabIndex={0} aria-labelledby={`audit-tab-${tab}`} className={`tabpanel${['live', 'graph', 'findings', 'repairs', 'focus', 'logs'].includes(tab) ? ' fill' : ''}`}>
        {loading && !m.record ? <div className="empty"><LoaderCircle size={22} className="spin" aria-hidden /><p>Loading the audit…</p></div> : (
          <>
            {tab === 'live' && <Workspace m={m} initialCenter={running && !speed ? 'live' : 'browsers'} />}
            {tab === 'story' && <Story m={m} />}
            {tab === 'summary' && <Summary m={m} />}
            {tab === 'workflows' && <Workflows m={m} />}
            {tab === 'graph' && <GraphView model={m} focus={route.query.get('node')} />}
            {tab === 'findings' && <FindingsView rows={m.findings.map((f) => ({ f, m }))} selectedId={route.query.get('f')}
              emptyText={running ? 'Findings appear as each check finishes.' : 'No control or task failed by keyboard.'} />}
            {tab === 'repairs' && <RepairsView rows={repairRows([m])} selectedId={route.query.get('r')} />}
            {tab === 'focus' && <FocusView m={m} selectedId={route.query.get('f')} view={route.query.get('view')} />}
            {tab === 'review' && <ReviewView m={m} />}
            {tab === 'checks' && <AutomatedChecksView m={m} />}
            {tab === 'impact' && <Impact m={m} />}
            {tab === 'logs' && <Logs m={m} />}
          </>
        )}
      </div>
    </div>
  );
}

function AuditHeader({ m, loading }: { m: AuditModel; loading: boolean }) {
  const [now, setNow] = useState(Date.now());
  const running = isRunning(m);
  useEffect(() => {
    if (!running) return;
    const t = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(t);
  }, [running]);
  const elapsed = m.createdAt ? ((running && m.replayAt) || m.finishedAt || (running ? now : m.createdAt)) - m.createdAt : 0;
  const c = useMemo(() => auditCounts(m), [m.version]); // eslint-disable-line react-hooks/exhaustive-deps
  const D = COUNT_DEFS;
  const stat = (label: string, v: React.ReactNode, title?: string) => <div className="astat" title={title}><span className="v">{v}</span><span className="l">{label}</span></div>;
  const extraTasks = [
    c.taskVariants ? `${c.taskVariants} extra run${c.taskVariants === 1 ? '' : 's'} with another option` : '',
    c.pageReachChecks ? `${c.pageReachChecks} page-reach check${c.pageReachChecks === 1 ? '' : 's'}` : '',
  ].filter(Boolean).join(' and ');
  return (
    <header className="audit-head">
      <div className="site">
        <h1>{m.startUrl ? host(m.startUrl) : 'Audit'} {!loading && <StatusChip status={m.recorded && running ? 'replaying' : m.status === 'cancelled' && m.error?.startsWith("Stopped at this server's time limit") ? 'timelimit' : m.status} />}</h1>
        <div className="url ellipsis" title={m.startUrl}>{m.startUrl}</div>
      </div>
      <div className="audit-stats" aria-label="Audit progress">
        {stat('Elapsed', m.createdAt ? clock(elapsed) : '—')}
        {stat(m.phase && running ? 'Step' : 'Depth', running ? <span style={{ fontSize: 13 }}>{phaseLabel(m.phase)}</span> : m.depth[0].toUpperCase() + m.depth.slice(1))}
        {stat(c.views ? D.pagesFound.label : 'Pages found', c.views ? `${c.pages} · ${c.views}` : `${c.pages}`, `${c.pages} pages · ${c.views} views. ${D.pagesFound.def}`)}
        {stat(D.checkedByKeyboard.label, `${c.checkedByKeyboard} / ${c.controlsMapped}`,
          `${c.checkedByKeyboard} of ${c.controlsMapped} controls mapped. ${D.checkedByKeyboard.def} ${D.controlsMapped.def}`)}
        {m.depth !== 'quick' && stat(D.tasksTested.label, c.tasksIdentified != null ? `${c.tasksTested} / ${c.tasksIdentified}` : `${c.tasksTested}`,
          `${c.tasksTested}${c.tasksIdentified != null ? ` of ${c.tasksIdentified} tasks identified` : ' tasks'}${extraTasks ? `, plus ${extraTasks}` : ''}. ${D.tasksTested.def}`)}
        {stat(D.barriers.label, <span className={c.barriers.total ? 'bad' : ''}>{c.barriers.total}</span>, D.barriers.def)}
        {(() => {
          const fs = focusData(m)?.summary;
          if (!fs) return stat('Focus visible', <span className="faint" style={{ fontSize: 13, fontWeight: 400 }}>Not tested</span>, 'This audit did not check whether keyboard focus is visible.');
          return stat('Focus not visible', <span className={fs.confirmed_failures ? 'bad' : ''}>{fs.confirmed_failures}</span>,
            `Controls with no visible focus indicator (or hidden by other content), confirmed by an independent repeat. ${fs.reached} controls reached by Tab; ${fs.counts.visible || 0} visible.`);
        })()}
        {stat('AI spend', <>{usd(m.cost, 3)}{m.costLimit != null && <span className="faint" style={{ fontWeight: 400, fontSize: 12 }}> / {usd(m.costLimit, 2)}</span>}</>, `${m.llmCalls.length} model calls${m.model ? ` · ${m.model}` : ''}`)}
      </div>
    </header>
  );
}

function AuditActions({ m, replaying }: { m: AuditModel; replaying: boolean }) {
  const [busy, setBusy] = useState(false);
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  const btnRef = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!open) return;
    // The menu takes focus on its first item (autoFocus does not fire reliably on links), and gives it back on Escape.
    window.requestAnimationFrame(() => (ref.current?.querySelector('[role="menuitem"]') as HTMLElement | null)?.focus());
    const on = (e: MouseEvent) => { if (!ref.current?.contains(e.target as Node)) setOpen(false); };
    const key = (e: KeyboardEvent) => { if (e.key === 'Escape') { setOpen(false); btnRef.current?.focus(); } };
    window.addEventListener('mousedown', on);
    window.addEventListener('keydown', key);
    return () => { window.removeEventListener('mousedown', on); window.removeEventListener('keydown', key); };
  }, [open]);
  if (!m.record) return null;
  if (replaying) {
    return <a className="btn sm" href={`#/audits/${m.id}/story`}><Square size={13} aria-hidden />Stop replay</a>;
  }
  if (m.status === 'scheduled') {
    if (m.record.can_cancel === false) return null;
    return (
      <button type="button" className="btn sm danger" disabled={busy} onClick={async () => { setBusy(true); try { await api.cancel(m.id); void refreshLimits(); window.location.reload(); } finally { setBusy(false); } }}>
        <Square size={13} aria-hidden />{busy ? 'Removing…' : 'Remove from queue'}
      </button>
    );
  }
  if (isRunning(m)) {
    if (m.record.can_cancel === false) return null;
    return (
      <button type="button" className="btn sm danger" disabled={busy} onClick={async () => { setBusy(true); try { await api.cancel(m.id); } finally { setBusy(false); } }}>
        <Square size={13} aria-hidden />{busy ? 'Stopping…' : m.status === 'queued' ? 'Remove from queue' : 'Stop'}
      </button>
    );
  }
  return (
    <>
      {m.recorded && <a className="btn sm primary" href={`#/audits/${m.id}/live?replay=8`} title="Play back everything this audit did, at a speed you choose"><Play size={13} aria-hidden />Play Live</a>}
      <a className="btn sm ghost hide-sm" href={`#/new?url=${encodeURIComponent(m.startUrl)}&depth=${m.depth}`}><RotateCcw size={13} aria-hidden />Re-run</a>
      <div ref={ref} style={{ position: 'relative' }}>
        <button ref={btnRef} type="button" className="btn sm" aria-haspopup="menu" aria-expanded={open} onClick={() => setOpen(!open)}><Download size={13} aria-hidden />Export<ChevronDown size={13} aria-hidden /></button>
        {open && (
          <div role="menu" aria-label="Export" className="panel" style={{ position: 'absolute', right: 0, top: 34, zIndex: 40, width: 220, padding: 4, boxShadow: 'var(--shadow-pop)' }}
            onBlur={(e) => { if (!ref.current?.contains(e.relatedTarget as Node)) setOpen(false); }}
            onKeyDown={(e) => {
              const items = [...(e.currentTarget.querySelectorAll('[role="menuitem"]') as NodeListOf<HTMLElement>)];
              const i = items.indexOf(document.activeElement as HTMLElement);
              if (e.key === 'ArrowDown') { e.preventDefault(); items[(i + 1) % items.length]?.focus(); }
              if (e.key === 'ArrowUp') { e.preventDefault(); items[(i - 1 + items.length) % items.length]?.focus(); }
              if (e.key === 'Home') { e.preventDefault(); items[0]?.focus(); }
              if (e.key === 'End') { e.preventDefault(); items[items.length - 1]?.focus(); }
              if (e.key === 'Tab') setOpen(false);
            }}>
            <a role="menuitem" className="btn ghost sm" style={{ width: '100%', justifyContent: 'flex-start' }} href={exportUrl(m.id, 'json')} download><FileJson size={14} aria-hidden />Full record (JSON)</a>
            <a role="menuitem" className="btn ghost sm" style={{ width: '100%', justifyContent: 'flex-start' }} href={exportUrl(m.id, 'csv')} download><FileSpreadsheet size={14} aria-hidden />Findings (CSV)</a>
            <button role="menuitem" type="button" className="btn ghost sm" style={{ width: '100%', justifyContent: 'flex-start' }} onClick={() => { setOpen(false); navigate(`/audits/${m.id}/summary`); window.setTimeout(() => window.print(), 300); }}><Printer size={14} aria-hidden />Print / PDF</button>
          </div>
        )}
      </div>
    </>
  );
}

function Handoff({ m }: { m: AuditModel }) {
  const [busy, setBusy] = useState(false);
  return (
    <div className="alert warning" role="alert" style={{ borderRadius: 0, borderLeft: 0, borderRight: 0 }}>
      <ShieldAlert size={16} aria-hidden />
      <div className="grow">
        <b>A bot check is blocking the start page.</b> AccessPath does not solve these. A browser window has opened on this computer: complete the check there yourself, then continue.
        <div className="mono" style={{ fontSize: 12, marginTop: 2 }}>{m.handoff?.url}</div>
      </div>
      <button type="button" className="btn sm primary" disabled={busy} onClick={async () => { setBusy(true); try { await api.handoffDone(m.id); } finally { setBusy(false); } }}>I have cleared it</button>
    </div>
  );
}

function Logs({ m }: { m: AuditModel }) {
  const [tab, setTab] = useState<string>('llm');
  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      <div className="toolbar"><LogTabs tab={tab} setTab={setTab} m={m} /><span className="grow" />
        <span className="faint" style={{ fontSize: 12 }}><History size={12} aria-hidden /> {m.recorded ? 'From the stored event log' : isRunning(m) ? 'Live' : 'This audit has no stored event log; model calls come from the result'}</span></div>
      <div className="drawer-body" style={{ flex: 1 }} tabIndex={0} role="region" aria-label="Log entries"><LogBody m={m} tab={tab} /></div>
    </div>
  );
}

const SPEEDS = [1, 2, 4, 8, 16, 32];

/** Playback of a recorded audit: play or pause, speed, and a scrubber over the recording's own time. */
function ReplayBar({ m, player }: { m: AuditModel; player: ReplayPlayer | null }) {
  const total = player ? Math.max(1, player.end - player.start) : 1;
  const pos = player ? Math.min(total, Math.max(0, (m.replayAt ?? player.start) - player.start)) : 0;
  return (
    <div className="replay-bar" role="region" aria-label="Replay controls">
      <span className="replay-tag"><History size={13} aria-hidden />Replay</span>
      <button type="button" className="btn sm icon" disabled={!player} aria-label={player?.playing ? 'Pause' : player?.done ? 'Play again' : 'Play'}
        onClick={() => (player?.playing ? player.pause() : player?.play())}>
        {player?.playing ? <Pause size={14} aria-hidden /> : player?.done ? <RotateCcw size={14} aria-hidden /> : <Play size={14} aria-hidden />}
      </button>
      <span className="mono replay-time">{clock(pos)} / {clock(total)}</span>
      <input type="range" className="replay-scrub" min={0} max={1000} value={Math.round((pos / total) * 1000)} disabled={!player}
        aria-label="Position in the recording" aria-valuetext={`${clock(pos)} of ${clock(total)}`}
        onChange={(e) => player?.seek(Number(e.target.value) / 1000)} />
      <div className="replay-speeds" role="group" aria-label="Playback speed">
        {SPEEDS.map((v) => (
          <button key={v} type="button" className={`btn sm ${player?.speed === v ? 'primary' : 'ghost'}`} aria-pressed={player?.speed === v}
            disabled={!player} onClick={() => player?.setSpeed(v)}>{v}×</button>
        ))}
      </div>
      <span className="replay-note hide-md" title="A recorded audit played back, not a live audit. Pauses longer than 1.5 seconds are shortened.">Recorded {m.createdAt ? dateTime(m.createdAt) : '…'} · not live · pauses shortened</span>
      <a className="btn sm ghost" href={`#/audits/${m.id}/summary`}>Skip to the results</a>
    </div>
  );
}
