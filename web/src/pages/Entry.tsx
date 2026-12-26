import {
  ArrowRight, Check, ChevronRight, CircleAlert, Cloud, Code2, FolderUp, GitBranch, Globe, Keyboard, ListChecks, LoaderCircle, Monitor,
  OctagonX, Play, Plus, Search, ShieldCheck, Square, Telescope, Zap, Layers,
} from 'lucide-react';
import { useEffect, useMemo, useRef, useState, type FormEvent, type ReactNode } from 'react';
import { useShell } from '../components/shell/Shell';
import { Empty, Metric, SeverityBadge, Tooltip } from '../components/ui';
import { StatusChip } from './audit/AuditPage';
import { repairRows } from '../components/report/Repairs';
import { ApiError, api, type AuditRecord, type Depth, type RepoInfo } from '../lib/api';
import { ago, dateTime, duration, host } from '../lib/format';
import { href, navigate, type Route } from '../lib/router';
import { useModels } from '../lib/useModels';
import { hostWord, isCloud, useConfig } from '../lib/config';
import { limitMessages, refreshLimits, startsText, useCloudLimits } from '../lib/limits';

const DEPTH: Record<Depth, { label: string; icon: ReactNode; d: string; ai: boolean }> = {
  quick: { label: 'Quick', icon: <Zap size={16} aria-hidden />, ai: false,
    d: 'Maps the site, tries every control with a mouse and with the keyboard, re-confirms each failure and writes a fix checked in the browser. No AI, except to suggest edits to a repository’s files.' },
  standard: { label: 'Standard', icon: <Layers size={16} aria-hidden />, ai: true,
    d: 'Adds tasks the AI finds people come to do (up to 8, on up to 20 pages), each run by a mouse agent and a keyboard-only agent; each confirmed barrier gets a repair, checked by re-running the task.' },
  deep: { label: 'Deep', icon: <Telescope size={16} aria-hidden />, ai: true,
    d: 'Up to 20 tasks on up to 40 pages, keyboard alternatives, impact, and repairs verified by re-running the task.' },
};

// ================================================================================================ overview

export function Overview() {
  useShell([{ label: 'Overview' }]);
  const { list, models, loading } = useModels(20);
  const [url, setUrl] = useState('');
  const finished = models.filter((m) => m.status === 'finished' || m.status === 'cancelled');
  const confirmed = finished.flatMap((m) => m.findings.filter((f) => f.status === 'confirmed').map((f) => ({ f, m })));
  const auditsWithBarriers = new Set(confirmed.map((x) => x.m.id)).size;
  // The same repairs the Repairs page lists, so both pages give the same count.
  const fixes = repairRows(finished).map(({ r, m }) => ({ m, findingId: r.findingId, verified: r.kind === 'browser_verified' || r.kind === 'source_verified' }));
  const fixedIds = new Set(fixes.filter((x) => x.verified).map((x) => `${x.m.id}:${x.findingId}`));
  const tasks = finished.flatMap((m) => m.findings.filter((f) => f.isTask));
  const unresolved = confirmed.filter(({ f, m }) => !fixedIds.has(`${m.id}:${f.id}`) && !(m.fixes[f.id]?.verified) && !f.repair?.verified)
    .sort((a, b) => ({ critical: 0, serious: 1, moderate: 2 }[a.f.severity] - { critical: 0, serious: 1, moderate: 2 }[b.f.severity])).slice(0, 6);
  const start = (e: FormEvent) => { e.preventDefault(); navigate(`/new${url.trim() ? `?url=${encodeURIComponent(url.trim())}` : ''}`); };

  if (!loading && list && list.length === 0) {
    return (
      <div className="page">
        <div className="page-head"><div><h1 style={{ fontSize: 24 }}>Overview</h1><p>Find where a keyboard-only user gets stuck on your website, and why.</p></div></div>
        <div className="panel">
          <Empty icon={<Keyboard size={32} aria-hidden />} title="No audits yet"
            actions={<><a className="btn primary" href={href('/new')}><Plus size={15} aria-hidden />Audit a website</a><a className="btn" href={href('/demo')}><Play size={15} aria-hidden />Run the demo audit</a></>}>
            AccessPath drives two browsers through your site, one with a mouse and one with the keyboard only, and shows every place the keyboard cannot follow, with the evidence and a checked fix.
          </Empty>
        </div>
      </div>
    );
  }
  return (
    <div className="page">
      <div className="page-head">
        <div><h1 style={{ fontSize: 24 }}>Overview</h1><p>Recent audits and the barriers still open.</p></div>
        <a className="btn primary" href={href('/new')}><Plus size={15} aria-hidden />New audit</a>
      </div>
      <form className="quick-start" onSubmit={start} role="search" aria-label="Start an audit">
        <div className="grow" style={{ position: 'relative' }}>
          <Globe size={15} aria-hidden style={{ position: 'absolute', left: 11, top: 11, color: 'var(--text-3)' }} />
          <input className="input" style={{ paddingLeft: 32 }} placeholder="https://your-site.example" aria-label="Website address" value={url} onChange={(e) => setUrl(e.target.value)} />
        </div>
        <button className="btn primary" type="submit" style={{ height: 36 }}>Set up audit<ArrowRight size={15} aria-hidden /></button>
      </form>

      <div className="metrics" style={{ marginTop: 20 }}>
        <Metric label="Confirmed barriers" icon={<OctagonX size={13} aria-hidden className="bad" />} value={loading ? '—' : confirmed.length} sub={`in ${auditsWithBarriers} of ${finished.length} recent audits`} />
        <Metric label="Fixes verified" icon={<ShieldCheck size={13} aria-hidden className="ok" />} value={loading ? '—' : <>{fixes.filter((x) => x.verified).length}<small>of {fixes.length}</small></>} sub={fixes.length ? 'repairs that passed the keyboard re-test' : 'no repairs written yet'} />
        <Metric label="Tasks tested" icon={<ListChecks size={13} aria-hidden />} value={loading ? '—' : tasks.length} sub={`${tasks.filter((t) => t.keyboardCompleted).length} completed by keyboard`} />
        <Metric label="Audits" icon={<Search size={13} aria-hidden />} value={list ? list.length : '—'} sub={list?.some((r) => r.status === 'running') ? `${list.filter((r) => r.status === 'running').length} running now` : 'none running'} />
      </div>

      <div className="split2" style={{ marginTop: 24 }}>
        <section className="panel" aria-labelledby="recent-h">
          <div className="panel-head"><h2 id="recent-h">Recent audits</h2><span className="grow" /><a className="btn ghost sm" href={href('/audits')}>All<ChevronRight size={13} aria-hidden /></a></div>
          <AuditTable rows={(list || []).filter(hasResults).slice(0, 8)} compact loading={loading} />
        </section>
        <section className="panel" aria-labelledby="open-h">
          <div className="panel-head"><h2 id="open-h">Unresolved barriers</h2><span className="faint" style={{ fontSize: 12 }}>no verified fix yet</span></div>
          {unresolved.length === 0 ? <p className="muted" style={{ padding: 16, fontSize: 13 }}>{loading ? 'Loading…' : 'None. Every confirmed barrier has a verified fix, or none were found.'}</p> : (
            <div className="list">
              {unresolved.map(({ f, m }) => (
                <a key={`${m.id}-${f.id}`} className="list-item" href={href(`/audits/${m.id}/findings?f=${encodeURIComponent(f.id)}`)}>
                  <OctagonX size={15} aria-hidden className="bad" style={{ marginTop: 2, flex: 'none' }} />
                  <div className="grow"><div className="t ellipsis">{f.title}</div><div className="d ellipsis">{host(m.startUrl)} · {m.pages.find((p) => p.id === f.state)?.label}</div></div>
                  <SeverityBadge severity={f.severity} from={f.severityFrom} />
                </a>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}

const ACTIVE = ['queued', 'running'];
/** Over the day's budget on the public server: kept, and started after the next 00:00 UTC. */
const WAITING = 'scheduled';
/** Stopped by the server's time limit per audit, with the results gathered until then kept. */
const hitTimeLimit = (r: AuditRecord) => r.status === 'cancelled' && !!r.error?.startsWith("Stopped at this server's time limit");
/** Audits to list by default: finished, stopped by the time limit with their results kept, running, or waiting. */
const hasResults = (r: AuditRecord) => r.status === 'finished' || hitTimeLimit(r) || ACTIVE.includes(r.status) || r.status === WAITING;
/** Stop or Remove is offered only to whoever may use it (on the public server: who asked for it, or the owner). */
const stoppable = (r: AuditRecord) => (ACTIVE.includes(r.status) || r.status === WAITING) && r.can_cancel !== false;

function StopCell({ r, onStopped }: { r: AuditRecord; onStopped: (id: string, status: string) => void }) {
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  if (!stoppable(r)) return null;
  const queued = r.status === 'queued' || r.status === WAITING;
  return (
    <>
      <button type="button" className="btn sm ghost danger" disabled={busy}
        aria-label={`${queued ? 'Remove from queue' : 'Stop'}: ${host(r.start_url)}`}
        onClick={async (e) => {
          e.stopPropagation();
          setBusy(true); setErr(null);
          try { await api.cancel(r.id); onStopped(r.id, queued ? 'cancelled' : 'stopping'); void refreshLimits(); }
          catch (x: any) { setErr(String(x?.message || x)); }
          finally { setBusy(false); }
        }}>
        <Square size={12} aria-hidden />{busy ? 'Stopping…' : queued ? 'Remove' : 'Stop'}
      </button>
      {err && <span className="bad" role="alert" style={{ fontSize: 12, marginLeft: 6 }}>{err}</span>}
    </>
  );
}

const SCOPE: Record<string, string> = { quick: 'Quick', standard: 'Standard', deep: 'Deep' };

export function AuditTable({ rows, compact, loading }: { rows: AuditRecord[]; compact?: boolean; loading?: boolean }) {
  // Stop/Remove result shown at once; the next list refresh replaces it with the server's status.
  const [local, setLocal] = useState<Record<string, string>>({});
  if (loading && !rows.length) return <p className="muted" style={{ padding: 16 }}>Loading…</p>;
  if (!rows.length) return <p className="muted" style={{ padding: 16 }}>No audits match.</p>;
  const anyActive = rows.some(stoppable);
  return (
    <div style={{ overflow: 'auto' }}>
      <table className="t">
        <caption className="sr-only">Audits</caption>
        <thead><tr><th scope="col">Site</th>{!compact && <th scope="col">Address</th>}<th scope="col">Started</th><th scope="col" className="hide-sm">Scope</th><th scope="col">Status</th><th scope="col">Barriers</th>{!compact && <th scope="col">Duration</th>}{anyActive && <th scope="col"><span className="sr-only">Actions</span></th>}</tr></thead>
        <tbody>
          {rows.map((r) => {
            const s = r.summary || {};
            const status = local[r.id] === 'cancelled' || (local[r.id] === 'stopping' && r.status === 'running') ? local[r.id] : r.status;
            const depth = r.depth ? SCOPE[r.depth] : s.mode === 'quick' ? 'Quick' : null;
            return (
              <tr key={r.id} className="clickable" onClick={() => navigate(`/audits/${r.id}`)}>
                <td><a className="rowlink" href={href(`/audits/${r.id}`)} onClick={(e) => e.stopPropagation()}>{host(r.start_url)}</a></td>
                {!compact && <td className="mono faint ellipsis" style={{ maxWidth: 300 }}>{r.start_url}</td>}
                <td className="faint"><Tooltip text={dateTime(r.created_at * 1000)}><span>{ago(r.created_at * 1000)}</span></Tooltip></td>
                <td className="faint hide-sm">{depth ?? '—'}{r.provider === 'notte' ? ' · Notte' : ''}{s.states != null ? ` · ${s.states} pages` : ''}</td>
                <td><StatusChip status={status === 'cancelled' && hitTimeLimit(r) ? 'timelimit' : status} />
                  {status === WAITING && <div className="faint" style={{ fontSize: 12, marginTop: 4, maxWidth: 260 }}>{startsText(r.run_after)}</div>}</td>
                <td className="num">{s.barriers_confirmed != null ? <span className={s.barriers_confirmed ? 'bad' : 'ok'}>{s.barriers_confirmed}</span> : <span className="faint">—</span>}</td>
                {!compact && <td className="faint num">{s.duration_s != null ? duration(s.duration_s * 1000) : r.finished_at && r.status !== 'cancelled' ? duration((r.finished_at - r.created_at) * 1000) : '—'}</td>}
                {anyActive && <td style={{ whiteSpace: 'nowrap' }}>{status === r.status && <StopCell r={r} onStopped={(id, st) => setLocal((x) => ({ ...x, [id]: st }))} />}</td>}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

// ================================================================================================ history

export function HistoryPage() {
  useShell([{ label: 'Audit history' }]);
  const [rows, setRows] = useState<AuditRecord[] | null>(null);
  const [q, setQ] = useState('');
  const [status, setStatus] = useState('results');
  const cfg = useConfig();
  useEffect(() => {
    let alive = true;
    let t: number | undefined;
    // Refreshed every few seconds while an audit is queued or running, so status and the queue stay current.
    const load = () => api.audits(200).then((r) => {
      if (!alive) return;
      setRows(r);
      if (r.some((x) => ACTIVE.includes(x.status))) t = window.setTimeout(load, 4000);
    }).catch(() => { if (alive) setRows((x) => x ?? []); });
    void load();
    return () => { alive = false; window.clearTimeout(t); };
  }, []);
  const match = (r: AuditRecord) => status === 'all' || (status === 'results' ? hasResults(r)
    : status === 'timelimit' ? hitTimeLimit(r) : status === 'cancelled' ? r.status === 'cancelled' && !hitTimeLimit(r) : r.status === status);
  const shown = (rows || []).filter((r) => match(r) && (!q || r.start_url.toLowerCase().includes(q.toLowerCase())));
  const hidden = status === 'results' ? (rows || []).filter((r) => !hasResults(r)).length : 0;
  return (
    <div className="page">
      <div className="page-head"><div><h1>Audit history</h1><p>{rows ? `${rows.length} audit${rows.length === 1 ? '' : 's'} on ${hostWord(cfg)}` : 'Loading…'}</p></div><a className="btn primary" href={href('/new')}><Plus size={15} aria-hidden />New audit</a></div>
      <div className="panel">
        <div className="toolbar" style={{ borderRadius: '8px 8px 0 0' }}>
          <div className="search"><Search size={14} aria-hidden /><input className="input" placeholder="Filter by address" aria-label="Filter audits by address" value={q} onChange={(e) => setQ(e.target.value)} /></div>
          <label className="row" style={{ gap: 6, fontSize: 12.5 }}><span className="muted">Status</span>
            <select className="select" value={status} onChange={(e) => setStatus(e.target.value)}>
              <option value="results">With results</option><option value="all">All</option><option value="scheduled">Waiting for reset</option><option value="queued">Queued</option><option value="running">Running</option><option value="finished">Finished</option><option value="timelimit">Time limit</option><option value="cancelled">Stopped</option><option value="error">Error</option>
            </select>
          </label>
        </div>
        <AuditTable rows={shown} loading={rows === null} />
        {hidden > 0 && <p className="faint" style={{ padding: '10px 16px', fontSize: 12.5, margin: 0 }}>{hidden} {hidden === 1 ? 'audit' : 'audits'} that stopped before producing results {hidden === 1 ? 'is' : 'are'} not shown. <button type="button" className="btn ghost sm" onClick={() => setStatus('all')}>Show all</button></p>}
      </div>
    </div>
  );
}

// ================================================================================================ new audit

type Source = 'url' | 'repo' | 'both';
type Goal = 'explore' | 'task';

export function NewAudit({ route }: { route: Route }) {
  useShell([{ label: 'New audit' }]);
  const cfg = useConfig();
  const cloud = isCloud(cfg);
  const limits = useCloudLimits(cloud);
  const overToday = limitMessages(limits).length > 0;
  const [source, setSource] = useState<Source>('url');
  const [url, setUrl] = useState(route.query.get('url') || '');
  const [goal, setGoal] = useState<Goal>('explore');
  const [objective, setObjective] = useState('');
  const [depth, setDepth] = useState<Depth>((route.query.get('depth') as Depth) || 'quick');
  const [authorized, setAuthorized] = useState(false);
  const [repoMode, setRepoMode] = useState<'github' | 'upload'>('github');
  const [ghUrl, setGhUrl] = useState('');
  const [repo, setRepo] = useState<RepoInfo | null>(null);
  const [repoBusy, setRepoBusy] = useState(false);
  const [repoErr, setRepoErr] = useState<string | null>(null);
  const [maxStates, setMaxStates] = useState(40);
  const [maxWf, setMaxWf] = useState(20);
  const [crawlMin, setCrawlMin] = useState<string>('');
  const [maxUsd, setMaxUsd] = useState<string>('');
  const [provider, setProvider] = useState<'local' | 'notte'>('local');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);
  // The public deployment has no local browser, repositories, single-task runs or Deep depth (it runs as Standard).
  useEffect(() => {
    if (!cloud) return;
    setProvider('notte'); setSource('url'); setGoal('explore');
    if (depth === 'deep') setDepth('standard');
  }, [cloud]); // eslint-disable-line react-hooks/exhaustive-deps

  const needsUrl = source !== 'repo' || goal === 'task';
  const needsRepo = source !== 'url';
  const origin = useMemo(() => {
    try {
      const u = new URL(/^https?:\/\//i.test(url.trim()) ? url.trim() : `https://${url.trim()}`);
      return url.trim() ? u.origin : null;
    } catch { return null; }
  }, [url]);
  const preAuthorized = !!origin && (cfg?.authorized_origins || []).some((o: string) => o === origin || `${o}:443` === origin || o === origin.replace(/:443$/, ''));
  const aiReady = !!cfg?.llm?.ai_ready;
  const effStates = depth === 'standard' ? Math.min(maxStates, 20) : maxStates;
  const effWf = depth === 'standard' ? Math.min(maxWf, 8) : maxWf;
  const crawlDefault = depth === 'quick' ? 7 : 5;
  const problems: string[] = [];
  if (needsUrl && !origin) problems.push('Enter the website address.');
  if (needsRepo && !repo) problems.push('Add the repository.');
  if (needsUrl && origin && !preAuthorized && !authorized) problems.push('Confirm that you may test this site.');
  if ((goal === 'task' || depth !== 'quick') && !aiReady) problems.push('This needs the AI, which is not configured on the server.');
  if (goal === 'task' && objective.trim().length < 8) problems.push('Describe the task in a sentence.');

  const problemKey = problems.join('|');
  useEffect(() => { setErr(null); }, [problemKey]); // a stale message goes once the form changes

  const loadGithub = async () => {
    setRepoBusy(true); setRepoErr(null);
    try { setRepo(await api.github(ghUrl.trim())); } catch (e) { setRepoErr((e as Error).message); } finally { setRepoBusy(false); }
  };
  const upload = async (f: File | undefined) => {
    if (!f) return;
    setRepoBusy(true); setRepoErr(null);
    try { setRepo(await api.upload(f)); } catch (e) { setRepoErr((e as Error).message); } finally { setRepoBusy(false); }
  };
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (problems.length) { setErr(problems[0]); return; }
    setBusy(true); setErr(null);
    try {
      if (goal === 'task') {
        const r = await api.startTask(url.trim(), objective.trim());
        navigate(`/runs/${r.run_id}`);
        return;
      }
      const r = await api.start({
        start_url: needsUrl ? url.trim() : undefined, mode: depth === 'quick' ? 'quick' : 'deep', depth, provider,
        repo_id: repo?.id ?? null, authorized: authorized || preAuthorized, max_states: maxStates, max_workflows: maxWf,
        max_usd: maxUsd ? Number(maxUsd) : null, crawl_time_s: crawlMin ? Number(crawlMin) * 60 : null,
      });
      void refreshLimits();
      // Over today's budget on the public server: saved, and started after 00:00 UTC (its page says when).
      navigate(r.status === 'scheduled' ? `/audits/${r.exploration_id}` : `/audits/${r.exploration_id}/live`);
    } catch (e2) {
      setErr(e2 instanceof ApiError ? e2.message : String((e2 as Error).message || e2));
      setBusy(false);
    }
  };

  return (
    <form className="page" style={{ maxWidth: 980 }} onSubmit={submit} noValidate>
      <div className="page-head"><div><h1>New audit</h1><p>Two browsers go through your site, one with a mouse and one with only the keyboard. Every difference is checked twice before it is reported.</p></div></div>

      <Section title="What to test" about={cloud ? 'A public website you own or may test.' : 'A live website, your source code, or both. With source code, fixes point at the file and line.'}>
        {!cloud && <ChoiceRow label="Input" value={source} onChange={(v) => setSource(v as Source)} options={[
          { value: 'url', icon: <Globe size={16} />, t: 'Website', d: 'A URL you own or may test' },
          { value: 'repo', icon: <Code2 size={16} />, t: 'Repository', d: 'A static site from GitHub or a .zip' },
          { value: 'both', icon: <Layers size={16} />, t: 'Both', d: 'Test the URL, locate fixes in the code' },
        ]} />}
        {needsUrl && (
          <div className="field" style={{ marginTop: cloud ? 0 : 16 }}>
            <label htmlFor="url">Website address</label>
            <input id="url" className="input" inputMode="url" autoComplete="url" placeholder="https://your-site.example" value={url} onChange={(e) => setUrl(e.target.value)} aria-describedby="url-hint" />
            <span id="url-hint" className="hint">Only pages on {origin ? <span className="mono">{origin}</span> : 'the site you enter'} are visited. Forms that would buy, book, send or delete are never submitted.</span>
          </div>
        )}
        {needsRepo && (
          <div className="field" style={{ marginTop: 16 }}>
            <span className="label">Repository</span>
            {repo ? (
              <div className="alert" style={{ alignItems: 'center' }}>
                <Check size={16} aria-hidden className="ok" />
                <span className="grow"><b>{repo.name}</b> <span className="muted">· {repo.files} files · {Object.keys(repo.languages).slice(0, 4).join(', ')}{repo.static_entry ? ` · serves ${repo.static_entry}` : ' · no static page'}</span></span>
                <button type="button" className="btn ghost sm" onClick={() => setRepo(null)}>Change</button>
              </div>
            ) : (
              <>
                <div className="row">
                  <button type="button" className="btn sm" aria-pressed={repoMode === 'github'} onClick={() => setRepoMode('github')} style={repoMode === 'github' ? { borderColor: 'var(--accent)' } : undefined}><GitBranch size={14} aria-hidden />GitHub link</button>
                  <button type="button" className="btn sm" aria-pressed={repoMode === 'upload'} onClick={() => setRepoMode('upload')} style={repoMode === 'upload' ? { borderColor: 'var(--accent)' } : undefined}><FolderUp size={14} aria-hidden />Upload .zip</button>
                </div>
                {repoMode === 'github' ? (
                  <div className="row">
                    <input className="input" aria-label="GitHub repository URL" placeholder="https://github.com/owner/repo" value={ghUrl} onChange={(e) => setGhUrl(e.target.value)}
                      onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); void loadGithub(); } }} />
                    <button type="button" className="btn" onClick={loadGithub} disabled={repoBusy || !ghUrl.trim()}>{repoBusy ? <LoaderCircle size={14} className="spin" aria-hidden /> : null}{repoBusy ? 'Cloning…' : 'Clone'}</button>
                  </div>
                ) : (
                  <div className="row">
                    <input ref={fileRef} type="file" accept=".zip,application/zip" className="sr-only" id="zip" tabIndex={-1} onChange={(e) => upload(e.target.files?.[0])} />
                    <label htmlFor="zip" className="btn" style={{ cursor: 'pointer' }} tabIndex={0} onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); fileRef.current?.click(); } }}>
                      {repoBusy ? <LoaderCircle size={14} className="spin" aria-hidden /> : <FolderUp size={14} aria-hidden />}{repoBusy ? 'Uploading…' : 'Choose a .zip file'}
                    </label>
                    <span className="hint">Up to 50 MB. Its files are read, never run.</span>
                  </div>
                )}
                {repoErr && <span className="err-text" role="alert">{repoErr}</span>}
              </>
            )}
          </div>
        )}
      </Section>

      {!cloud && <Section title="Goal" about="Explore the whole site, or check one thing a person needs to do.">
        <ChoiceRow label="Goal" value={goal} onChange={(v) => setGoal(v as Goal)} options={[
          { value: 'explore', icon: <Search size={16} />, t: 'Explore the whole site', d: 'Map every page and control and test what people come to do' },
          { value: 'task', icon: <ListChecks size={16} />, t: 'Test one task', d: 'Describe it; both agents attempt it and the results are compared', disabled: !aiReady, why: 'Needs the AI' },
        ]} />
        {goal === 'task' && (
          <div className="field" style={{ marginTop: 16 }}>
            <label htmlFor="objective">The task</label>
            <textarea id="objective" className="textarea" placeholder="Book an appointment for next Tuesday morning" value={objective} onChange={(e) => setObjective(e.target.value)} />
            <span className="hint">The AI plans the steps from the page. Nothing is submitted for real.</span>
          </div>
        )}
      </Section>}

      {goal === 'explore' && (
        <Section title="Depth" about={cloud ? 'How far the audit goes. Quick needs no AI.' : 'How far the audit goes. Quick needs no AI unless a repository is given.'}>
          <ChoiceRow label="Depth" value={depth} onChange={(v) => setDepth(v as Depth)} options={(Object.keys(DEPTH) as Depth[]).filter((k) => !(cloud && k === 'deep')).map((k) => ({
            value: k, icon: DEPTH[k].icon, t: DEPTH[k].label, d: cloud ? DEPTH[k].d.replace(/ No AI, except to suggest edits to a repository’s files\./, ' No AI.') : DEPTH[k].d, disabled: DEPTH[k].ai && !aiReady, why: 'Needs the AI (not configured)',
          }))} />
        </Section>
      )}

      <Section title="Profile" about="Who the audit tests for.">
        <div className="choice" style={{ cursor: 'default', borderColor: 'var(--accent-line)' }}>
          <Keyboard size={16} aria-hidden />
          <div>
            <div className="t">Keyboard only, compared with a mouse</div>
            <div className="d">The keyboard agent may use only Tab, Shift+Tab, Enter, Space, the arrow keys, Escape and typing. A control counts as a barrier only when the mouse succeeds and the keyboard fails, twice.</div>
            <div className="d" style={{ marginTop: 6 }}>Not tested: screen readers, zoom and reflow, colour contrast, captions. Use dedicated tools for those.</div>
          </div>
        </div>
      </Section>

      {needsUrl && origin && (
        <Section title="Permission" about="AccessPath only visits sites you are allowed to test.">
          {preAuthorized ? (
            <div className="alert"><ShieldCheck size={16} aria-hidden className="ok" /><span><span className="mono">{origin}</span> is already on {hostWord(cfg)}’s list of sites you may test.</span></div>
          ) : (
            <label className="check">
              <input type="checkbox" checked={authorized} onChange={(e) => setAuthorized(e.target.checked)} />
              <span>I own <span className="mono">{origin}</span> or am allowed to test it. <span className="muted">Scope: only pages on this origin. No purchases, bookings, messages or account changes are made.</span></span>
            </label>
          )}
        </Section>
      )}

      <details className="adv">
        <summary><ChevronRight size={14} aria-hidden />Advanced settings</summary>
        <div className="grid2" style={{ paddingBottom: 8 }}>
          <NumField id="maxStates" label="Most pages and views" value={maxStates} set={setMaxStates} min={1} max={40} hint={depth === 'standard' ? 'Standard uses at most 20.' : 'Up to 40.'} />
          <NumField id="maxWf" label="Most tasks" value={maxWf} set={setMaxWf} min={1} max={20} hint={depth === 'quick' ? 'Quick audits test controls, not tasks.' : depth === 'standard' ? 'Standard uses at most 8.' : 'Up to 20.'} disabled={depth === 'quick'} />
          <div className="field">
            <label htmlFor="crawl">Crawl time limit (minutes)</label>
            <input id="crawl" className="input" type="number" min={1} max={30} placeholder={`Default ${crawlDefault}`} value={crawlMin} onChange={(e) => setCrawlMin(e.target.value)} />
          </div>
          <div className="field">
            <label htmlFor="usd">AI spending limit (USD)</label>
            <input id="usd" className="input" type="number" min={0} max={50} step={0.05} placeholder="Server default" value={maxUsd} onChange={(e) => setMaxUsd(e.target.value)} disabled={depth === 'quick' && goal === 'explore' && !repo} />
            <span className="hint">The audit stops calling the AI at this amount.</span>
          </div>
          <div className="field" style={{ gridColumn: '1 / -1' }}>
            <span className="label">Browser</span>
            {cloud ? <p className="muted" style={{ fontSize: 13 }}><Cloud size={14} aria-hidden style={{ verticalAlign: -2, marginRight: 6 }} />Audits on this server run in Notte’s cloud browser.</p> : <ChoiceRow label="Browser engine" value={provider} onChange={(v) => setProvider(v as 'local' | 'notte')} options={[
              { value: 'local', icon: <Monitor size={16} />, t: 'This computer', d: 'Chromium runs locally. Required for local addresses and repositories.' },
              { value: 'notte', icon: <Cloud size={16} />, t: 'Notte cloud browser', d: 'Runs in Notte’s cloud. Public sites only.', disabled: !cfg?.notte_configured, why: 'NOTTE_API_KEY is not set' },
            ]} />}
          </div>
          <dl className="kv" style={{ gridColumn: '1 / -1', gridTemplateColumns: '140px 1fr', fontSize: 12.5 }}>
            <dt>AI model</dt><dd>{cfg?.llm?.model || (cfg ? 'Not configured' : '…')} <span className="faint">(set on the server)</span></dd>
            <dt>Allowed sites</dt><dd className="mono">{(cfg?.authorized_origins || []).join(', ') || '—'}</dd>
          </dl>
        </div>
      </details>

      <div className="sticky-foot">
        <span className="muted grow" style={{ fontSize: 12.5 }}>
          {goal === 'task' ? 'One task, attempted by both agents.' : <>At most {effStates} pages and views{depth !== 'quick' ? ` · ${effWf} tasks` : ''} · {crawlMin || crawlDefault} min crawl{maxUsd ? ` · $${Number(maxUsd).toFixed(2)} AI` : depth === 'quick' ? (repo ? ' · AI only for source edits' : ' · no AI') : ''}</>}
        </span>
        {overToday && !err && <span className="warn" style={{ fontSize: 12.5 }}>Today’s limit is reached: this audit is saved and starts after 00:00 UTC, as soon as the server is awake.</span>}
        {err ? <span className="bad row" role="alert" style={{ fontSize: 12.5, gap: 6 }}><CircleAlert size={14} aria-hidden />{err}</span>
          : problems.length > 0 && <span className="faint" style={{ fontSize: 12.5 }}>{problems[0]}</span>}
        <button type="submit" className="btn primary" disabled={busy} aria-disabled={problems.length > 0} title={problems[0]}>
          {busy ? <LoaderCircle size={15} className="spin" aria-hidden /> : <Play size={15} aria-hidden />}{busy ? 'Starting…' : goal === 'task' ? 'Test the task' : overToday ? 'Save for after 00:00 UTC' : 'Start audit'}
        </button>
      </div>
    </form>
  );
}

function Section({ title, about, children }: { title: string; about: string; children: ReactNode }) {
  return (
    <section className="form-section" aria-label={title}>
      <div className="about"><h2>{title}</h2><p>{about}</p></div>
      <div>{children}</div>
    </section>
  );
}

function ChoiceRow({ label, value, onChange, options }: {
  label: string; value: string; onChange: (v: string) => void;
  options: { value: string; icon: ReactNode; t: string; d: string; disabled?: boolean; why?: string }[];
}) {
  const onKey = (e: React.KeyboardEvent, i: number) => {
    const enabled = options.map((o, k) => (!o.disabled ? k : -1)).filter((k) => k >= 0);
    const pos = enabled.indexOf(i);
    let j = -1;
    if (e.key === 'ArrowRight' || e.key === 'ArrowDown') j = enabled[(pos + 1) % enabled.length];
    if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') j = enabled[(pos - 1 + enabled.length) % enabled.length];
    if (j >= 0) {
      e.preventDefault();
      onChange(options[j].value);
      (e.currentTarget.parentElement?.children[j] as HTMLElement)?.focus();
    }
  };
  return (
    <div className="choice-grid" role="radiogroup" aria-label={label} style={{ gridTemplateColumns: `repeat(${Math.min(options.length, 3)}, minmax(0, 1fr))` }}>
      {options.map((o, i) => (
        <button key={o.value} type="button" role="radio" className="choice" aria-checked={o.value === value} aria-disabled={o.disabled || undefined}
          tabIndex={o.value === value ? 0 : -1} onClick={() => !o.disabled && onChange(o.value)} onKeyDown={(e) => onKey(e, i)}
          style={o.disabled ? { opacity: 0.55, cursor: 'not-allowed' } : undefined}>
          {o.icon}
          <div><div className="t">{o.t}</div><div className="d">{o.d}</div>{o.disabled && o.why && <div className="d warn" style={{ marginTop: 4 }}>{o.why}</div>}</div>
        </button>
      ))}
    </div>
  );
}

function NumField({ id, label, value, set, min, max, hint, disabled }: { id: string; label: string; value: number; set: (n: number) => void; min: number; max: number; hint?: string; disabled?: boolean }) {
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <input id={id} className="input" type="number" min={min} max={max} value={value} disabled={disabled}
        onChange={(e) => set(Math.max(min, Math.min(max, Number(e.target.value) || min)))} />
      {hint && <span className="hint">{hint}</span>}
    </div>
  );
}

