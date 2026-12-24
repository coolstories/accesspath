/**
 * One model of an audit for every view, built from the stored record and the live (or recorded) event stream.
 * Nothing here invents data: each field comes from the record's result or from an event the backend emitted.
 */
import type { AuditRecord, RawEvent } from './api';
import { pageTitle, pathOf, plainReason, short } from './format';

export type Reach = 'reachable' | 'barrier' | 'suspected' | 'unknown' | 'checking';

export interface PageRec {
  id: string;
  url: string;
  path: string;
  title: string;
  label: string;
  parent: string | null;
  depth: number;
  kind: 'page' | 'view';
  how?: string | null;
  reveal?: string | null;
  shot: string | null;
  controls: number;
  tabStops?: number;
  born: number;
}

export interface EdgeRec {
  id: string;
  source: string;
  target: string | null;
  targetUrl?: string | null;
  kind: 'navigate' | 'reveal' | 'effect';
  how: 'click' | 'hover';
  fp: string;
  label: string;
  role: string;
  pointerOk: boolean;
  keyboardReachable: boolean | null;
  keyboardOk: boolean | null;
  note: string;
  effectText?: string | null;
  t: number;
  /** Set when the crawl's first keyboard try failed but the re-test from a fresh page passed: keyboardOk is then true. */
  firstTryFailed?: boolean;
}

export type FindingStatus = 'confirmed' | 'potential' | 'inconclusive' | 'dependent' | 'agent_failure' | 'site_error' | 'resolved' | 'passed';
export type Severity = 'critical' | 'serious' | 'moderate';

export interface FixRec {
  finding_id: string;
  name: string;
  title: string;
  why: string;
  before: string;
  after: string;
  lang: string;
  verified: boolean;
  note?: string;
  selector?: string | null;
  state?: string;
  dom?: string;
  shots?: { before?: string | null; after?: string | null };
  spec?: any;
  element?: { tag?: string; id?: string; classes?: string[]; text?: string };
  source?: {
    locations?: { file: string; line: number; score: number }[];
    file?: string;
    diff?: string;
    explanation?: string;
    status?: string;
    note?: string;
  };
}

export interface FindingRec {
  id: string;
  name: string;
  title: string;
  state: string;
  status: FindingStatus;
  verdict: string;
  confirmed: boolean;
  reason: string;
  how?: string;
  kind?: string;
  edgeId?: string;
  anchor: string;
  severity: Severity;
  severityFrom: 'engine' | 'rule';
  wcag: string[];
  isTask: boolean; // an AI-planned task (deep) rather than one control's keyboard check
  runId?: string;
  goal?: string;
  steps: string[];
  failedStep?: number | null;
  standardCompleted?: boolean;
  keyboardCompleted?: boolean;
  alternative?: any;
  repair?: any;
  sourceRepair?: any;
  regressionTest?: { filename: string; code: string } | null;
  raw: any;
}

export interface FrameRec {
  runId: string;
  workflowId?: string;
  attempt?: string;
  mode: 'standard' | 'keyboard';
  t: number;
  step: number | null;
  file: string;
  caption: string;
  focusRect?: { x: number; y: number; width: number; height: number } | null;
  focusLabel?: string | null;
  url: string;
  at: number;
}

export interface RunRec {
  runId: string;
  workflowId: string;
  attempt: string;
  at: number;
  verdict?: string;
  reason?: string;
  agents: Record<string, { status?: string; reason?: string; steps: string[] }>;
}

export interface TimelineItem {
  at: number;
  icon: string;
  text: string;
  sub?: string;
  tone?: 'good' | 'bad' | 'warn' | 'ai';
  kind: 'page' | 'barrier' | 'ai' | 'other';
  ref?: { page?: string; finding?: string; run?: string };
}

export interface LlmCallRec {
  at: number;
  purpose: string;
  model: string;
  input_tokens: number;
  output_tokens: number;
  cost_usd: number;
  cached: boolean;
  ok: boolean;
}

export interface ActionRec {
  at: number;
  runId?: string;
  mode: string;
  seq: number;
  action: any;
  focus?: string | null;
  focusLabel?: string | null;
  /** The task step the action belongs to (0-based), when the engine recorded it. */
  step?: number | null;
}

export interface AuditModel {
  id: string;
  record: AuditRecord | null;
  status: string;
  phase: string;
  error: string | null;
  depth: 'quick' | 'standard' | 'deep';
  provider: string;
  startUrl: string;
  createdAt: number;
  finishedAt: number | null;
  pages: PageRec[];
  edges: EdgeRec[];
  findings: FindingRec[];
  fixes: Record<string, FixRec>;
  workflows: { id?: string; name: string; state?: string }[];
  workflowCount: number | null;
  runs: RunRec[];
  frames: FrameRec[];
  timeline: TimelineItem[];
  llmCalls: LlmCallRec[];
  actions: ActionRec[];
  errors: { at: number; text: string }[];
  events: RawEvent[];
  cost: number;
  costLimit: number | null;
  model: string | null;
  handoff: { status: string; url: string; reason: string; note?: string } | null;
  summary: Record<string, any> | null;
  coverage: Record<string, any> | null;
  impact: Record<string, any> | null;
  stats: Record<string, any> | null;
  repo: Record<string, any> | null;
  lastEdge: EdgeRec | null;
  activePage: string | null;
  recorded: boolean;
  /** While a recorded run plays back: the moment of the recording shown (ms since epoch). */
  replayAt?: number | null;
  version: number;
}

export function emptyModel(id: string): AuditModel {
  return {
    id, record: null, status: 'queued', phase: 'queued', error: null, depth: 'deep', provider: 'local', startUrl: '',
    createdAt: 0, finishedAt: null, pages: [], edges: [], findings: [], fixes: {}, workflows: [], workflowCount: null, runs: [],
    frames: [], timeline: [], llmCalls: [], actions: [], errors: [], events: [], cost: 0, costLimit: null, model: null,
    handoff: null, summary: null, coverage: null, impact: null, stats: null, repo: null, lastEdge: null, activePage: null,
    recorded: false, version: 0,
  };
}

// ------------------------------------------------------------------------------------------------ helpers

function viewLabel(reveal: string | null | undefined, how: string | null | undefined): string {
  const r = short(reveal || '', 36);
  return how === 'hover' ? `Shown on hover of “${r}”` : `Opened by “${r}”`;
}

function addPage(m: AuditModel, d: any, at: number): void {
  if (m.pages.some((p) => p.id === d.id)) return;
  const isView = !!(d.reveal ?? d.reveal_label ?? d.reveal_fp);
  const reveal = d.reveal ?? d.reveal_label ?? null;
  const how = d.how ?? d.reveal_how ?? null;
  m.pages.push({
    id: d.id, url: d.url, path: d.path || pathOf(d.url), title: d.title || '',
    label: isView ? viewLabel(reveal, how) : pageTitle(d.title || '', d.url),
    parent: d.parent ?? null, depth: d.depth ?? 0, kind: isView ? 'view' : 'page', how, reveal,
    shot: d.shot === undefined ? `${d.id}.jpg` : d.shot, // states recorded before shots existed fail to load and are hidden
    controls: typeof d.controls === 'number' ? d.controls : Array.isArray(d.controls) ? d.controls.length : 0,
    tabStops: d.tab_stops, born: at,
  });
}

function addEdge(m: AuditModel, e: any, at: number): EdgeRec | null {
  if (!e?.id || !e.source) return null;
  const rec: EdgeRec = {
    id: e.id, source: e.source, target: e.target ?? null, targetUrl: e.target_url, kind: e.kind, how: e.how || 'click',
    fp: e.control_fp, label: e.label || e.role || 'control', role: e.role || '', pointerOk: e.pointer_ok !== false,
    keyboardReachable: e.keyboard_reachable ?? null, keyboardOk: e.keyboard_ok ?? null, note: e.note || '',
    effectText: e.effect_text, t: at,
  };
  const i = m.edges.findIndex((x) => x.id === rec.id);
  if (i >= 0) m.edges[i] = rec;
  else m.edges.push(rec);
  const f = m.findings.find((x) => x.edgeId === rec.id);
  if (f) settleEdge(m, f);
  return rec;
}

/** A re-test verdict outranks the crawl's first observation: a control whose first keyboard try failed but whose
 *  re-test from a fresh page passed counts as working by keyboard (and says so). Other verdicts leave it as observed. */
function settleEdge(m: AuditModel, f: FindingRec): void {
  if (!f.edgeId || f.status !== 'passed') return;
  const e = m.edges.find((x) => x.id === f.edgeId);
  if (!e || e.keyboardOk !== false) return;
  e.keyboardOk = true;
  e.firstTryFailed = true;
  e.note = `Worked by keyboard when re-tested from a fresh page; the first try during the crawl failed${e.note ? ` (${e.note})` : ''}`;
}

const WCAG_BY_HOW: Record<string, string[]> = { hover: ['2.1.1', '1.4.13'], click: ['2.1.1'] };

function severityFor(r: any, isTask: boolean): { severity: Severity; from: 'engine' | 'rule' } {
  const eng = (r.findings || []).map((f: any) => f.severity).find(Boolean);
  if (eng === 'critical' || eng === 'serious' || eng === 'moderate') return { severity: eng, from: 'engine' };
  const k = r.kfg || {};
  if (k.how === 'hover' && k.kind === 'effect') return { severity: 'moderate', from: 'rule' };
  const hasAlt = !!(r.alternative && r.alternative.keyboard_completed);
  if (isTask) return { severity: hasAlt ? 'serious' : 'critical', from: 'rule' };
  if (k.kind === 'navigate' || k.kind === 'reveal') return { severity: hasAlt ? 'serious' : 'critical', from: 'rule' };
  return { severity: 'serious', from: 'rule' };
}

export function findingStatus(r: any): FindingStatus {
  const v = r.verdict;
  const repairOk = r.repair?.verified && (r.repair?.attempts || []).some((a: any) => a.comparison?.verified_fix);
  if (r.confirmed && repairOk && r.source_repair?.verified) return 'resolved';
  if (r.confirmed) return 'confirmed';
  if (v === 'no_barrier') return 'passed';
  if (v === 'app_failure') return 'site_error';
  if (v === 'dependent') return 'dependent';
  if (v === 'timeout' || v === 'cancelled' || v === 'unverified') return 'agent_failure';
  if (v === 'barrier_confirmed' || v === 'barrier_unconfirmed' || v === 'barrier_suspected') return 'potential';
  return 'inconclusive';
}

function humanTitle(r: any): string {
  const name: string = r.workflow?.name || '';
  const k = r.kfg || {};
  const m = name.match(/'(.+)'/);
  const control = m ? m[1] : name;
  if (!k.how) return name;
  if (k.how === 'hover') return `“${short(control, 48)}” shows content only on mouse hover`;
  if (k.kind === 'navigate') return `“${short(control, 48)}” goes to a page only with a mouse`;
  if (k.kind === 'reveal') return `“${short(control, 48)}” opens content only with a mouse`;
  return `“${short(control, 48)}” works only with a mouse`;
}

function addFinding(m: AuditModel, r: any): FindingRec | null {
  if (!r?.workflow) return null;
  const k = r.kfg || {};
  const isTask = !k.how;
  const sev = severityFor(r, isTask);
  const f: FindingRec = {
    id: r.workflow.id, name: r.workflow.name, title: humanTitle(r), state: r.workflow.state, status: findingStatus(r),
    verdict: r.verdict, confirmed: !!r.confirmed, reason: plainReason(r.verdict_reason), how: k.how, kind: k.kind, edgeId: k.edge,
    anchor: r.workflow.steps?.[0]?.anchor || '', severity: sev.severity, severityFrom: sev.from,
    wcag: Array.from(new Set<string>([...(r.findings || []).flatMap((x: any) => x.wcag || []), ...(isTask ? [] : WCAG_BY_HOW[k.how] || [])])),
    isTask, runId: r.run_id, goal: r.workflow.goal,
    steps: (r.workflow.steps || []).map((s: any) => s.label || s.description || [s.action, s.target || s.anchor, s.value].filter(Boolean).join(' ')),
    failedStep: r.failed_step, standardCompleted: r.standard_completed, keyboardCompleted: r.keyboard_completed,
    alternative: r.alternative, repair: r.repair, sourceRepair: r.source_repair, regressionTest: r.regression_test || null, raw: r,
  };
  const i = m.findings.findIndex((x) => x.id === f.id);
  if (i >= 0) m.findings[i] = f;
  else m.findings.push(f);
  settleEdge(m, f);
  return f;
}

function tl(m: AuditModel, item: TimelineItem): void {
  m.timeline.push(item);
  if (m.timeline.length > 1500) m.timeline.splice(0, m.timeline.length - 1500);
}

/** Every phase the engine emits (explore/pipeline.py `_phase`), plus the initial `queued`: a short label for the
 *  audit header and a sentence for the timeline. Engine names never reach the screen (see phaseLabel). */
export const PHASES: Record<string, { label: string; text: string }> = {
  queued: { label: 'Waiting to start', text: 'Waiting for the audit to start' },
  crawl: { label: 'Mapping the site', text: 'Mapping the site with a mouse and with a keyboard' },
  discover: { label: 'Finding tasks', text: 'Asking the AI which tasks people come here to do' },
  perceive: { label: 'Naming controls', text: 'The AI names controls that have no text label, from screenshots of the page' },
  rehearse: { label: 'Learning tasks', text: 'The AI performs each task once to learn its steps' },
  test: { label: 'Testing tasks', text: 'Running each task twice: mouse agent and keyboard-only agent' },
  'graph verdicts': { label: 'Re-checking controls', text: 'Reproducing every keyboard failure from scratch' },
  alternatives: { label: 'Looking for other routes', text: 'Searching for another keyboard route to the same outcome' },
  impact: { label: 'Working out impact', text: 'Working out what each barrier takes away' },
  repair: { label: 'Trying repairs', text: 'Applying candidate repairs and re-running the tasks' },
  fixes: { label: 'Writing fixes', text: 'Writing a fix for each barrier and checking it in the browser' },
  done: { label: 'Finishing', text: 'Putting the report together' },
};

/** Plain-language label for an engine phase. An unknown (newer) phase shows a neutral word, never its engine name. */
export function phaseLabel(p: string | null | undefined): string {
  return (p && PHASES[p]?.label) || 'Working';
}

/** Timeline sentence for an engine phase, or null when the phase is unknown or needs no timeline line. */
export function phaseText(p: string | null | undefined): string | null {
  if (!p || p === 'queued' || p === 'done') return null;
  return PHASES[p]?.text ?? null;
}

// ------------------------------------------------------------------------------------------------ events

export function applyEvent(m: AuditModel, ev: RawEvent): void {
  const at = (ev.t || Date.now() / 1000) * 1000;
  const d = ev.data || {};
  m.events.push(ev);
  if (m.events.length > 4000) m.events.splice(0, m.events.length - 4000);
  switch (ev.kind) {
    case 'status':
      m.status = d.status;
      if (d.error) {
        m.error = d.error;
        m.errors.push({ at, text: d.error });
      }
      if (d.summary) m.summary = d.summary;
      if (d.status === 'finished') tl(m, { at, icon: 'done', text: 'Audit finished', tone: 'good', kind: 'other' });
      if (d.status === 'error') tl(m, { at, icon: 'error', text: `Stopped by an error: ${short(d.error || '', 100)}`, tone: 'bad', kind: 'other' });
      if (d.status === 'cancelled') tl(m, { at, icon: 'stop', text: 'Audit stopped', tone: 'warn', kind: 'other' });
      break;
    case 'phase':
      m.phase = d.phase;
      if (phaseText(d.phase)) tl(m, { at, icon: 'phase', text: phaseText(d.phase)!, kind: 'other' });
      break;
    case 'crawl_state': {
      addPage(m, d, at);
      const p = m.pages.find((x) => x.id === d.id)!;
      m.activePage = d.id;
      tl(m, p.kind === 'view'
        ? { at, icon: 'view', text: `Found a new view: ${p.label}`, sub: p.path, kind: 'page', ref: { page: p.id } }
        : { at, icon: 'page', text: `Discovered page “${short(p.label, 50)}”`, sub: p.path, kind: 'page', ref: { page: p.id } });
      break;
    }
    case 'crawl_edge': {
      const e = addEdge(m, d, at);
      if (!e) break;
      m.lastEdge = e;
      m.activePage = e.source;
      if (e.keyboardOk === false) {
        tl(m, { at, icon: 'kbfail', text: `Keyboard could not use “${short(e.label, 40)}”`, sub: short(e.note, 110) || 'a mouse could', tone: 'warn', kind: 'barrier', ref: { page: e.source } });
      }
      break;
    }
    case 'workflows':
      m.workflowCount = d.count;
      m.workflows = (d.names || []).map((n: string) => ({ name: n }));
      tl(m, { at, icon: 'ai', text: `AI identified ${d.count} task${d.count === 1 ? '' : 's'} to test`, sub: (d.names || []).slice(0, 4).join(' · '), tone: 'ai', kind: 'ai' });
      break;
    case 'workflow_run': {
      if (!m.runs.some((r) => r.runId === d.run_id)) m.runs.push({ runId: d.run_id, workflowId: d.workflow_id, attempt: d.kind, at, agents: {} });
      const wfName = m.workflows.find((w) => w.id === d.workflow_id)?.name;
      tl(m, { at, icon: 'run', text: `${d.kind === 'initial' ? 'Testing' : d.kind === 'repeat' ? 'Reproducing' : d.kind === 'repair' ? 'Re-testing with a repair:' : 'Running'} ${wfName ? `“${short(wfName, 50)}”` : 'a task'} with both agents`, kind: 'other', ref: { run: d.run_id } });
      break;
    }
    case 'agent_started':
    case 'step_started':
    case 'agent_finished':
    case 'run_finished':
    case 'run_started': {
      const run = m.runs.find((r) => r.runId === d.run_id);
      if (!run) break;
      const a = (run.agents[d.mode] ||= { steps: [] });
      if (ev.kind === 'step_started') {
        // Stored by step index so a step's description lines up with its screenshots.
        if (typeof d.index === 'number' && d.index >= 0 && d.index < 500) a.steps[d.index] = d.label;
        else a.steps.push(d.label);
      }
      if (ev.kind === 'agent_finished') {
        a.status = d.status;
        a.reason = d.reason;
      }
      if (ev.kind === 'run_finished') {
        run.verdict = d.verdict;
        run.reason = d.reason;
      }
      break;
    }
    case 'frame':
      if (d.run_id && d.file) {
        m.frames.push({ runId: d.run_id, workflowId: d.workflow_id, attempt: d.attempt, mode: d.mode, t: d.t, step: d.step_index ?? null,
                        file: d.file, caption: d.caption || '', focusRect: d.focus_rect, focusLabel: d.focus_label, url: d.url || '', at });
      }
      break;
    case 'action':
      m.actions.push({ at, runId: d.run_id, mode: d.mode, seq: d.seq, action: d.action, focus: d.focus, focusLabel: d.focus_label, step: d.step_index ?? null });
      if (m.actions.length > 3000) m.actions.splice(0, m.actions.length - 3000);
      break;
    case 'workflow_result': {
      const f = addFinding(m, d);
      if (!f) break;
      if (!m.workflows.some((w) => w.id === f.id) && f.isTask) {
        const w = m.workflows.find((x) => !x.id && x.name === f.name);
        if (w) w.id = f.id;
        else m.workflows.push({ id: f.id, name: f.name, state: f.state });
      }
      if (f.status === 'confirmed') tl(m, { at, icon: 'barrier', text: `Barrier confirmed: ${f.title}`, sub: 'Failed again when reproduced from scratch', tone: 'bad', kind: 'barrier', ref: { finding: f.id } });
      else if (f.status === 'passed' && f.isTask) tl(m, { at, icon: 'pass', text: `Both agents completed “${short(f.name, 50)}”`, tone: 'good', kind: 'other', ref: { finding: f.id } });
      else if (f.status === 'potential') tl(m, { at, icon: 'kbfail', text: `Not reproduced: ${f.title}`, sub: 'Counted as a potential barrier only', tone: 'warn', kind: 'barrier', ref: { finding: f.id } });
      else if (f.status === 'inconclusive') tl(m, { at, icon: 'unknown', text: `Inconclusive: ${short(f.name, 60)}`, sub: short(f.reason, 110), kind: 'other', ref: { finding: f.id } });
      if (f.alternative?.keyboard_completed) tl(m, { at, icon: 'alt', text: `Found another keyboard route for “${short(f.name, 40)}”`, tone: 'good', kind: 'barrier', ref: { finding: f.id } });
      break;
    }
    case 'fix':
      m.fixes[d.finding_id] = d;
      tl(m, { at, icon: d.verified ? 'fixok' : 'fix', text: d.verified ? `Fix verified in the browser: ${short(d.name, 50)}` : `Fix written, not verified: ${short(d.name, 50)}`,
              sub: d.title, tone: d.verified ? 'good' : undefined, kind: 'barrier', ref: { finding: d.finding_id } });
      break;
    case 'repair': {
      const f = m.findings.find((x) => x.id === d.workflow_id);
      if (f) f.repair = d.repair;
      tl(m, { at, icon: d.repair?.verified ? 'fixok' : 'fix', text: d.repair?.verified ? 'Repair verified: the task now completes by keyboard' : 'Repair attempt did not resolve the barrier',
              tone: d.repair?.verified ? 'good' : 'warn', kind: 'barrier', ref: { finding: d.workflow_id } });
      break;
    }
    case 'source_repair':
      tl(m, { at, icon: d.verified ? 'fixok' : 'fix', text: d.verified ? 'Source patch verified on a copy of the site' : 'Source patch not verified', tone: d.verified ? 'good' : 'warn', kind: 'barrier', ref: { finding: d.workflow_id } });
      break;
    case 'llm_call':
      m.llmCalls.push({ at, purpose: d.purpose, model: d.model, input_tokens: d.input_tokens, output_tokens: d.output_tokens, cost_usd: d.cost_usd, cached: !!d.cached, ok: d.ok !== false });
      if (d.model) m.model = d.model;
      if (d.totals?.cost_usd != null) m.cost = d.totals.cost_usd;
      if (d.ok === false) m.errors.push({ at, text: `Model call failed (${d.purpose})` });
      break;
    case 'handoff':
      m.handoff = d;
      if (d.status === 'waiting') tl(m, { at, icon: 'shield', text: 'A bot check blocked the start page: waiting for you to clear it', tone: 'warn', kind: 'other' });
      if (d.status === 'cleared') tl(m, { at, icon: 'shield', text: 'Bot check cleared by you: continuing', tone: 'good', kind: 'other' });
      if (d.status === 'unavailable' || d.status === 'gave_up') tl(m, { at, icon: 'shield', text: d.note || 'The bot check was not cleared', tone: 'bad', kind: 'other' });
      break;
    case 'note':
      if (d.text) tl(m, { at, icon: 'note', text: short(d.text, 140), kind: 'ai', tone: 'ai' });
      break;
    default:
      break;
  }
}

// ------------------------------------------------------------------------------------------------ record

export function applyRecord(m: AuditModel, r: AuditRecord): void {
  m.record = r;
  m.status = r.status;
  m.phase = r.phase || m.phase;
  m.error = r.error;
  m.startUrl = r.start_url;
  m.createdAt = r.created_at * 1000;
  m.finishedAt = r.finished_at ? r.finished_at * 1000 : null;
  const o = r.options || {};
  m.depth = o.depth || (o.mode === 'quick' ? 'quick' : 'deep');
  m.provider = o.provider || 'local';
  m.repo = o.repo || null;
  if (o.max_usd != null) m.costLimit = o.max_usd;
  const res = r.result || {};
  if (res.cost?.cost_usd != null) m.cost = res.cost.cost_usd;
  if (res.cost?.limit_usd != null) m.costLimit = res.cost.limit_usd;
  if (res.summary) m.summary = res.summary;
  if (res.coverage) m.coverage = res.coverage;
  if (res.impact) m.impact = res.impact;
  if (res.graph?.stats) m.stats = res.graph.stats;
  const born = m.createdAt;
  for (const st of res.graph?.states || []) {
    const existing = m.pages.find((p) => p.id === st.id);
    if (existing) {
      existing.parent = st.parent ?? existing.parent;
      existing.tabStops = st.tab_stops;
      existing.controls = (st.controls || []).length || existing.controls;
    } else addPage(m, st, born);
  }
  for (const e of res.graph?.edges || []) if (!m.edges.some((x) => x.id === e.id)) addEdge(m, e, born);
  for (const w of res.workflows || []) addFinding(m, w);
  for (const f of res.fixes || []) m.fixes[f.finding_id] = f;
  if (res.workflows_discovered?.length) {
    m.workflowCount = res.workflows_discovered.length;
    for (const w of res.workflows_discovered) {
      const ex = m.workflows.find((x) => x.id === w.id || (!x.id && x.name === w.name));
      if (ex) Object.assign(ex, { id: w.id, name: w.name, state: w.state });
      else m.workflows.push({ id: w.id, name: w.name, state: w.state });
    }
  }
  if (!m.model) m.model = (res.llm_calls || []).map((c: any) => c.model).find(Boolean) || null;
  if (!m.llmCalls.length && res.llm_calls) {
    m.llmCalls = res.llm_calls.map((c: any) => ({ at: (c.t || r.created_at) * 1000, purpose: c.purpose, model: c.model, input_tokens: c.input_tokens,
                                                 output_tokens: c.output_tokens, cost_usd: c.cost_usd, cached: !!c.cached, ok: c.ok !== false }));
  }
  if (r.error && !m.errors.some((e) => e.text === r.error)) m.errors.push({ at: m.finishedAt || born, text: r.error });
}

// ------------------------------------------------------------------------------------------------ derived

export interface Reachability {
  mouse: Set<string>;
  keyboard: Set<string>;
  start: string | null;
}

/** Which states a mouse and a keyboard reach from the start: breadth-first over the crawl's state-to-state edges. */
export function reachability(pages: PageRec[], edges: EdgeRec[], stats?: Record<string, any> | null, extraOk?: string): Reachability {
  const start = pages[0]?.id ?? null;
  const mouse = new Set<string>();
  const keyboard = new Set<string>();
  if (!start) return { mouse, keyboard, start };
  const out = new Map<string, EdgeRec[]>();
  for (const e of edges) if (e.target) (out.get(e.source) || out.set(e.source, []).get(e.source)!).push(e);
  // A state is a child of the state it was found from: the crawl reached it from there (a mouse could).
  const children = new Map<string, string[]>();
  for (const p of pages) if (p.parent) (children.get(p.parent) || children.set(p.parent, []).get(p.parent)!).push(p.id);
  const walk = (set: Set<string>, ok: (e: EdgeRec) => boolean, useTree: boolean) => {
    const q = [start];
    set.add(start);
    while (q.length) {
      const s = q.shift()!;
      for (const e of out.get(s) || []) {
        if (e.target && !set.has(e.target) && ok(e)) { set.add(e.target); q.push(e.target); }
      }
      if (useTree) for (const c of children.get(s) || []) if (!set.has(c)) { set.add(c); q.push(c); }
    }
  };
  walk(mouse, (e) => e.pointerOk, true);
  const unreachable = new Set<string>(stats?.keyboard_unreachable_states || []);
  // The stored list is the crawl's first observation; recompute when a re-test overturned one of its edges.
  if (stats?.keyboard_unreachable_states && !extraOk && !edges.some((e) => e.firstTryFailed)) {
    for (const p of pages) if (mouse.has(p.id) && !unreachable.has(p.id)) keyboard.add(p.id);
  } else {
    walk(keyboard, (e) => e.keyboardOk !== false || e.id === extraOk, false);
    // Edges not yet checked by keyboard are counted as reaching (they are drawn as unchecked, never as verified).
    for (const p of pages) {
      if (keyboard.has(p.id) || !p.parent || !keyboard.has(p.parent)) continue;
      const via = edges.filter((e) => e.source === p.parent && e.target === p.id);
      if (!via.length || via.some((e) => e.keyboardOk !== false || e.id === extraOk)) keyboard.add(p.id);
    }
  }
  return { mouse, keyboard, start };
}

/** States a fix of this edge would make keyboard-reachable (reachable by mouse, not by keyboard today). */
export function restoredBy(m: AuditModel, edgeId: string): string[] {
  const now = reachability(m.pages, m.edges, null);
  const fixed = reachability(m.pages, m.edges, null, edgeId);
  return [...fixed.keyboard].filter((s) => !now.keyboard.has(s));
}

export function stateReach(m: AuditModel, r: Reachability, id: string): Reach {
  if (!r.mouse.has(id) && !r.keyboard.has(id)) return 'unknown';
  if (r.keyboard.has(id)) return 'reachable';
  const blocked = m.findings.some((f) => f.status === 'confirmed' && f.edgeId && m.edges.find((e) => e.id === f.edgeId)?.target === id);
  return blocked ? 'barrier' : 'suspected';
}

/** Pages and views a mouse reached and the keyboard did not, from the model (re-test verdicts applied). `confirmed`
 *  when a confirmed barrier blocks the page or a page above it; otherwise the keyboard failed once and it was not re-confirmed. */
export function unreachablePages(m: AuditModel, r?: Reachability): { page: PageRec; confirmed: boolean }[] {
  const reach = r || reachability(m.pages, m.edges, m.stats);
  const byId = new Map(m.pages.map((p) => [p.id, p]));
  const out: { page: PageRec; confirmed: boolean }[] = [];
  for (const p of m.pages) {
    if (!reach.mouse.has(p.id) || reach.keyboard.has(p.id)) continue;
    let confirmed = false;
    for (let cur: PageRec | undefined = p, guard = 0; cur && guard < 50 && !confirmed; cur = cur.parent ? byId.get(cur.parent) : undefined, guard++) {
      if (!reach.keyboard.has(cur.id) && stateReach(m, reach, cur.id) === 'barrier') confirmed = true;
    }
    out.push({ page: p, confirmed });
  }
  return out;
}

export function edgeReach(_m: AuditModel, e: EdgeRec, confirmedEdges: Set<string>): Reach {
  if (confirmedEdges.has(e.id)) return 'barrier';
  if (e.keyboardOk === true) return 'reachable';
  if (e.keyboardOk === false) return 'suspected';
  return 'unknown';
}

export function confirmedEdgeIds(m: AuditModel): Set<string> {
  return new Set(m.findings.filter((f) => f.status === 'confirmed' && f.edgeId).map((f) => f.edgeId!));
}

export function isRunning(m: AuditModel): boolean {
  return m.status === 'running' || m.status === 'queued';
}

export const SEVERITY_RULE = 'AccessPath severity: Critical = a task or page cannot be used by keyboard and no verified keyboard alternative exists; '
  + 'Serious = a control cannot be used by keyboard but the page stays usable or an alternative exists; Moderate = information shown only on mouse hover.';

// ------------------------------------------------------------------------------------------------ counts

/** One definition per number shown anywhere in the audit views. Every label on screen comes from here, and every
 *  value from auditCounts(), so the header, the Summary, the Workspace and the tab badges cannot disagree. */
export const COUNT_DEFS = {
  pagesFound: { label: 'Pages · views found', def: 'Pages (separate addresses) and in-page views (menus, dialogs and panels a control opens) the crawl found.' },
  reachedByKeyboard: { label: 'Pages reached by keyboard', def: 'Pages and views a keyboard-only user can get to from the start page, out of those a mouse reached. A control whose keyboard check failed is not followed; one not yet checked is.' },
  interactiveFound: { label: 'Interactive elements found', def: 'Every element on the pages found that a person could click or focus, counted per page, before repeats were set aside.' },
  clickedToExplore: { label: 'Controls clicked to explore', def: 'Interactive elements the crawl clicked or hovered with a mouse to map what they do (the crawl’s own count). Repeats of the same kind of control are sampled, not all clicked.' },
  controlsMapped: { label: 'Controls mapped', def: 'Controls whose mouse effect was recorded: a new page, a new view or a change on the page. Links in the Tab order are mapped from their address without a click.' },
  checkedByKeyboard: { label: 'Controls checked by keyboard', def: 'Controls mapped that have a keyboard result: tried with the keyboard (Tab to it, then a key), or a link in the Tab order, which the browser follows with Enter.' },
  workedByKeyboard: { label: 'Worked by keyboard', def: 'Controls checked by keyboard that gave the same result as the mouse, including those that worked only when re-tested from a fresh page.' },
  tasksIdentified: { label: 'Tasks identified', def: 'Tasks the AI identified as what people come to the site to do.' },
  tasksTested: { label: 'Tasks tested', def: 'Tasks run by a mouse agent and by a keyboard-only agent, each with a result. Extra runs with another option, and checks that a page can be reached, are counted separately.' },
  taskResults: { label: 'Task results', def: 'Rows in the Workflows tab: each task tested, plus extra runs with another option and checks that a page can be reached by keyboard.' },
  results: { label: 'Results', def: 'Every check with a verdict: task results plus individual controls re-checked by keyboard.' },
  findings: { label: 'Findings', def: 'Results that are not a pass: confirmed barriers, failures seen once, and inconclusive or untested items. The Findings tab hides passed results unless you select them.' },
  barriers: { label: 'Confirmed barriers', def: 'Tasks or controls that failed by keyboard and failed again when reproduced from scratch, while a mouse succeeded. Includes barriers whose repair was verified on a copy: the live site still has them.' },
  passed: { label: 'Passed', def: 'Tasks both agents completed, and controls whose keyboard failure during mapping was cleared on a closer check. “Passed” covers the tested steps only, not the whole site.' },
  potential: { label: 'Failed once', def: 'Failed by keyboard once but not when reproduced from scratch. Not counted as barriers.' },
  unresolved: { label: 'Inconclusive or not tested', def: 'Behind another barrier (so not testable), agent or website failures, or evidence too unclear to decide.' },
  unexplored: { label: 'Unexplored', def: 'Branches the crawl found but did not follow (limits, or nothing to test). What they hold is unknown, not accessible.' },
} as const;

export type CountKey = keyof typeof COUNT_DEFS;

export interface StatusSplit { total: number; tasks: number; controls: number }

export interface AuditCounts {
  /** Crawl states that are pages, and in-page views. */
  pages: number;
  views: number;
  /** Pages and views reachable from the start page by mouse / by keyboard (re-test verdicts applied). */
  reachedByMouse: number;
  reachedByKeyboard: number;
  /** When the engine records it: pages reached by pressing something, and only from the Tab order (not pressed). */
  reachedByActivation: number | null;
  reachedByTabOrderOnly: number | null;
  /** The crawl's candidate counts (null when this audit did not report them). */
  interactiveFound: number | null;
  clickedToExplore: number | null;
  /** Crawl edges: controls whose mouse effect was recorded, and their keyboard results. */
  controlsMapped: number;
  checkedByKeyboard: number;
  workedByKeyboard: number;
  workedOnRetest: number;
  failedByKeyboard: number;
  notCheckedByKeyboard: number;
  /** Tasks. */
  tasksIdentified: number | null;
  tasksTested: number;
  taskVariants: number;
  pageReachChecks: number;
  taskResults: number;
  controlResults: number;
  /** Results and findings. results = passed.total + findings. */
  results: number;
  findings: number;
  barriers: StatusSplit;
  barriersRepaired: number;
  passed: StatusSplit;
  potential: StatusSplit;
  unresolved: StatusSplit;
  unexplored: number | null;
}

const isVariant = (f: FindingRec) => !!f.raw?.variant_of;
const isPageReach = (f: FindingRec) => f.raw?.workflow?.kind === 'navigation';

function split(fs: FindingRec[]): StatusSplit {
  const tasks = fs.filter((f) => f.isTask).length;
  return { total: fs.length, tasks, controls: fs.length - tasks };
}

const num = (v: unknown): number | null => (typeof v === 'number' && Number.isFinite(v) ? v : null);

/** Every count the audit views show, from one source each (see COUNT_DEFS for what each means). */
export function auditCounts(m: AuditModel, reach?: Reachability): AuditCounts {
  const r = reach || reachability(m.pages, m.edges, m.stats);
  const cov = m.coverage || {};
  const stc = m.stats?.coverage || {};
  const st = m.stats || {};
  const tasks = m.findings.filter((f) => f.isTask);
  const by = (pred: (f: FindingRec) => boolean) => split(m.findings.filter(pred));
  const passed = by((f) => f.status === 'passed');
  return {
    pages: m.pages.filter((p) => p.kind === 'page').length,
    views: m.pages.filter((p) => p.kind === 'view').length,
    reachedByMouse: r.mouse.size,
    reachedByKeyboard: r.keyboard.size,
    reachedByActivation: num(st.pages_reached_by_activation),
    reachedByTabOrderOnly: num(st.pages_reached_by_tab_order_only),
    interactiveFound: num(cov.candidates) ?? num(stc.candidates),
    clickedToExplore: num(cov.candidates_probed) ?? num(stc.probed),
    controlsMapped: m.edges.length,
    checkedByKeyboard: m.edges.filter((e) => e.keyboardOk != null).length,
    workedByKeyboard: m.edges.filter((e) => e.keyboardOk === true).length,
    workedOnRetest: m.edges.filter((e) => e.keyboardOk === true && e.firstTryFailed).length,
    failedByKeyboard: m.edges.filter((e) => e.keyboardOk === false).length,
    notCheckedByKeyboard: m.edges.filter((e) => e.keyboardOk == null).length,
    tasksIdentified: m.workflowCount,
    tasksTested: tasks.filter((f) => !isVariant(f) && !isPageReach(f)).length,
    taskVariants: tasks.filter(isVariant).length,
    pageReachChecks: tasks.filter((f) => isPageReach(f) && !isVariant(f)).length,
    taskResults: tasks.length,
    controlResults: m.findings.length - tasks.length,
    results: m.findings.length,
    findings: m.findings.length - passed.total,
    // A resolved finding is a confirmed barrier whose repair was verified on a copy: the live site still has it.
    barriers: by((f) => f.status === 'confirmed' || f.status === 'resolved'),
    barriersRepaired: m.findings.filter((f) => f.status === 'resolved').length,
    passed,
    potential: by((f) => f.status === 'potential'),
    unresolved: by((f) => f.status === 'inconclusive' || f.status === 'dependent' || f.status === 'agent_failure' || f.status === 'site_error'),
    unexplored: num(cov.unexplored_branches) ?? num(stc.unexplored_branches),
  };
}

/** "2 tasks · 1 control": what a status count is made of; empty when the count is zero. */
export function splitText(s: StatusSplit): string {
  const parts: string[] = [];
  if (s.tasks) parts.push(`${s.tasks} task${s.tasks === 1 ? '' : 's'}`);
  if (s.controls) parts.push(`${s.controls} control${s.controls === 1 ? '' : 's'}`);
  return parts.join(' · ');
}

// ------------------------------------------------------------------------------------------------ consequences

export interface ConsequenceItem {
  /** The finding this links to, when there is one. */
  findingId: string | null;
  name: string;
  detail?: string;
}

export interface ChoiceGroup {
  control: string;
  task: string;
  findingId: string | null;
  options: string[];
}

export interface Consequences {
  /** False until the engine's impact analysis exists (it runs after every check). */
  computed: boolean;
  /** Confirmed barriers on tasks with no keyboard route to the same outcome. */
  blockedTasks: ConsequenceItem[];
  /** Confirmed barriers on single controls with no keyboard route (the keyboard graph's verdicts). */
  blockedControls: ConsequenceItem[];
  /** Tasks a keyboard user completes only another way, losing something. */
  degraded: ConsequenceItem[];
  /** Options of the blocking control (and later controls) a keyboard user cannot select, by control and task. */
  choices: ChoiceGroup[];
  choiceCount: number;
  /** Confirmed barriers where another keyboard route to the same outcome was found and completed. */
  alternatives: ConsequenceItem[];
  /** Confirmed barriers with a verified repair (in the test browser or on a copy; the live site is unchanged). */
  restored: ConsequenceItem[];
}

/** An impact entry about a single control (a keyboard-graph verdict, id `kfg-…`) rather than a task. */
export function isControlEntry(m: AuditModel, w: { workflow_id?: string }): boolean {
  const f = m.findings.find((x) => x.id === w.workflow_id);
  return f ? !f.isTask : String(w.workflow_id || '').startsWith('kfg-');
}

/** The practical consequences of what was measured: read from the engine's impact analysis and the verified repairs. */
export function consequences(m: AuditModel): Consequences {
  const imp = m.impact || {};
  const byId = new Map(m.findings.map((f) => [f.id, f]));
  const item = (w: any, detail?: string): ConsequenceItem => {
    const f = byId.get(w.workflow_id);
    return { findingId: f ? f.id : null, name: f?.isTask === false ? f.title : (w.workflow || f?.name || 'Unnamed task'), detail };
  };
  const isControl = (w: any) => isControlEntry(m, w);
  const lost: any[] = imp.lost_workflows || [];
  const choices: ChoiceGroup[] = (imp.unavailable_choices || []).map((c: any) => {
    const f = (c.workflow_id && byId.get(c.workflow_id)) || m.findings.find((x) => x.name === c.workflow);
    return { control: String(c.control || c.label || c.choice || ''), task: String(c.workflow || f?.name || ''), findingId: f?.id ?? null,
             options: Array.isArray(c.options) ? c.options.map(String) : [] };
  });
  const restored: ConsequenceItem[] = [];
  for (const f of m.findings) {
    if (f.status !== 'confirmed' && f.status !== 'resolved') continue;
    const how: string[] = [];
    if (m.fixes[f.id]?.verified) how.push('fix checked in the test browser');
    if (f.repair?.verified) how.push('task completed by keyboard with the repair, on a test copy');
    if (f.sourceRepair?.verified) how.push('source patch verified on a copy of the site');
    if (!how.length) continue;
    const pages = f.edgeId ? restoredBy(m, f.edgeId).length : 0;
    if (pages) how.push(`${pages} more ${pages === 1 ? 'page or view' : 'pages and views'} reachable by keyboard`);
    restored.push({ findingId: f.id, name: f.isTask ? f.name : f.title, detail: how.join('; ') });
  }
  return {
    computed: !!m.impact,
    blockedTasks: lost.filter((w) => !isControl(w)).map((w) => item(w)),
    blockedControls: lost.filter(isControl).map((w) => item(w)),
    degraded: (imp.degraded_workflows || []).map((w: any) => {
      const lostValues: string[] = w.lost_values || w.lost || [];
      return item(w, [w.alternative ? `by “${w.alternative}”` : '', lostValues.length ? `loses ${lostValues.join(', ')}` : ''].filter(Boolean).join(', ') || undefined);
    }),
    choices,
    choiceCount: num(imp.unavailable_choice_count) ?? choices.reduce((s, c) => s + c.options.length, 0),
    alternatives: (imp.available_via_alternative || []).map((w: any) => item(w, w.alternative ? `by “${w.alternative}”` : undefined)),
    restored,
  };
}

// ------------------------------------------------------------------------------------------------ live browser panels

export interface PanelFrame {
  /** The screenshot to show, or null (then `placeholder` says why). */
  frame: FrameRec | null;
  /** The screenshot belongs to the step shown (false: an earlier step's, because this step has none). */
  exact: boolean;
  placeholder: string | null;
  /** Shown with an inexact screenshot: which step it is from and why. */
  note: string | null;
}

/** Which screenshot one agent's browser panel shows at a step: the step's own latest frame, else the latest earlier
 *  frame (labelled), else a placeholder that says why there is none. Never a blank panel, never an invented frame. */
export function panelFrame(frames: FrameRec[], mode: 'standard' | 'keyboard', step: number, opts: { running: boolean; agentDone: boolean }): PanelFrame {
  const mine = frames.filter((f) => f.mode === mode);
  const waiting = opts.running && !opts.agentDone;
  if (!mine.length) {
    return { frame: null, exact: false, note: null,
             placeholder: waiting ? 'Waiting for the first screenshot from this agent' : 'No screenshot was recorded for this agent in this run' };
  }
  const stepOf = (f: FrameRec) => f.step ?? 0;
  const own = mine.filter((f) => stepOf(f) === step).pop();
  if (own) return { frame: own, exact: true, placeholder: null, note: null };
  const earlier = mine.filter((f) => stepOf(f) < step).pop();
  if (!earlier) {
    return { frame: null, exact: false, note: null, placeholder: waiting ? 'Waiting for this step’s screenshot' : 'This step was not captured' };
  }
  const last = Math.max(...mine.map(stepOf));
  const n = stepOf(earlier) + 1;
  const note = step > last && waiting
    ? `This agent has not reached step ${step + 1} yet: showing its latest screenshot (step ${n})`
    : step > last
      ? `This agent stopped before step ${step + 1}: showing its last screenshot (step ${n})`
      : `Step ${step + 1} was not captured: showing step ${n}`;
  return { frame: earlier, exact: false, placeholder: null, note };
}

/** A recorded agent action in plain words ("Press Tab", "Type “Ana”", "Click"). */
export function actionText(a: any): string {
  if (!a || typeof a !== 'object') return '';
  switch (a.kind) {
    case 'press': return `Press ${a.key}`;
    case 'type': return `Type “${short(String(a.text ?? ''), 30)}”`;
    case 'click': return a.button === 'right' ? 'Right-click' : a.click_count === 2 ? 'Double-click' : 'Click';
    case 'move': return 'Move the pointer (hover)';
    case 'drag': return 'Drag';
    case 'scroll': return a.dy < 0 ? 'Scroll up' : 'Scroll down';
    case 'wait': return `Wait ${a.ms} ms`;
    default: return String(a.kind || 'Action');
  }
}

/** The keys a keyboard agent pressed during one step of one run, in order (repeats collapsed: "Tab ×4, Enter"). */
export function keysForStep(m: AuditModel, runId: string, step: number): string[] {
  const keys = m.actions.filter((a) => a.runId === runId && a.mode === 'keyboard' && a.step === step && a.action?.kind === 'press').map((a) => String(a.action.key));
  const out: string[] = [];
  let prev = '';
  let n = 0;
  const flush = () => { if (prev) out.push(n > 1 ? `${prev} ×${n}` : prev); };
  for (const k of keys) {
    if (k === prev) n++;
    else { flush(); prev = k; n = 1; }
  }
  flush();
  return out;
}

/** Keys named in a crawl control's keyboard note ("never received focus with Tab" → Tab). */
export function keysInNote(note: string | null | undefined): string[] {
  const found = (note || '').match(/\b(Shift\+Tab|Tab|Enter|Space|Escape|Arrow(?:Up|Down|Left|Right))\b/g) || [];
  return [...new Set(found)];
}

/** "button 'Book now'" (the engine's focus label) → role and name. */
export function parseFocusLabel(label: string | null | undefined): { role: string | null; name: string | null } {
  if (!label) return { role: null, name: null };
  if (label === 'document body') return { role: null, name: null };
  const mm = label.match(/^(\S+)\s+'([\s\S]*)'$/);
  return mm ? { role: mm[1], name: mm[2] } : { role: label, name: null };
}

const VERDICT_LABEL: Record<string, string> = {
  barrier_confirmed: 'Barrier', no_barrier: 'No barrier', barrier_unconfirmed: 'Failed once', barrier_suspected: 'Failed once',
  app_failure: 'Website failure', dependent: 'Behind another barrier', timeout: 'Ran out of time', cancelled: 'Stopped',
  unverified: 'Outcome not verified', inconclusive: 'Inconclusive',
};

/** A run verdict in plain words. */
export function verdictLabel(v: string | null | undefined): string {
  return (v && VERDICT_LABEL[v]) || 'Inconclusive';
}

const ATTEMPT_LABEL: Record<string, string> = { initial: 'first run', repeat: 'reproduction', repair: 'with a repair', revised: 'corrected plan', retry: 'retry after a time-out' };

/** Which kind of run this was, in plain words. */
export function attemptLabel(a: string | null | undefined): string {
  return (a && ATTEMPT_LABEL[a]) || 'extra run';
}

/** The agent behind a mode. */
export function agentLabel(mode: string | null | undefined): string {
  return mode === 'standard' ? 'Mouse' : mode === 'keyboard' ? 'Keyboard' : 'Agent';
}
