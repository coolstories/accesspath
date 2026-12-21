import {
  ChevronDown, ChevronRight, ChevronsRight, CircleCheck, CircleHelp, CircleX, FileText, Flag, Keyboard, ListChecks, MessageSquareText,
  MousePointer2, OctagonX, PanelBottomClose, PanelBottomOpen, PanelTop, Pause, Play, Route as RouteIcon, ShieldAlert, ShieldCheck, SkipBack,
  SkipForward, Square, TriangleAlert, Wrench, Globe, Hand, Radio,
} from 'lucide-react';
import { Group, Panel, Separator } from 'react-resizable-panels';
import { useEffect, useMemo, useState, type ReactNode } from 'react';
import { frameUrl, shotUrl } from '../../lib/api';
import {
  type AuditModel, type EdgeRec, type PageRec, type PanelFrame, type TimelineItem, COUNT_DEFS, actionText, agentLabel, attemptLabel, auditCounts,
  confirmedEdgeIds, edgeReach, isRunning, keysForStep, keysInNote, panelFrame, parseFocusLabel, reachability, stateReach, verdictLabel,
} from '../../lib/audit';
import { clock, plural, short, usd } from '../../lib/format';
import { navigate } from '../../lib/router';
import { GraphView } from '../graph/GraphView';
import { LiveView } from './LiveView';
import { CopyButton, REACH, Segmented, Shot } from '../ui';

const TL_ICON: Record<string, ReactNode> = {
  page: <FileText size={14} />, view: <PanelTop size={14} />, kbfail: <TriangleAlert size={14} />, barrier: <OctagonX size={14} />,
  ai: <ListChecks size={14} />, note: <MessageSquareText size={14} />, run: <Play size={14} />, pass: <CircleCheck size={14} />,
  alt: <RouteIcon size={14} />, fix: <Wrench size={14} />, fixok: <ShieldCheck size={14} />, shield: <ShieldAlert size={14} />,
  done: <Flag size={14} />, error: <CircleX size={14} />, stop: <Square size={14} />, phase: <ChevronsRight size={14} />, unknown: <CircleHelp size={14} />,
};

function useNarrow(query = '(max-width: 900px)') {
  const [narrow, setNarrow] = useState(() => window.matchMedia(query).matches);
  useEffect(() => {
    const mq = window.matchMedia(query);
    const on = () => setNarrow(mq.matches);
    mq.addEventListener('change', on);
    return () => mq.removeEventListener('change', on);
  }, [query]);
  return narrow;
}

type Center = 'live' | 'browsers' | 'graph';

/** `initialCenter`: 'live' opens the live view (the audit page does so while an audit runs). */
export function Workspace({ m, initialCenter = 'browsers' }: { m: AuditModel; initialCenter?: Center }) {
  const running = isRunning(m);
  const [centerPick, setCenter] = useState<Center>(initialCenter);
  const [page, setPage] = useState<string | null>(null);
  const [drawer, setDrawer] = useState(false);
  const [panePick, setPane] = useState<'live' | 'browsers' | 'graph' | 'pages' | 'timeline'>(initialCenter === 'live' ? 'live' : 'browsers');
  // The live view exists only while the audit runs (and the replay of a recorded run has no live browser).
  const canLive = running && !m.recorded && m.status === 'running';
  const center: Center = centerPick === 'live' && !canLive ? 'browsers' : centerPick;
  const pane = panePick === 'live' && !canLive ? 'browsers' : panePick;
  const narrow = useNarrow();
  if (narrow) {
    // Phones and narrow windows: one pane at a time, full width, instead of three squeezed columns.
    return (
      <div className="ws" style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
        <div className="ws-pane-head" style={{ overflowX: 'auto' }}>
          <Segmented label="Show" value={pane} onChange={setPane} options={[
            ...(canLive ? [{ value: 'live' as const, label: 'Live' }] : []),
            { value: 'browsers', label: 'Browsers' }, { value: 'graph', label: 'Graph' },
            { value: 'pages', label: 'Pages' }, { value: 'timeline', label: 'Timeline' },
          ]} />
        </div>
        <div style={{ flex: 1, minHeight: 0, display: 'flex', flexDirection: 'column' }}>
          {pane === 'live' && <LiveView id={m.id} />}
          {pane === 'browsers' && <Browsers m={m} pageId={page} onPage={setPage} />}
          {pane === 'graph' && <GraphView model={m} compact initialView="structure" focus={page} />}
          {pane === 'pages' && <LeftPane m={m} selected={page} onSelect={(id) => { setPage(id); setPane('browsers'); }} />}
          {pane === 'timeline' && <Timeline m={m} />}
        </div>
      </div>
    );
  }
  if (center === 'live') {
    // The live view gets the whole workspace: a big screen is the point of it (the page list and the investigation
    // feed are one click away under Browsers / Live graph).
    return (
      <div className="ws" style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
        <div className="ws-pane-head" style={{ justifyContent: 'space-between' }}>
          <Segmented label="Center view" value={center} onChange={setCenter} options={[
            { value: 'live' as const, label: <><Radio size={14} aria-hidden />Live view</>, title: 'The browser the audit is driving, as it happens' },
            { value: 'browsers', label: <><MousePointer2 size={14} aria-hidden />Browsers</> },
            { value: 'graph', label: <><RouteIcon size={14} aria-hidden />Live graph</> },
          ]} />
        </div>
        <div style={{ flex: 1, minHeight: 0, display: 'flex', flexDirection: 'column' }}><LiveView id={m.id} /></div>
      </div>
    );
  }
  return (
    <div className="ws" style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      <div style={{ flex: 1, minHeight: 0 }}>
        <Group orientation="horizontal" id="ws-cols">
          <Panel id="ws-left" defaultSize={240} minSize={180} maxSize={420}>
            <LeftPane m={m} selected={page} onSelect={(id) => { setPage(id); setCenter('browsers'); }} />
          </Panel>
          <Separator className="resize-handle" aria-label="Resize the pages panel" />
          <Panel id="ws-center" minSize={360}>
            <div className="ws-pane center">
              <div className="ws-pane-head" style={{ justifyContent: 'space-between' }}>
                <Segmented label="Center view" value={center} onChange={setCenter} options={[
                  ...(canLive ? [{ value: 'live' as const, label: <><Radio size={14} aria-hidden />Live view</>, title: 'The browser the audit is driving, as it happens' }] : []),
                  { value: 'browsers', label: <><MousePointer2 size={14} aria-hidden />Browsers</> },
                  { value: 'graph', label: <><RouteIcon size={14} aria-hidden />Live graph</> },
                ]} />
                <span className="faint hide-md" style={{ fontWeight: 400, fontSize: 12 }}>{running ? 'Screenshots, not live video' : m.recorded ? 'Recorded run' : ''}</span>
              </div>
              <div style={{ flex: 1, minHeight: 0, display: 'flex', flexDirection: 'column' }}>
                {center === 'browsers' ? <Browsers m={m} pageId={page} onPage={setPage} /> : <GraphView model={m} compact initialView="access" focus={page} />}
              </div>
            </div>
          </Panel>
          <Separator className="resize-handle" aria-label="Resize the timeline panel" />
          <Panel id="ws-right" defaultSize={330} minSize={240} maxSize={520}>
            <Timeline m={m} />
          </Panel>
        </Group>
      </div>
      <Drawer m={m} open={drawer} setOpen={setDrawer} />
    </div>
  );
}

// ------------------------------------------------------------------------------------------------ left

function LeftPane({ m, selected, onSelect }: { m: AuditModel; selected: string | null; onSelect: (id: string) => void }) {
  const reach = useMemo(() => reachability(m.pages, m.edges, m.stats), [m.version]); // eslint-disable-line react-hooks/exhaustive-deps
  const counts = useMemo(() => auditCounts(m, reach), [m.version]); // eslint-disable-line react-hooks/exhaustive-deps
  const kids = useMemo(() => {
    const map = new Map<string, PageRec[]>();
    for (const p of m.pages) if (p.parent) (map.get(p.parent) || map.set(p.parent, []).get(p.parent)!).push(p);
    return map;
  }, [m.version]); // eslint-disable-line react-hooks/exhaustive-deps
  const roots = m.pages.filter((p) => !p.parent || !m.pages.some((x) => x.id === p.parent));
  const [closed, setClosed] = useState<Set<string>>(new Set());
  const checking = isRunning(m) ? m.activePage : null;
  const row = (p: PageRec, depth: number): ReactNode => {
    const ch = kids.get(p.id) || [];
    const open = !closed.has(p.id);
    const r = checking === p.id ? 'checking' : stateReach(m, reach, p.id);
    const outs = m.edges.filter((e) => e.source === p.id);
    return (
      <li key={p.id} role="treeitem" aria-expanded={ch.length ? open : undefined} aria-selected={selected === p.id} aria-level={depth + 1}>
        <div className="row" style={{ gap: 0 }}>
          <button type="button" className="tree-row" aria-current={selected === p.id} onClick={() => onSelect(p.id)}
            style={{ paddingLeft: 10 + depth * 12 }} title={p.url}>
            <span className="tw" onClick={(e) => {
              if (!ch.length) return;
              e.stopPropagation();
              const n = new Set(closed);
              if (open) n.add(p.id); else n.delete(p.id);
              setClosed(n);
            }} aria-hidden>{ch.length ? (open ? <ChevronDown size={13} /> : <ChevronRight size={13} />) : null}</span>
            <span className={r === 'reachable' ? 'ok' : r === 'barrier' ? 'bad' : r === 'suspected' ? 'warn' : r === 'checking' ? '' : 'faint'} style={{ display: 'flex', color: r === 'checking' ? 'var(--accent)' : undefined }} aria-label={REACH[r].label}>
              {p.kind === 'view' ? (p.how === 'hover' ? <Hand size={13} /> : <PanelTop size={13} />) : REACH[r].icon}
            </span>
            <span className="nm">{p.label}</span>
            <span className="meta">{outs.length || ''}</span>
          </button>
        </div>
        {ch.length > 0 && open && <ul role="group">{ch.map((c) => row(c, depth + 1))}</ul>}
      </li>
    );
  };
  const tasks = m.findings.filter((f) => f.isTask);
  const pendingTasks = m.workflows.filter((w) => !tasks.some((t) => t.id === w.id));
  return (
    <div className="ws-pane">
      <div className="ws-pane-head">Pages <span className="faint" title={COUNT_DEFS.pagesFound.def}>{plural(counts.pages, 'page')} · {plural(counts.views, 'view')}</span></div>
      <div className="ws-scroll">
        {m.pages.length === 0 ? <p className="muted" style={{ padding: 12, fontSize: 12.5 }}>{isRunning(m) ? 'Opening the first page…' : 'No pages were reached.'}</p> : (
          <ul className="tree" role="tree" aria-label="Pages and views found">{roots.map((p) => row(p, 0))}</ul>
        )}
        {(m.depth !== 'quick' || m.workflows.length > 0) && (
          <>
            <div className="side-section">Workflows <span title={`${COUNT_DEFS.tasksTested.label}${counts.tasksIdentified != null ? ` / ${COUNT_DEFS.tasksIdentified.label.toLowerCase()}` : ''}. ${COUNT_DEFS.tasksTested.def}`}>
              {counts.tasksTested}{counts.tasksIdentified != null ? ` / ${counts.tasksIdentified}` : ''}</span></div>
            <ul className="tree" aria-label="Workflows">
              {tasks.map((f) => (
                <li key={f.id}>
                  <button type="button" className="tree-row" onClick={() => navigate(`/audits/${m.id}/findings?f=${encodeURIComponent(f.id)}`)}>
                    <span className={f.status === 'confirmed' ? 'bad' : f.status === 'passed' ? 'ok' : 'warn'} style={{ display: 'flex' }}>
                      {f.status === 'confirmed' ? <OctagonX size={13} /> : f.status === 'passed' ? <CircleCheck size={13} /> : <CircleHelp size={13} />}
                    </span>
                    <span className="nm">{f.name}</span>
                  </button>
                </li>
              ))}
              {pendingTasks.map((w) => (
                <li key={w.name}><div className="tree-row" style={{ cursor: 'default' }}><span className="faint" style={{ display: 'flex' }}><CircleHelp size={13} /></span><span className="nm muted">{w.name}</span><span className="meta">queued</span></div></li>
              ))}
              {tasks.length + pendingTasks.length === 0 && <li className="muted" style={{ padding: '4px 12px', fontSize: 12.5 }}>{m.depth === 'quick' ? 'Quick audits check controls, not tasks.' : 'Found after the site is mapped.'}</li>}
            </ul>
          </>
        )}
      </div>
    </div>
  );
}

// ------------------------------------------------------------------------------------------------ browsers

function Browsers({ m, pageId, onPage }: { m: AuditModel; pageId: string | null; onPage: (id: string) => void }) {
  const runsWithFrames = m.runs.filter((r) => m.frames.some((f) => f.runId === r.runId));
  if (runsWithFrames.length) return <RunBrowsers m={m} />;
  return <CrawlBrowsers m={m} pageId={pageId} onPage={onPage} />;
}

/** One row of a browser panel's footer. With no value it shows "—" and says why (tooltip and screen-reader text). */
function Field({ k, v, why, mono }: { k: string; v?: string | null; why: string; mono?: boolean }) {
  return (
    <div className="line"><span className="k">{k}</span>
      {v ? <span className={`ellipsis${mono ? ' mono' : ''}`} title={v}>{v}</span>
        : <span className="faint" title={why}>—<span className="sr-only"> ({why})</span></span>}
    </div>
  );
}

function FramePanel({ title, icon, pf, result, tone, runId, rows }: {
  title: string; icon: ReactNode; pf: PanelFrame; result?: ReactNode; tone?: 'good' | 'bad' | null; runId?: string; rows: ReactNode;
}) {
  const [dim, setDim] = useState<{ w: number; h: number } | null>(null);
  const [broken, setBroken] = useState<string | null>(null);
  const frame = pf.frame;
  const src = frame && runId ? frameUrl(runId, frame.file) : null;
  // A load the test browser stopped (a held form submission, a link off the site): the browser's own error page is
  // what the screenshot shows, so say what happened instead.
  const held = !!frame?.url?.startsWith('chrome-error://');
  const ok = !!src && broken !== src && !held;
  const r = frame?.focusRect;
  return (
    <section className="bpanel" aria-label={`${title} browser`}>
      <div className="bpanel-head">{icon}{title}<span className="grow" />{frame && <span className={pf.exact ? 'faint' : 'warn'} style={{ fontWeight: 400, fontSize: 12 }}>step {(frame.step ?? 0) + 1}</span>}</div>
      <div className="bpanel-url"><Globe size={12} aria-hidden /><span className="ellipsis" title={frame?.url ? undefined : 'No address: there is no screenshot for this step'}>{held ? 'Held by the test browser' : frame?.url || '—'}</span></div>
      <div className="bpanel-shot">
        {ok ? (
          <>
            <img src={src!} alt={`${title}: ${frame!.caption || `step ${(frame!.step ?? 0) + 1}`}`} onError={() => setBroken(src)}
              onLoad={(e) => setDim({ w: e.currentTarget.naturalWidth, h: e.currentTarget.naturalHeight })} />
            {r && dim && (
              <span className={`focusbox${tone === 'bad' ? ' fail' : ''}`} aria-hidden
                style={{ left: `${(r.x / dim.w) * 100}%`, top: `${(r.y / dim.h) * 100}%`, width: `${(r.width / dim.w) * 100}%`, height: `${(r.height / dim.h) * 100}%` }} />
            )}
            {pf.note && <span className="shot-note" role="note">{pf.note}</span>}
          </>
        ) : held ? (
          <div className="noshot held"><ShieldCheck size={22} aria-hidden /><strong>Held, never sent</strong>
            <span>The test browser stopped this request: form submissions and links off the site never reach the real site.</span></div>
        ) : <div className="noshot">{src ? 'The screenshot file could not be loaded' : pf.placeholder || 'No screenshot for this step'}</div>}
      </div>
      <div className="bpanel-foot">{rows}</div>
      {result && <div className={`bpanel-result ${tone === 'good' ? 'ok' : tone === 'bad' ? 'bad' : ''}`}>{result}</div>}
    </section>
  );
}

function RunBrowsers({ m }: { m: AuditModel }) {
  const runs = m.runs.filter((r) => m.frames.some((f) => f.runId === r.runId));
  const [runId, setRunId] = useState<string | null>(null);
  const [follow, setFollow] = useState(true);
  const [idx, setIdx] = useState(0);
  const run = runs.find((r) => r.runId === runId) || runs[runs.length - 1];
  const frames = m.frames.filter((f) => f.runId === run?.runId);
  const moments = useMemo(() => [...new Set(frames.map((f) => f.step ?? 0))].sort((a, b) => a - b), [frames.length, run?.runId]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { if (follow) setIdx(Math.max(0, moments.length - 1)); }, [moments.length, follow, run?.runId]);
  useEffect(() => { if (follow && runs.length) setRunId(null); }, [runs.length, follow]);
  const step = moments[Math.min(idx, moments.length - 1)] ?? 0;
  const running = isRunning(m);
  const pf = (mode: 'standard' | 'keyboard') => panelFrame(frames, mode, step, { running, agentDone: !!run?.agents[mode]?.status || !!run?.verdict });
  const std = pf('standard');
  const kb = pf('keyboard');
  const finding = m.findings.find((f) => f.id === run?.workflowId);
  const wfName = finding?.name || m.workflows.find((w) => w.id === run?.workflowId)?.name || 'Task';
  const agentRes = (mode: 'standard' | 'keyboard') => {
    const a = run?.agents[mode];
    if (!a?.status) return { text: isRunning(m) && !run?.verdict ? 'Running…' : 'Result not recorded', tone: null as null };
    const ok = a.status === 'completed';
    return { text: ok ? 'Task completed' : `${a.status === 'blocked' ? 'Blocked' : 'Did not complete'}${a.reason ? `: ${short(a.reason, 80)}` : ''}`, tone: ok ? 'good' as const : 'bad' as const };
  };
  const sr = agentRes('standard');
  const kr = agentRes('keyboard');
  const stepLabel = (mode: 'standard' | 'keyboard') => run?.agents[mode]?.steps[step] || finding?.steps[step] || null;
  const noStep = 'The description of this step was not recorded';
  const focused = (p: PanelFrame) => {
    const fl = parseFocusLabel(p.frame?.focusLabel);
    return fl.role ? `${fl.role}${fl.name ? ` “${fl.name}”` : ''}` : null;
  };
  const focusWhy = (p: PanelFrame) => !p.frame ? 'There is no screenshot for this step'
    : p.frame.focusLabel === 'document body' ? 'Nothing had focus: the page itself did' : 'Focus was not recorded with this screenshot';
  const keys = run ? keysForStep(m, run.runId, step) : [];
  const keysWhy = !m.actions.some((a) => a.runId === run?.runId) ? 'Key presses are kept only in the live event log, and none were recorded for this run'
    : 'No key was pressed in this step, or its key presses were not recorded';
  return (
    <>
      <div className="row" style={{ padding: '8px 12px 0', flexWrap: 'wrap' }}>
        <label className="row" style={{ gap: 6, fontSize: 12.5 }}>
          <span className="muted">Task</span>
          <select className="select" style={{ height: 28, width: 'auto', maxWidth: 360, fontSize: 12.5 }} value={run?.runId || ''}
            onChange={(e) => { setRunId(e.target.value); setFollow(false); }}>
            {runs.map((r) => {
              const n = taskName(m, r.workflowId);
              return <option key={r.runId} value={r.runId}>{short(n, 50)} · {attemptLabel(r.attempt)}</option>;
            })}
          </select>
        </label>
        {run?.verdict && <span className={`badge ${run.verdict === 'barrier_confirmed' ? 'danger' : run.verdict === 'no_barrier' ? 'success' : 'plain'}`}>
          {verdictLabel(run.verdict)}</span>}
        <span className="grow" />
        <span className="faint ellipsis" style={{ fontSize: 12, maxWidth: 300 }}>{wfName}</span>
      </div>
      <div className="browsers">
        <FramePanel title="Mouse" icon={<MousePointer2 size={15} aria-hidden />} pf={std} runId={run?.runId} result={sr.text} tone={sr.tone} rows={<>
          <Field k="Step" v={stepLabel('standard')} why={noStep} />
          <Field k="Action" v={std.frame?.caption} why={std.frame ? 'No caption was recorded with this screenshot' : 'There is no screenshot for this step'} />
          <Field k="Focused" v={focused(std)} why={focusWhy(std)} mono />
        </>} />
        <FramePanel title="Keyboard only" icon={<Keyboard size={15} aria-hidden />} pf={kb} runId={run?.runId} result={kr.text} tone={kr.tone} rows={<>
          <Field k="Step" v={stepLabel('keyboard')} why={noStep} />
          <Field k="Keys" v={keys.join(', ')} why={keysWhy} />
          <Field k="Focused" v={focused(kb)} why={focusWhy(kb)} mono />
        </>} />
      </div>
      <div className="stepper">
        <button type="button" className="btn sm icon ghost" aria-label="Previous step" onClick={() => { setFollow(false); setIdx(Math.max(0, idx - 1)); }}><SkipBack size={14} /></button>
        <button type="button" className="btn sm icon ghost" aria-label={follow ? 'Pause following the latest step' : 'Follow the latest step'} aria-pressed={follow} onClick={() => setFollow(!follow)}>
          {follow ? <Pause size={14} /> : <Play size={14} />}
        </button>
        <button type="button" className="btn sm icon ghost" aria-label="Next step" onClick={() => { setFollow(false); setIdx(Math.min(moments.length - 1, idx + 1)); }}><SkipForward size={14} /></button>
        <input type="range" min={0} max={Math.max(0, moments.length - 1)} value={Math.min(idx, Math.max(0, moments.length - 1))} aria-label="Step"
          onChange={(e) => { setFollow(false); setIdx(Number(e.target.value)); }} />
        <span className="faint num" style={{ fontSize: 12 }}>Step {Math.min(idx, moments.length - 1) + 1} of {moments.length}</span>
        {follow && isRunning(m) && <span className="badge accent"><span className="dot pulse" />Following</span>}
      </div>
    </>
  );
}

function CrawlBrowsers({ m, pageId, onPage }: { m: AuditModel; pageId: string | null; onPage: (id: string) => void }) {
  const running = isRunning(m);
  const confirmed = confirmedEdgeIds(m);
  const [edgeId, setEdgeId] = useState<string | null>(null);
  const [follow, setFollow] = useState(true);
  const stateId = pageId || (follow ? m.lastEdge?.source || m.activePage : null) || m.pages[0]?.id || null;
  const page = m.pages.find((p) => p.id === stateId);
  const outs = m.edges.filter((e) => e.source === stateId);
  useEffect(() => { if (follow && !pageId) setEdgeId(null); }, [m.lastEdge?.id, follow, pageId]);
  const edge: EdgeRec | undefined = outs.find((e) => e.id === edgeId) || (follow && !pageId && m.lastEdge?.source === stateId ? m.lastEdge : undefined) || outs.find((e) => e.keyboardOk === false) || outs[outs.length - 1];
  const i = edge ? outs.indexOf(edge) : -1;
  const fix = edge ? Object.values(m.fixes).find((f) => m.findings.find((x) => x.id === f.finding_id)?.edgeId === edge.id) : undefined;
  const r = edge ? edgeReach(m, edge, confirmed) : 'unknown';
  const mouseText = !edge ? '' : !edge.pointerOk ? 'No effect' : edge.kind === 'navigate' ? `Went to ${short(edge.targetUrl || m.pages.find((p) => p.id === edge.target)?.path || 'another page', 50)}` : edge.kind === 'reveal' ? 'Opened new content' : `Changed the page${edge.effectText ? `: “${short(edge.effectText, 40)}”` : ''}`;
  const kbText = !edge ? '' : edge.keyboardOk === true ? `Same result by keyboard${edge.note ? ` (${short(edge.note, 60)})` : ''}` : edge.keyboardOk === false ? `Could not: ${short(edge.note || 'no keyboard route', 90)}` : 'Not checked by keyboard';
  const shot = (name?: string | null) => (name ? shotUrl(m.id, name) : null);
  // Why a row or a screenshot is empty: said, never left blank.
  const noControl = !page ? (running ? 'No page has been opened yet' : 'No page was reached')
    : running ? 'No control on this page has been tried yet' : 'No control on this page did anything when clicked or hovered';
  const noShot = !page ? (running ? 'Waiting for the first page to open' : 'No page was reached')
    : !page.shot ? 'This page was not captured: no screenshot was taken of it' : null;
  const unloadable = 'The screenshot for this page could not be loaded';
  const proven = !!edge && /\(not probed\)/.test(edge.note || '');
  const keys = !edge ? null : edge.keyboardOk == null ? null : proven ? 'None pressed: a link in the Tab order' : keysInNote(edge.note).join(', ') || null;
  const keysWhy = !edge ? noControl : edge.keyboardOk == null ? 'This control was not checked by keyboard'
    : 'The keys pressed for this control were not recorded. The keyboard browser may use only Tab, Shift+Tab, Enter, Space, the arrow keys and Escape';
  const evidenceWhy = !edge ? noControl : edge.keyboardOk == null ? 'This control was not checked by keyboard' : 'No note was recorded for this control';
  const mouseNote = fix?.shots?.before ? 'Control outlined' : 'Before the click';
  const mouseNoteWhy = fix?.shots?.before ? 'Captured when the fix was written, with the control outlined' : 'The page as the crawl first opened it, before this control was used';
  const kbNote = fix?.shots?.after ? 'With the fix' : 'Same page';
  const kbNoteWhy = fix?.shots?.after ? 'Captured in the test browser with the fix applied' : 'The keyboard check keeps no screenshot of its own: this is the page as the crawl first opened it';
  return (
    <>
      <div className="row" style={{ padding: '8px 12px 0', flexWrap: 'wrap' }}>
        <span className="muted" style={{ fontSize: 12.5 }}>Checking</span>
        <b className="ellipsis" style={{ fontSize: 13, maxWidth: 280 }}>{page?.label || '—'}</b>
        {pageId && <button type="button" className="btn ghost sm" onClick={() => { onPage(null as unknown as string); setFollow(true); }}>Follow the audit</button>}
        <span className="grow" />
        {edge && <span className={`badge ${REACH[r].cls}`}>{REACH[r].icon}{REACH[r].label}</span>}
      </div>
      <div className="browsers">
        <section className="bpanel" aria-label="Mouse browser">
          <div className="bpanel-head"><MousePointer2 size={15} aria-hidden />Mouse<span className="grow" />{page?.shot && <span className="faint" style={{ fontWeight: 400, fontSize: 12 }} title={mouseNoteWhy}>{mouseNote}</span>}</div>
          <div className="bpanel-url"><Globe size={12} aria-hidden /><span className="ellipsis">{page?.url || '—'}</span></div>
          <div className="bpanel-shot">{noShot ? <div className="noshot">{noShot}</div>
            : <Shot src={shot(fix?.shots?.before || page!.shot)} alt={`The page ${page!.label}${fix?.shots?.before ? ', with the control outlined' : ''}`} fallback={<div className="noshot">{unloadable}</div>} />}</div>
          <div className="bpanel-foot">
            <Field k="Control" v={edge ? `${edge.how === 'hover' ? 'Hover' : 'Click'} “${short(edge.label, 50)}”` : null} why={noControl} />
            <Field k="Role" v={edge?.role} why={edge ? 'No role or tag was recorded for this control' : noControl} mono />
          </div>
          {edge && <div className={`bpanel-result ${edge.pointerOk ? 'ok' : 'bad'}`}>{edge.pointerOk ? <CircleCheck size={15} aria-hidden /> : <CircleX size={15} aria-hidden />}{mouseText}</div>}
        </section>
        <section className="bpanel" aria-label="Keyboard browser">
          <div className="bpanel-head"><Keyboard size={15} aria-hidden />Keyboard only<span className="grow" />{(fix?.shots?.after || page?.shot) && <span className="faint" style={{ fontWeight: 400, fontSize: 12 }} title={kbNoteWhy}>{kbNote}</span>}</div>
          <div className="bpanel-url"><Globe size={12} aria-hidden /><span className="ellipsis">{page?.url || '—'}</span></div>
          <div className="bpanel-shot">{fix?.shots?.after
            ? <Shot src={shot(fix.shots.after)} alt="With the fix applied, the control holds keyboard focus" fallback={<div className="noshot">The screenshot with the fix applied could not be loaded</div>} />
            : noShot ? <div className="noshot">{noShot}</div>
            : <Shot src={shot(page!.shot)} alt={`The page ${page!.label}, as the crawl first opened it (the keyboard check keeps no screenshot of its own)`} fallback={<div className="noshot">{unloadable}</div>} />}</div>
          <div className="bpanel-foot">
            <Field k="Keys" v={keys} why={keysWhy} />
            <Field k="Evidence" v={edge?.note} why={evidenceWhy} />
          </div>
          {edge && <div className={`bpanel-result ${edge.keyboardOk ? 'ok' : edge.keyboardOk === false ? 'bad' : ''}`}>{edge.keyboardOk ? <CircleCheck size={15} aria-hidden /> : edge.keyboardOk === false ? <CircleX size={15} aria-hidden /> : <CircleHelp size={15} aria-hidden />}{kbText}</div>}
        </section>
      </div>
      <div className="stepper">
        <button type="button" className="btn sm icon ghost" aria-label="Previous control" disabled={i <= 0} onClick={() => { setFollow(false); setEdgeId(outs[i - 1]?.id ?? null); }}><SkipBack size={14} /></button>
        <button type="button" className="btn sm icon ghost" aria-pressed={follow} aria-label={follow ? 'Pause following the audit' : 'Follow the audit'} onClick={() => setFollow(!follow)}>{follow ? <Pause size={14} /> : <Play size={14} />}</button>
        <button type="button" className="btn sm icon ghost" aria-label="Next control" disabled={i < 0 || i >= outs.length - 1} onClick={() => { setFollow(false); setEdgeId(outs[i + 1]?.id ?? null); }}><SkipForward size={14} /></button>
        <input type="range" min={0} max={Math.max(0, outs.length - 1)} value={Math.max(0, i)} aria-label="Control on this page" disabled={!outs.length}
          onChange={(e) => { setFollow(false); setEdgeId(outs[Number(e.target.value)]?.id ?? null); }} />
        <span className="faint num" style={{ fontSize: 12 }}>Control {i + 1} of {outs.length}</span>
        {follow && running && <span className="badge accent"><span className="dot pulse" />Following</span>}
      </div>
    </>
  );
}

// ------------------------------------------------------------------------------------------------ timeline

function Timeline({ m }: { m: AuditModel }) {
  const [filter, setFilter] = useState<'all' | 'barrier' | 'page' | 'ai'>('all');
  const items = m.timeline.filter((t) => filter === 'all' || t.kind === filter);
  const t0 = m.createdAt;
  const open = (t: TimelineItem) => {
    if (t.ref?.finding) navigate(`/audits/${m.id}/findings?f=${encodeURIComponent(t.ref.finding)}`);
  };
  return (
    <div className="ws-pane">
      <div className="ws-pane-head" style={{ justifyContent: 'space-between' }}>
        <span>Investigation</span>
        <Segmented label="Timeline filter" value={filter} onChange={setFilter} options={[
          { value: 'all', label: 'All' }, { value: 'barrier', label: 'Barriers' }, { value: 'page', label: 'Pages' }, { value: 'ai', label: 'AI' },
        ]} />
      </div>
      <div className="ws-scroll" tabIndex={0} role="region" aria-label="Investigation timeline">
        {items.length === 0 ? <p className="muted" style={{ padding: 12, fontSize: 12.5 }}>{isRunning(m) ? 'Events appear here as the audit runs.' : m.recorded ? 'Nothing of this kind.' : 'This audit ran before event logs were kept: see the Summary and Findings tabs.'}</p> : (
          <ol className="timeline">
            {[...items].reverse().slice(0, 400).map((t, k) => (
              <li key={`${t.at}-${k}`} className={t.tone} onClick={() => open(t)} style={{ cursor: t.ref?.finding ? 'pointer' : undefined }}>
                <time>{clock(t.at - t0)}</time>
                <span className="ic" aria-hidden>{TL_ICON[t.icon] || <ChevronsRight size={14} />}</span>
                <span className="tx">{t.ref?.finding ? <a href={`#/audits/${m.id}/findings?f=${encodeURIComponent(t.ref.finding)}`} style={{ textDecoration: 'none' }}>{t.text}</a> : t.text}
                  {t.sub && <div className="sub">{t.sub}</div>}</span>
              </li>
            ))}
          </ol>
        )}
      </div>
    </div>
  );
}

// ------------------------------------------------------------------------------------------------ drawer

export function Drawer({ m, open, setOpen }: { m: AuditModel; open: boolean; setOpen: (v: boolean) => void }) {
  const [tab, setTab] = useState<'actions' | 'focus' | 'llm' | 'errors' | 'raw'>('actions');
  useEffect(() => {
    const on = (e: KeyboardEvent) => {
      if (e.key === '\\' && !(e.target as HTMLElement)?.closest('input, textarea, select')) { e.preventDefault(); setOpen(!open); }
    };
    window.addEventListener('keydown', on);
    return () => window.removeEventListener('keydown', on);
  }, [open, setOpen]);
  return (
    <section className="drawer" aria-label="Technical inspector" style={{ height: open ? 280 : 34 }}>
      <div className="drawer-bar">
        <button type="button" className="btn ghost sm" aria-expanded={open} onClick={() => setOpen(!open)} aria-keyshortcuts="\">
          {open ? <PanelBottomClose size={14} aria-hidden /> : <PanelBottomOpen size={14} aria-hidden />}Inspector <kbd>\</kbd>
        </button>
        {open && <LogTabs tab={tab} setTab={setTab} m={m} />}
        <span className="grow" />
        <span className="faint" style={{ fontSize: 12 }}>{m.events.length} events · {m.llmCalls.length} model calls · {m.errors.length} {m.errors.length === 1 ? 'error' : 'errors'}</span>
      </div>
      {open && <div className="drawer-body" tabIndex={0} role="region" aria-label="Inspector entries"><LogBody m={m} tab={tab} /></div>}
    </section>
  );
}

export function LogTabs({ tab, setTab, m }: { tab: string; setTab: (t: any) => void; m: AuditModel }) {
  return (
    <Segmented label="Inspector tab" value={tab} onChange={setTab} options={[
      { value: 'actions', label: `Actions ${m.actions.length || ''}` }, { value: 'focus', label: 'Focus history' },
      { value: 'llm', label: `Model calls ${m.llmCalls.length || ''}` }, { value: 'errors', label: `Errors ${m.errors.length || ''}` }, { value: 'raw', label: 'Raw events' },
    ]} />
  );
}

export function LogBody({ m, tab }: { m: AuditModel; tab: string }) {
  const t0 = m.createdAt;
  if (tab === 'actions') {
    if (!m.actions.length) return <pre className="muted">{m.depth === 'quick' ? 'Quick audits drive the browser through the keyboard graph probes; per-key agent actions are recorded in Standard and Deep audits.' : 'No agent actions yet.'}</pre>;
    return (
      <table className="t"><thead><tr><th>Time</th><th>Agent</th><th>Action</th><th>Focus after</th></tr></thead>
        <tbody>{m.actions.slice(-500).map((a, i) => (
          <tr key={i}><td>{clock(a.at - t0)}</td><td>{agentLabel(a.mode)}</td><td className="ellipsis" style={{ maxWidth: 420 }} title={JSON.stringify(a.action)}>{actionText(a.action)}</td><td className="ellipsis" style={{ maxWidth: 260 }}>{a.focusLabel || a.focus || ''}</td></tr>
        ))}</tbody></table>
    );
  }
  if (tab === 'focus') {
    const kb = m.actions.filter((a) => a.mode === 'keyboard' && (a.focusLabel || a.focus));
    if (!kb.length) {
      const notes = m.edges.filter((e) => e.keyboardOk != null && e.note).slice(-200);
      if (!notes.length) return <pre className="muted">No keyboard focus recorded yet.</pre>;
      return (
        <table className="t"><thead><tr><th>Control</th><th>Keyboard result</th><th>Evidence</th></tr></thead>
          <tbody>{notes.map((e) => <tr key={e.id}><td className="ellipsis" style={{ maxWidth: 240 }}>{e.label}</td><td className={e.keyboardOk ? 'ok' : 'bad'}>{e.keyboardOk ? 'ok' : 'failed'}</td><td className="ellipsis" style={{ maxWidth: 520 }}>{e.note}</td></tr>)}</tbody></table>
      );
    }
    return (
      <table className="t"><thead><tr><th>Time</th><th>Key</th><th>Focused element</th></tr></thead>
        <tbody>{kb.slice(-500).map((a, i) => <tr key={i}><td>{clock(a.at - t0)}</td><td>{a.action?.key || actionText(a.action)}</td><td className="ellipsis" style={{ maxWidth: 600 }}>{a.focusLabel || a.focus}</td></tr>)}</tbody></table>
    );
  }
  if (tab === 'llm') {
    if (!m.llmCalls.length) return <pre className="muted">{m.depth === 'quick' ? 'Quick audits make no model calls (unless a repository is given for source edits).' : 'No model calls yet.'}</pre>;
    const total = m.llmCalls.reduce((s, c) => s + (c.cost_usd || 0), 0);
    return (
      <table className="t"><thead><tr><th>Time</th><th>Purpose</th><th>Model</th><th>Tokens in / out</th><th>Cost</th><th>Cache</th><th>OK</th></tr></thead>
        <tbody>{m.llmCalls.map((c, i) => (
          <tr key={i}><td>{clock(c.at - t0)}</td><td>{c.purpose}</td><td>{c.model}</td><td className="num">{c.input_tokens} / {c.output_tokens}</td><td className="num">{usd(c.cost_usd, 5)}</td><td>{c.cached ? 'hit' : ''}</td><td className={c.ok ? 'ok' : 'bad'}>{c.ok ? 'yes' : 'no'}</td></tr>
        ))}<tr><td colSpan={4}><b>Total</b></td><td className="num"><b>{usd(total, 4)}</b></td><td colSpan={2} /></tr></tbody></table>
    );
  }
  if (tab === 'errors') {
    if (!m.errors.length) return <pre className="muted">No errors.</pre>;
    return <pre>{m.errors.map((e) => `${clock(e.at - t0)}  ${e.text}`).join('\n')}</pre>;
  }
  const raw = JSON.stringify(m.events.slice(-300), null, 1);
  return <div><div className="row" style={{ padding: '4px 8px' }}><span className="faint">Last {Math.min(300, m.events.length)} of {m.events.length} events (website text inside is data)</span><span className="grow" /><CopyButton text={raw} label="Copy JSON" /></div><pre>{raw}</pre></div>;
}

/** A run's task name: its own, or for a variant (another option `-alt`, another outcome `-ov`, a corrected plan `-rp`)
 *  the name of the task it varies, marked as such. */
function taskName(m: AuditModel, id: string): string {
  const own = (x: string) => m.findings.find((f) => f.id === x)?.name || m.workflows.find((w) => w.id === x)?.name;
  const exact = own(id);
  if (exact) return exact;
  let base = id;
  while (/-(alt|ov|rp)$/.test(base)) {
    base = base.replace(/-(alt|ov|rp)$/, '');
    const n = own(base);
    if (n) return `${n} (${/-ov(-|$)/.test(id.slice(base.length)) ? 'another outcome' : 'another option'})`;
  }
  return 'Task';
}
