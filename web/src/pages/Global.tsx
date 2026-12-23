import {
  CircleCheck, Cloud, History, Keyboard, LoaderCircle, Monitor, Moon, MousePointer2, OctagonX, Play, Share2, Sun, SunMoon, TriangleAlert,
} from 'lucide-react';
import { Fragment, useEffect, useState, type ReactNode } from 'react';
import { Workspace } from '../components/audit/Workspace';
import { GraphView } from '../components/graph/GraphView';
import { FindingsView } from '../components/report/Findings';
import { RepairsView, repairRows } from '../components/report/Repairs';
import { useShell } from '../components/shell/Shell';
import { Empty, Segmented, Tooltip } from '../components/ui';
import { api, frameUrl, type AuditRecord } from '../lib/api';
import { isRunning, type AuditModel } from '../lib/audit';
import { dateTime, duration, host, pct, plainReason, usd } from '../lib/format';
import { useTheme } from '../lib/prefs';
import { href, navigate, setQuery, type Route } from '../lib/router';
import { hostWord, isCloud, useConfig } from '../lib/config';
import { useAudit } from '../lib/useAudit';
import { useModels } from '../lib/useModels';
import { StatusChip } from './audit/AuditPage';

// ================================================================================================ graph (pick an audit)

export function GraphPage({ route }: { route: Route }) {
  const { models, loading } = useModels(20);
  const withGraph = models.filter((m) => m.pages.length > 0);
  const id = route.query.get('a') || withGraph[0]?.id || null;
  useShell([{ label: 'Accessibility graph' }], null, []);
  if (loading) return <div className="empty"><LoaderCircle size={22} className="spin" aria-hidden /><p>Loading audits…</p></div>;
  if (!withGraph.length) {
    return <div className="page"><Empty icon={<Share2 size={28} aria-hidden />} title="No graph yet" actions={<a className="btn primary" href={href('/new')}>New audit</a>}>The graph shows every page and control an audit found, and where the keyboard cannot follow the mouse.</Empty></div>;
  }
  return (
    <div className="audit">
      <div className="toolbar">
        <h1 style={{ fontSize: 15 }}>Accessibility graph</h1>
        <label className="row" style={{ gap: 8, fontSize: 13 }}><span className="muted">Audit</span>
          <select className="select" style={{ width: 360 }} value={id || ''} onChange={(e) => setQuery('a', e.target.value)}>
            {withGraph.map((m) => <option key={m.id} value={m.id}>{host(m.startUrl)} · {dateTime(m.createdAt)} · {m.pages.length} states</option>)}
          </select>
        </label>
        <span className="grow" />
        {id && <a className="btn sm ghost" href={href(`/audits/${id}/summary`)}>Open the audit</a>}
      </div>
      <div className="tabpanel fill">{id && <GraphFor id={id} />}</div>
    </div>
  );
}

function GraphFor({ id }: { id: string }) {
  const { model, loading } = useAudit(id);
  if (loading) return <div className="empty"><LoaderCircle size={22} className="spin" aria-hidden /></div>;
  return <GraphView model={model} />;
}

// ================================================================================================ findings / repairs across audits

export function FindingsPage({ route }: { route: Route }) {
  useShell([{ label: 'Findings' }]);
  const { models, loading } = useModels(20);
  if (loading) return <div className="empty"><LoaderCircle size={22} className="spin" aria-hidden /><p>Loading findings from recent audits…</p></div>;
  const rows = models.flatMap((m) => m.findings.map((f) => ({ f, m })));
  return (
    <div className="audit">
      <div className="toolbar"><h1 style={{ fontSize: 15 }}>Findings</h1><span className="muted" style={{ fontSize: 12.5 }}>from the {models.length} most recent audits</span></div>
      <div className="tabpanel fill"><FindingsView rows={rows} global selectedId={route.query.get('f')} emptyText="Run an audit to see findings here." /></div>
    </div>
  );
}

export function RepairsPage({ route }: { route: Route }) {
  useShell([{ label: 'Repairs' }]);
  const { models, loading } = useModels(20);
  if (loading) return <div className="empty"><LoaderCircle size={22} className="spin" aria-hidden /><p>Loading repairs…</p></div>;
  return (
    <div className="audit">
      <div className="toolbar"><h1 style={{ fontSize: 15 }}>Repairs</h1><span className="muted" style={{ fontSize: 12.5 }}>from the {models.length} most recent audits. Nothing is called verified unless it was checked.</span></div>
      <div className="tabpanel fill"><RepairsView rows={repairRows(models)} global selectedId={route.query.get('r')} /></div>
    </div>
  );
}

// ================================================================================================ benchmarks

function md(cell: string): ReactNode {
  // Table cells from the reports: **bold** and `code` only; everything else is text.
  const parts = cell.split(/(\*\*[^*]+\*\*|`[^`]+`)/g).filter(Boolean);
  return parts.map((p, i) => (p.startsWith('**') ? <b key={i}>{p.slice(2, -2)}</b> : p.startsWith('`') ? <code key={i}>{p.slice(1, -1)}</code> : <Fragment key={i}>{p}</Fragment>));
}

function MdTable({ rows, caption }: { rows: string[][]; caption: string }) {
  if (!rows?.length) return null;
  return (
    <div className="table-wrap">
      <table className="t">
        <caption className="sr-only">{caption}</caption>
        <thead><tr>{rows[0].map((h, i) => <th key={i} scope="col">{md(h)}</th>)}</tr></thead>
        <tbody>{rows.slice(1).map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j} className="wrap" style={{ height: 'auto' }}>{md(c)}</td>)}</tr>)}</tbody>
      </table>
    </div>
  );
}

function Confusion({ c, label }: { c: { tp: number; fp: number; fn: number; tn: number }; label: string }) {
  return (
    <table className="cm">
      <caption className="sr-only">Confusion matrix: {label}</caption>
      <thead><tr><td className="hd" /><th scope="col" className="hd">Real barrier</th><th scope="col" className="hd">No barrier</th></tr></thead>
      <tbody>
        <tr><th scope="row" className="hd">Reported</th><td className="good" title="True positives">{c.tp}</td><td className={c.fp ? 'badc' : ''} title="False positives">{c.fp}</td></tr>
        <tr><th scope="row" className="hd">Not reported</th><td className={c.fn ? 'badc' : ''} title="Missed barriers">{c.fn}</td><td className="good" title="True negatives">{c.tn}</td></tr>
      </tbody>
    </table>
  );
}

function Prf({ c }: { c: { precision?: number; recall?: number; f1?: number } }) {
  return (
    <div className="metrics" style={{ width: 480, gridTemplateColumns: "repeat(3, minmax(0, 1fr))" }}>
      <div className="metric"><div className="l">Precision</div><div className="v">{pct(c.precision, 1)}</div></div>
      <div className="metric"><div className="l">Recall</div><div className="v">{pct(c.recall, 1)}</div></div>
      <div className="metric"><div className="l">F1</div><div className="v">{pct(c.f1, 1)}</div></div>
    </div>
  );
}

function Block({ b, children }: { b: any; children: ReactNode }) {
  return (
    <section className="panel bench-block" aria-labelledby={`bb-${b.id}`}>
      <div className="panel-head" style={{ flexWrap: 'wrap' }}>
        <h2 id={`bb-${b.id}`}>{b.title}</h2>
        <span className="badge plain">{b.split}</span>
        <span className="grow" />
        {(b.generated_at || b.started_at) && <span className="faint" style={{ fontSize: 12 }}>{dateTime((b.generated_at || b.started_at) * 1000)}</span>}
      </div>
      <div className="panel-body">
        <p className="muted" style={{ fontSize: 13 }}>{b.description}</p>
        {children}
        {b.reproduce && <div className="faint" style={{ fontSize: 12 }}>Reproduce: <code>{b.reproduce}</code></div>}
        {b.source && <div className="faint" style={{ fontSize: 12 }}>Source: <code>{b.source}</code></div>}
      </div>
    </section>
  );
}

function FailureList({ rows, render }: { rows: any[]; render: (r: any) => ReactNode }) {
  if (!rows?.length) return <p className="faint" style={{ fontSize: 12.5 }}>No failures in this set.</p>;
  return (
    <details className="adv">
      <summary>Show the {rows.length} failure{rows.length === 1 ? '' : 's'}</summary>
      <ul className="steps" style={{ fontSize: 12.5 }}>{rows.map((r, i) => <li key={i}>{render(r)}</li>)}</ul>
    </details>
  );
}

export function BenchmarksPage() {
  useShell([{ label: 'Benchmarks' }]);
  const cfg = useConfig();
  const [data, setData] = useState<{ available: boolean; blocks: any[]; missing: string[] } | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => { api.benchmarks().then(setData).catch((e) => setErr(e.message)); }, []);
  const by = (id: string) => data?.blocks.find((b) => b.id === id);
  const sc = by('scenarios');
  const real = by('real-sites');
  const bars = real?.found?.slice(1).map((r: string[]) => {
    const m = /(\d+)\s*\/\s*(\d+)/.exec(r[1].replace(/\*/g, ''));
    return m ? { tool: r[0].replace(/\*/g, ''), n: Number(m[1]), of: Number(m[2]), us: /AccessPath/.test(r[0]) } : null;
  }).filter(Boolean) as { tool: string; n: number; of: number; us: boolean }[] | undefined;
  return (
    <div className="page" style={{ maxWidth: 1100 }}>
      <div className="page-head"><div><h1>Benchmarks</h1><p>Every number here is read from a stored report. Development data and first runs on unseen data are kept apart, and failures are shown.</p></div></div>
      {err && <div className="alert danger"><OctagonX size={16} aria-hidden />{err}</div>}
      {!data && !err && <div className="empty"><LoaderCircle size={22} className="spin" aria-hidden /></div>}
      {data && !data.available && <Empty title={`No benchmark reports on ${hostWord(cfg)}`}>{isCloud(cfg) ? 'The benchmark reports are kept with the source code, not on this public server.' : 'Run the benchmarks to create them.'}</Empty>}
      {data?.missing?.length ? <div className="alert warning" style={{ marginBottom: 8 }}><TriangleAlert size={16} aria-hidden />Not found: {data.missing.join(', ')}</div> : null}

      {sc && (
        <Block b={sc}>
          <div className="row" style={{ gap: 24, flexWrap: 'wrap', alignItems: 'flex-start' }}>
            <Confusion c={sc.accesspath} label="AccessPath, scenario benchmark" />
            <div className="col" style={{ gap: 12 }}>
              <Prf c={sc.accesspath} />
              <p className="muted" style={{ fontSize: 12.5 }}>{sc.runs} runs · {sc.accesspath.inconclusive} inconclusive (not counted as barriers) · same verdict on all 3 repeats in {sc.reliability.consistent_cases} of {sc.reliability.cases} cases · failure point located in {sc.localization.correct} of {sc.localization.evaluated}</p>
            </div>
          </div>
          <div className="table-wrap">
            <table className="t">
              <caption className="sr-only">Scenario benchmark by split</caption>
              <thead><tr><th scope="col">Split</th><th scope="col">Runs</th><th scope="col">Precision</th><th scope="col">Recall</th><th scope="col">Missed</th><th scope="col">False positives</th><th scope="col">Inconclusive</th></tr></thead>
              <tbody>{Object.entries(sc.by_split || {}).map(([k, v]: [string, any]) => (
                <tr key={k}><td>{k === 'dev' ? 'Development' : k === 'heldout' ? 'Held-out' : k}</td><td className="num">{v.runs}</td><td className="num">{pct(v.accesspath.precision, 1)}</td><td className="num">{pct(v.accesspath.recall, 1)}</td><td className="num">{v.accesspath.fn}</td><td className="num">{v.accesspath.fp}</td><td className="num">{v.accesspath.inconclusive}</td></tr>
              ))}</tbody>
            </table>
          </div>
          <p className="muted" style={{ fontSize: 12.5 }}>axe-core {sc.axe_version} on the same pages found {sc.baseline_lenient.tp} of {sc.baseline_lenient.tp + sc.baseline_lenient.fn} barriers (lenient scoring).</p>
          <FailureList rows={sc.failures} render={(f) => <><b>{f.scenario}</b> ({f.split}): {f.verdict}. <span className="muted">{f.reason}</span></>} />
        </Block>
      )}

      {['explore-dev', 'explore-heldout', 'explore-heldout6'].map((id) => {
        const b = by(id);
        if (!b) return null;
        const mt = b.metrics || {};
        return (
          <Block key={id} b={b}>
            <div className="row" style={{ gap: 24, flexWrap: 'wrap', alignItems: 'flex-start' }}>
              {mt.barrier && <Confusion c={mt.barrier} label={b.title} />}
              <div className="col" style={{ gap: 12 }}>
                {mt.barrier && <Prf c={mt.barrier} />}
                <p className="muted" style={{ fontSize: 12.5 }}>
                  {mt.explorations} explorations{mt.errors ? `, ${mt.errors} errors` : ''}
                  {mt.alternatives_correct ? ` · alternatives correct ${mt.alternatives_correct}` : ''}{mt.repairs_verified ? ` · repairs verified ${mt.repairs_verified}` : ''}
                  {mt.llm_cost_usd != null ? ` · AI cost ${usd(mt.llm_cost_usd, 2)}` : ''}{mt.mean_duration_s ? ` · ${duration(mt.mean_duration_s * 1000)} per site` : ''}
                </p>
              </div>
            </div>
            {b.groups && (
              <div className="table-wrap">
                <table className="t"><caption className="sr-only">Results by group</caption>
                  <thead><tr><th scope="col">Group</th><th scope="col">Sites</th><th scope="col">Found</th><th scope="col">Missed</th><th scope="col">False positives</th><th scope="col">Recall</th></tr></thead>
                  <tbody>{b.groups.map((g: any) => <tr key={g.group}><td>{g.group}</td><td className="num">{g.metrics.explorations}</td><td className="num">{g.metrics.barrier.tp}</td><td className="num">{g.metrics.barrier.fn}</td><td className="num">{g.metrics.barrier.fp}</td><td className="num">{pct(g.metrics.barrier.recall, 1)}</td></tr>)}</tbody>
                </table>
              </div>
            )}
            <FailureList rows={(b.rows || []).filter((r: any) => r.outcome === 'missed' || r.outcome === 'fn' || r.outcome === 'fp')}
              render={(r) => <><b>{r.portal}</b> <code>{r.page}</code>: {r.outcome === 'fp' ? 'reported, but no barrier' : 'barrier missed'}{r.verdicts?.length ? <span className="muted"> ({r.verdicts.join(', ')})</span> : null}</>} />
          </Block>
        );
      })}

      {real && (
        <Block b={real}>
          {bars && (
            <div className="hbars" role="img" aria-label={bars.map((x) => `${x.tool}: ${x.n} of ${x.of}`).join('; ')}>
              {bars.map((x) => (
                <div key={x.tool} className={`hbar${x.us ? ' us' : ''}`}>
                  <span className="ellipsis" title={x.tool}>{x.tool}</span>
                  <div className="track"><div className="fill" style={{ width: `${(x.n / x.of) * 100}%` }} /></div>
                  <span className="val">{x.n}/{x.of}</span>
                </div>
              ))}
            </div>
          )}
          <p className="faint" style={{ fontSize: 12 }}>Barrier tasks found (errors only for the checkers). The checkers read the page as loaded; AccessPath drives it.</p>
          <MdTable rows={real.found} caption="Barrier tasks found per tool and scoring rule" />
          <details className="adv"><summary>Per site</summary><MdTable rows={real.sites} caption="Per-site results" /></details>
          <details className="adv"><summary>Reports on sites with no known barrier</summary><MdTable rows={real.clean_sites} caption="Reports on clean sites" /></details>
        </Block>
      )}

      {by('live10') && (
        <Block b={by('live10')}>
          <div className="alert danger"><OctagonX size={16} aria-hidden /><span>{by('live10').result}</span></div>
          <MdTable rows={by('live10').detection} caption="Root causes and what the engine reported" />
          <details className="adv"><summary>The false positives</summary><MdTable rows={by('live10').false_positives} caption="False positives" /></details>
        </Block>
      )}
    </div>
  );
}

// ================================================================================================ demo

const DEMO_PATH = '/sites/portal-clinic/home';
const DEMO_STEPS: { t: string; done: (m: AuditModel) => boolean; tab: string; ai?: boolean; quick?: boolean }[] = [
  { t: 'Open the clinic portal (synthetic, on this computer)', done: (m) => m.pages.length > 0, tab: 'live' },
  { t: 'Map the pages with a mouse and with the keyboard', done: (m) => m.pages.length > 3, tab: 'live' },
  { t: 'Find menus, dialogs and panels that open in place', done: (m) => m.pages.some((p) => p.kind === 'view'), tab: 'graph' },
  { t: 'Try every control with a mouse, then with the keyboard', done: (m) => m.edges.some((e) => e.keyboardOk != null), tab: 'live', quick: true },
  { t: 'Ask the AI what people come here to do', done: (m) => (m.workflowCount ?? 0) > 0, tab: 'live', ai: true },
  { t: 'Run each task with a mouse agent and a keyboard-only agent', done: (m) => m.runs.length > 0, tab: 'live', ai: true },
  { t: 'Spot where the keyboard agent gets stuck', done: (m) => m.findings.some((f) => f.status === 'confirmed' || f.status === 'potential'), tab: 'findings' },
  { t: 'Reproduce it from scratch before reporting', done: (m) => m.findings.some((f) => f.status === 'confirmed'), tab: 'findings' },
  { t: 'Look for another keyboard route', done: (m) => ['impact', 'repair', 'fixes', 'done'].includes(m.phase) || !isRunning(m), tab: 'impact', ai: true },
  { t: 'Work out what each barrier takes away', done: (m) => !!m.impact || ['repair', 'fixes', 'done'].includes(m.phase), tab: 'impact' },
  { t: 'Apply a repair and re-run the task to verify it', done: (m) => m.findings.some((f) => f.repair?.verified), tab: 'repairs', ai: true },
  { t: 'Write a fix for each barrier and check it in the browser', done: (m) => Object.keys(m.fixes).length > 0 || (!isRunning(m) && m.depth === 'quick'), tab: 'repairs', quick: true },
  { t: 'Read the report', done: (m) => m.status === 'finished', tab: 'summary' },
];

export function DemoPage({ route }: { route: Route }) {
  const id = route.query.get('a');
  const replay = Number(route.query.get('replay')) || 0;
  useShell([{ label: 'Demo' }], null, [id]);
  if (id) return <DemoRun id={id} replay={replay} />;
  return <DemoStart />;
}

function DemoStart() {
  const cfg = useConfig();
  const [past, setPast] = useState<AuditRecord[]>([]);
  const [busy, setBusy] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    api.audits(200).then((rows) => setPast(rows.filter((r) => r.start_url.includes('/sites/portal-') && r.status === 'finished'))).catch(() => undefined);
  }, []);
  const origin = cfg?.bench_origin;
  const start = async (depth: 'quick' | 'deep') => {
    if (!origin) return;
    setBusy(depth); setErr(null);
    try {
      const r = await api.start({ start_url: `${origin}${DEMO_PATH}`, mode: depth === 'quick' ? 'quick' : 'deep', depth, provider: 'local', authorized: true, max_usd: depth === 'deep' ? 0.5 : null, max_states: 24, max_workflows: 8 });
      navigate(`/demo?a=${r.exploration_id}`);
    } catch (e) { setErr((e as Error).message); setBusy(null); }
  };
  if (isCloud(cfg)) {
    return (
      <div className="page" style={{ maxWidth: 980 }}>
        <div className="page-head"><div><h1>Demo</h1></div></div>
        <Empty icon={<Play size={28} aria-hidden />} title="The demo runs on a local install"
          actions={<><a className="btn primary" href={href('/new')}>Audit a website</a><a className="btn" href={href('/audits')}>See past audits</a></>}>
          The demo audits a synthetic clinic portal served by AccessPath itself, which this public server does not run. Audit a public website instead, or replay a past audit with Play Live.
        </Empty>
      </div>
    );
  }
  return (
    <div className="page" style={{ maxWidth: 980 }}>
      <div className="page-head"><div><h1>Demo</h1><p>A real audit of a synthetic clinic portal that runs on this computer. Its barriers were built in on purpose; no real site is visited.</p></div></div>
      <div className="grid2">
        <section className="panel">
          <div className="panel-head"><Play size={15} aria-hidden /><h2>Run the demo audit</h2><span className="badge plain">Synthetic site</span></div>
          <div className="panel-body col" style={{ gap: 12 }}>
            <p className="muted" style={{ fontSize: 13 }}>Starts a real audit of <span className="mono">{origin ? `${origin}${DEMO_PATH}` : 'the benchmark server'}</span> and walks you through each step as it happens.</p>
            <p className="faint" style={{ fontSize: 12.5 }}>This portal’s barriers are inside its forms (a date picker, a radio group). A Deep audit tests those tasks; a Quick audit checks only the links and buttons on each page and may report none.</p>
            <div className="row" style={{ flexWrap: 'wrap' }}>
              <button type="button" className="btn primary" disabled={!origin || !!busy || !cfg?.llm?.ai_ready} onClick={() => start('deep')} title={!cfg?.llm?.ai_ready ? 'Needs the AI' : undefined}>
                {busy === 'deep' ? <LoaderCircle size={15} className="spin" aria-hidden /> : <Play size={15} aria-hidden />}Deep audit (AI, up to $0.50)
              </button>
              <button type="button" className="btn" disabled={!origin || !!busy} onClick={() => start('quick')}>
                {busy === 'quick' ? <LoaderCircle size={15} className="spin" aria-hidden /> : <Play size={15} aria-hidden />}Quick audit (no AI)
              </button>
            </div>
            {!origin && cfg && <p className="bad" style={{ fontSize: 12.5 }}>The benchmark server is not configured.</p>}
            {err && <p className="bad" role="alert" style={{ fontSize: 12.5 }}>{err}</p>}
          </div>
        </section>
        <section className="panel">
          <div className="panel-head"><History size={15} aria-hidden /><h2>Watch a recorded run</h2><span className="badge warning">Replay</span></div>
          <div className="panel-body col" style={{ gap: 8 }}>
            <p className="muted" style={{ fontSize: 13 }}>Replays the stored event log of a finished demo audit at 4× speed, clearly labelled as a replay.</p>
            {past.length === 0 ? <p className="faint" style={{ fontSize: 12.5 }}>No finished demo audit with an event log yet. Run one first.</p> : (
              <div className="list" style={{ border: '1px solid var(--border)', borderRadius: 8 }}>
                {past.slice(0, 5).map((r) => (
                  <a key={r.id} className="list-item" href={href(`/demo?a=${r.id}&replay=4`)}>
                    <Play size={14} aria-hidden style={{ marginTop: 3 }} />
                    <div className="grow"><div className="t">{new URL(r.start_url).pathname}</div><div className="d">{dateTime(r.created_at * 1000)} · {r.summary?.barriers_confirmed ?? '—'} barriers</div></div>
                  </a>
                ))}
              </div>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}

function DemoRun({ id, replay }: { id: string; replay: number }) {
  const { model: m, loading } = useAudit(id, { replaySpeed: replay });
  const steps = DEMO_STEPS.filter((s) => (m.depth === 'quick' ? !s.ai : !s.quick));
  const firstOpen = steps.findIndex((s) => !s.done(m));
  return (
    <div className="audit">
      <h1 className="sr-only">Demo audit of the synthetic clinic portal</h1>
      {replay > 0 && <div className="replay-banner" role="status"><History size={14} aria-hidden />Recorded run from {m.createdAt ? dateTime(m.createdAt) : '…'}, replayed at {replay}×. This is a replay, not a live audit.</div>}
      <div style={{ flex: 1, minHeight: 0, display: 'flex' }}>
        <aside className="ws-pane" style={{ width: 300, flex: 'none', borderRight: '1px solid var(--border)' }} aria-label="Demo steps">
          <div className="ws-pane-head">What is happening <span className="grow" /><StatusChip status={m.status} /></div>
          <div className="ws-scroll" style={{ padding: 8 }}>
            <ol className="demo-steps">
              {steps.map((s, i) => {
                const done = s.done(m);
                const now = i === firstOpen && isRunning(m);
                return (
                  <li key={i} className={done ? 'done' : now ? 'now' : ''} aria-current={now ? 'step' : undefined}>
                    <span className="grow">{s.t}{done && <span className="sr-only"> (done)</span>}
                      {(done || now) && <a href={href(`/audits/${id}/${s.tab}${replay ? `?replay=${replay}` : ''}`)} style={{ display: 'block', fontSize: 12 }}>Show me</a>}</span>
                  </li>
                );
              })}
            </ol>
          </div>
        </aside>
        <div style={{ flex: 1, minWidth: 0, display: 'flex', flexDirection: 'column' }}>
          {loading ? <div className="empty"><LoaderCircle size={22} className="spin" aria-hidden /></div> : <Workspace m={m} />}
        </div>
      </div>
    </div>
  );
}

// ================================================================================================ settings

export function SettingsPage() {
  useShell([{ label: 'Settings' }]);
  const [theme, setTheme] = useTheme();
  const cfg = useConfig();
  const cloud = isCloud(cfg);
  const [usage, setUsage] = useState<Record<string, any> | null>(null);
  useEffect(() => {
    api.usage().then(setUsage).catch(() => setUsage({}));
  }, []);
  const llm = cfg?.llm || {};
  const tot = usage?.process_totals || {};
  const yes = (ok: boolean, a: string, b: string) => <span className={`row ${ok ? 'ok' : 'warn'}`} style={{ gap: 6 }}>{ok ? <CircleCheck size={14} aria-hidden /> : <TriangleAlert size={14} aria-hidden />}{ok ? a : b}</span>;
  return (
    <div className="page narrow">
      <div className="page-head"><div><h1>Settings</h1><p>Preferences are kept in this browser. Engine settings come from the server’s environment and are read-only here.</p></div></div>
      <section className="form-section"><div className="about"><h2>Theme</h2></div>
        <Segmented label="Theme" value={theme} onChange={setTheme} options={[
          { value: 'system', label: <><SunMoon size={14} aria-hidden />System</> }, { value: 'light', label: <><Sun size={14} aria-hidden />Light</> }, { value: 'dark', label: <><Moon size={14} aria-hidden />Dark</> },
        ]} />
      </section>
      <section className="form-section"><div className="about"><h2>AI</h2><p>Used to find tasks, plan steps and write repairs. Keys stay on the server.</p></div>
        <dl className="kv">
          <dt>Status</dt><dd>{cfg ? yes(!!llm.ai_ready, 'Configured', llm.error || 'Not configured') : '…'}</dd>
          <dt>Provider</dt><dd>{llm.provider || '—'}</dd>
          <dt>Model</dt><dd className="mono">{llm.model || '—'}</dd>
          <dt>Spent since start</dt><dd>{tot.cost_usd != null ? `${usd(tot.cost_usd, 4)} in ${tot.calls ?? 0} calls` : '—'}{llm.max_usd != null ? <span className="faint"> · limit {usd(llm.max_usd, 2)}</span> : null}</dd>
        </dl>
      </section>
      <section className="form-section"><div className="about"><h2>Browsers</h2></div>
        <dl className="kv">
          {!cloud && <><dt><Monitor size={13} aria-hidden /> This computer</dt><dd>{yes(true, 'Available (default)', '')}</dd></>}
          <dt><Cloud size={13} aria-hidden /> Notte cloud</dt><dd>{cfg ? yes(!!cfg.notte_configured, 'Configured', 'NOTTE_API_KEY not set') : '…'}</dd>
        </dl>
      </section>
      <section className="form-section"><div className="about"><h2>Sites you may test</h2><p>Added when you confirm permission for a new site.</p></div>
        <ul className="steps mono" style={{ fontSize: 12.5 }}>{(cfg?.authorized_origins || []).map((o: string) => <li key={o}>{o}</li>)}</ul>
      </section>
      <section className="form-section" id="shortcuts"><div className="about"><h2>Keyboard shortcuts</h2></div>
        <div className="shortcut-list">
          <span><kbd>⌘</kbd> <kbd>K</kbd></span><span>Command menu (Ctrl+K on Windows and Linux)</span>
          <span><kbd>/</kbd></span><span>Search findings</span>
          <span><kbd>\</kbd></span><span>Open or close the inspector drawer in the live view</span>
          <span><kbd>Esc</kbd></span><span>Close a panel or dialog</span>
          <span><kbd>←</kbd> <kbd>→</kbd></span><span>Move between tabs and options</span>
          <span><kbd>Tab</kbd></span><span>Move between graph nodes; <kbd>Enter</kbd> inspects one</span>
        </div>
      </section>
      {cfg && !cloud && <section className="form-section"><div className="about"><h2>Lab</h2><p>The original research console.</p></div>
        <div><a className="btn" href="/lab/">Open the lab</a></div>
      </section>}
    </div>
  );
}

// ================================================================================================ single-task run

export function RunPage({ id }: { id: string }) {
  const [run, setRun] = useState<Record<string, any> | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [mode, setMode] = useState<'standard' | 'keyboard'>('keyboard');
  const parent: string | null = run?.parent_id || null;
  useShell(parent
    ? [{ label: 'Audits', to: '/audits' }, { label: run?.task?.start_url ? host(run.task.start_url) : 'Audit', to: `/audits/${parent}/workflows` }, { label: run?.task?.title || id }]
    : [{ label: 'Tasks' }, { label: run?.task?.title || id }], null, [run?.task?.title, parent]);
  useEffect(() => {
    let alive = true;
    let t: number | undefined;
    const load = () => api.run(id).then((r) => {
      if (!alive) return;
      setRun(r);
      if (['queued', 'running', 'planning'].includes(r.status)) t = window.setTimeout(load, 2000);
    }).catch((e) => alive && setErr(e.message));
    load();
    return () => { alive = false; window.clearTimeout(t); };
  }, [id]);
  if (err) return <div className="page"><Empty level={1} title="This task run could not be opened">{err}</Empty></div>;
  if (!run) return <div className="empty"><LoaderCircle size={22} className="spin" aria-hidden /></div>;
  const running = ['queued', 'running', 'planning'].includes(run.status);
  const rep = run.report || {};
  const agents: Record<string, any> = { standard: rep.standard || {}, keyboard: rep.keyboard || {} };
  const shots: any[] = agents[mode]?.frames || [];
  const verdict = rep.verdict || run.verdict;
  const runningStatus = run.status;
  const vText: Record<string, string> = {
    no_barrier: 'No barrier: both agents completed the task', barrier_confirmed: 'Barrier: the mouse agent completed it, the keyboard agent did not',
    inconclusive: 'Inconclusive', app_failure: 'The website failed for both agents',
    unverified: 'Not verified: no barrier seen, but completion could not be checked',
  };
  // An agent's own result. Only "blocked" is a failure on the site's side; agent and website errors are not accessibility findings.
  const AGENT: Record<string, { t: string; tone: string }> = {
    completed: { t: 'Completed', tone: 'success' }, unverified: { t: 'Finished its steps, not verified', tone: 'warning' },
    blocked: { t: 'Blocked', tone: 'danger' }, agent_failure: { t: 'The agent failed (not a site barrier)', tone: 'neutral' },
    app_failure: { t: 'The website returned an error', tone: 'neutral' }, timeout: { t: 'Ran out of time', tone: 'neutral' },
    ambiguous: { t: 'Unclear result', tone: 'neutral' }, cancelled: { t: 'Stopped', tone: 'neutral' },
  };
  return (
    <div className="page">
      <div className="page-head">
        <div><h1>{run.task?.title || 'Task'}</h1><p className="mono">{run.task?.start_url}</p></div>
        {(running || !verdict) && <StatusChip status={running ? 'running' : runningStatus} />}
      </div>
      {running && <div className="alert info"><LoaderCircle size={16} className="spin" aria-hidden />Both agents are working on the task. This page updates by itself.</div>}
      {verdict && (
        <div className={`alert ${verdict === 'barrier_confirmed' ? 'danger' : verdict === 'no_barrier' ? '' : 'warning'}`}>
          {verdict === 'barrier_confirmed' ? <OctagonX size={16} aria-hidden /> : verdict === 'no_barrier' ? <CircleCheck size={16} aria-hidden className="ok" /> : <TriangleAlert size={16} aria-hidden />}
          <span><b>{vText[verdict] || verdict}.</b> {plainReason(rep.verdict_reason || run.verdict_reason)}</span>
        </div>
      )}
      <div className="ba" style={{ marginTop: 16 }}>
        {(['standard', 'keyboard'] as const).map((k) => {
          const a = agents[k] || {};
          const st = a.status ? AGENT[a.status] || { t: a.status, tone: 'neutral' } : null;
          return (
            <div key={k} className={`ba-card ${st ? st.tone : 'neutral'}`}>
              <div className="h row" style={{ gap: 6 }}>{k === 'standard' ? <MousePointer2 size={13} aria-hidden /> : <Keyboard size={13} aria-hidden />}{k === 'standard' ? 'Mouse agent' : 'Keyboard-only agent'}</div>
              <div className="v">{st ? st.t : running ? 'Working…' : 'No result'}</div>
              {a.status_reason && <div className="d">{plainReason(a.status_reason)}</div>}
            </div>
          );
        })}
      </div>
      {shots.length > 0 && (
        <section className="section">
          <h2>Steps <Segmented label="Agent" value={mode} onChange={setMode} options={[{ value: 'standard', label: 'Mouse' }, { value: 'keyboard', label: 'Keyboard' }]} /></h2>
          <div className="grid3">
            {shots.map((s: any, i: number) => (
              <figure key={i} className="evi" style={{ margin: 0 }}>
                <div className="eh">{/^initial/i.test(shots[0]?.caption || '') ? (i === 0 ? 'Start' : `Step ${i}`) : `Step ${i + 1}`}</div>
                <img src={frameUrl(id, s.file)} alt={s.caption || `Step ${i + 1}`} loading="lazy" />
                {s.caption && <figcaption className="et">{s.caption}</figcaption>}
              </figure>
            ))}
          </div>
        </section>
      )}
      <p className="faint" style={{ fontSize: 12, marginTop: 16 }}>Raw record: <a href={`/api/runs/${id}`}>/api/runs/{id}</a> <Tooltip text="Full JSON of this run, including every action and check."><span>(JSON)</span></Tooltip></p>
    </div>
  );
}
