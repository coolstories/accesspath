/**
 * The accessibility graph's nodes and edges for each view, computed from the audit model only.
 * Layout is separate (layout.ts): this module decides WHAT is drawn and in which state.
 *
 * Views:
 * - journey (the default): a functional graph. The start page, the pages and views that matter for tasks and
 *   barriers, then the task outcomes. Links repeated across most pages (header and footer navigation) are one
 *   "Site navigation" group node. Every other branch is collapsed into a "more" node until expanded. A blocked
 *   transition (a confirmed barrier) is a thick danger edge labelled "Keyboard blocked: <control>", with an
 *   "Affects: N tasks, M choices" outcome node attached to what it blocks.
 * - structure: every page and in-page view as a tree, wide fan-outs folded.
 * - access: every control checked, grouped by template.
 */
import {
  type AuditModel, type EdgeRec, type FindingRec, type PageRec, type Reach, confirmedEdgeIds, edgeReach, reachability, restoredBy, stateReach,
} from './audit';
import { short } from './format';

export type GView = 'structure' | 'access' | 'journey';
export type GMode = 'both' | 'mouse' | 'keyboard';

export interface GFilters {
  mode: GMode;
  barriersOnly: boolean;
  workflow: string | null;
  allLinks: boolean;
  /** Pages whose controls (access view) or in-page views (structure view) are shown, and the ids of opened
   *  group nodes: `more:<state>` (a collapsed branch), `nav:site` (site navigation), `out:<id>` (affected pages). */
  expanded: string[];
}

/** A page linked from most pages (site-wide navigation). */
export interface NavMember { id: string; label: string; path: string; pages: number; edges: EdgeRec[] }
export interface SiteNav { targets: NavMember[]; need: number; pageCount: number; pagesWithNav: number }

/** What a blocked transition takes away from a keyboard user, from the model's reachability and impact data. */
export interface Outcome {
  tasks: { id: string; name: string; state?: string }[];
  choices: { control: string; workflow: string; options: string[] }[];
  choiceCount: number;
  /** Pages and views reachable by mouse only through the blocked transition (a fix would make them keyboard-reachable). */
  pages: string[];
}

export interface GNodeData {
  kind: 'page' | 'view' | 'control' | 'task' | 'more' | 'group' | 'outcome';
  label: string;
  sub: string;
  reach: Reach;
  mouse?: boolean | null;
  keyboard?: boolean | null;
  ok?: number;
  fail?: number;
  barriers?: number;
  hidden?: number; // collapsed children
  page?: PageRec;
  edge?: EdgeRec;
  edges?: EdgeRec[]; // a group of similar controls; for an outcome, the blocked transitions it follows from
  finding?: FindingRec;
  members?: NavMember[]; // site navigation group
  outcome?: Outcome;
  anchorState?: string; // outcome: the blocked state (or the task's start state)
  how?: string;
  role?: string;
  dim?: boolean;
  onPath?: boolean;
  affected?: boolean;
  selected?: boolean;
  isStart?: boolean;
  canToggle?: boolean;
  [k: string]: unknown;
}

export interface GNode { id: string; w: number; h: number; data: GNodeData }
export interface GEdge {
  id: string;
  source: string;
  target: string;
  style: 'nav' | 'reveal' | 'barrier' | 'suspected' | 'alt' | 'unchecked' | 'control' | 'affects';
  label?: string;
  onPath?: boolean;
  dim?: boolean;
  count?: number;
}

export interface GraphOut {
  nodes: GNode[];
  edges: GEdge[];
  direction: 'DOWN' | 'RIGHT';
  hiddenCount: number;
  reach: ReturnType<typeof reachability>;
}

export const SIZE = {
  page: [236, 64], pageChips: [236, 88], view: [220, 56], viewChips: [220, 80], control: [200, 36], task: [236, 84], more: [200, 40],
  group: [236, 64], outcome: [236, 64],
} as const;

/** A page with more leaf child pages than this shows FOLD_KEEP of them and a "more pages" node (structure view). */
export const FOLD_OVER = 8;
export const FOLD_KEEP = 5;

/** The site navigation group node, and the rule for what counts as site-wide navigation: a page linked from at
 *  least NAV_SHARE of the other pages, and from at least NAV_MIN_PAGES pages. */
export const NAV_ID = 'nav:site';
export const NAV_MIN_PAGES = 3;
export const NAV_SHARE = 0.5;

function templateKey(e: EdgeRec): string {
  return `${e.label.replace(/\d+([.:,]\d+)*/g, '#').toLowerCase()}|${e.how}|${e.kind}|${e.role}`;
}

/** Shortest mouse route from the start to a state: the edges a person would follow. */
export function routeTo(m: AuditModel, target: string): { states: string[]; edges: EdgeRec[] } {
  const start = m.pages[0]?.id;
  if (!start) return { states: [], edges: [] };
  const byId = new Map(m.pages.map((p) => [p.id, p]));
  if (!byId.has(target)) return { states: [], edges: [] };
  const prev = new Map<string, { from: string; edge: EdgeRec | null }>();
  const q = [start];
  const seen = new Set([start]);
  while (q.length) {
    const s = q.shift()!;
    if (s === target) break;
    const outs = m.edges.filter((e) => e.source === s && e.target && e.pointerOk);
    const next: [string, EdgeRec | null][] = outs.map((e) => [e.target!, e]);
    for (const p of m.pages) if (p.parent === s) next.push([p.id, null]);
    for (const [t, e] of next) {
      if (seen.has(t) || !byId.has(t)) continue;
      seen.add(t);
      prev.set(t, { from: s, edge: e });
      q.push(t);
    }
  }
  if (!seen.has(target)) return { states: [], edges: [] };
  const states = [target];
  const edges: EdgeRec[] = [];
  let cur = target;
  while (cur !== start) {
    const p = prev.get(cur)!;
    const e = p.edge ?? m.edges.find((x) => x.source === p.from && x.target === cur) ?? null;
    if (e) edges.unshift(e);
    states.unshift(p.from);
    cur = p.from;
  }
  return { states, edges };
}

export function pageOf(m: AuditModel, stateId: string): PageRec | undefined {
  return m.pages.find((p) => p.id === stateId);
}

export function topPage(m: AuditModel, stateId: string): string {
  let p = pageOf(m, stateId);
  while (p && p.kind === 'view' && p.parent) p = pageOf(m, p.parent);
  return p?.id ?? stateId;
}

export function defaultExpanded(m: AuditModel): string[] {
  const failing = new Set(m.edges.filter((e) => e.keyboardOk === false).map((e) => e.source));
  for (const f of m.findings) if (f.status === 'confirmed') failing.add(f.state);
  return [...failing].slice(0, 10);
}

/** Pages linked from most other pages (header, footer and menu links): drawn as one group, not as an edge from
 *  every page. The start page is the root and never a member. */
export function siteNavigation(m: AuditModel): SiteNav {
  const byId = new Map(m.pages.map((p) => [p.id, p]));
  const top = (id: string): string => {
    let p = byId.get(id);
    for (let g = 0; p && p.kind === 'view' && p.parent && g < 50; g++) p = byId.get(p.parent);
    return p?.id ?? id;
  };
  const pages = m.pages.filter((p) => p.kind === 'page');
  const start = m.pages[0]?.id;
  const by = new Map<string, { sources: Set<string>; edges: EdgeRec[] }>();
  for (const e of m.edges) {
    if (e.kind !== 'navigate' || !e.target || e.target === start) continue;
    if (byId.get(e.target)?.kind !== 'page') continue;
    const src = top(e.source);
    if (src === e.target) continue;
    const x = by.get(e.target) || by.set(e.target, { sources: new Set(), edges: [] }).get(e.target)!;
    x.sources.add(src);
    x.edges.push(e);
  }
  const need = Math.max(NAV_MIN_PAGES, Math.ceil((pages.length - 1) * NAV_SHARE));
  const targets: NavMember[] = pages.filter((p) => (by.get(p.id)?.sources.size || 0) >= need)
    .map((p) => ({ id: p.id, label: p.label, path: p.path, pages: by.get(p.id)!.sources.size, edges: by.get(p.id)!.edges }));
  const union = new Set<string>();
  for (const t of targets) for (const s of by.get(t.id)!.sources) union.add(s);
  return { targets, need, pageCount: pages.length, pagesWithNav: union.size };
}

/** What a keyboard user loses because of blocked transitions (confirmed barrier edges) or a blocked task:
 *  the pages a mouse reaches only through them, the tasks that start there (or the blocked task itself),
 *  and the choices the impact analysis found available to the mouse only in those tasks. */
export function outcomeOf(m: AuditModel, blocked: { edgeIds?: string[]; task?: FindingRec }): Outcome {
  const pages = new Set<string>();
  for (const id of blocked.edgeIds || []) for (const s of restoredBy(m, id)) pages.add(s);
  const controlChecks = new Set(m.findings.filter((f) => !f.isTask).map((f) => f.id));
  const tasks = new Map<string, { id: string; name: string; state?: string }>();
  if (blocked.task) tasks.set(blocked.task.id, { id: blocked.task.id, name: blocked.task.name, state: blocked.task.state });
  for (const f of m.findings) if (f.isTask && pages.has(f.state) && !tasks.has(f.id)) tasks.set(f.id, { id: f.id, name: f.name, state: f.state });
  for (const w of m.workflows) {
    if (!w.id || !w.state || controlChecks.has(w.id) || tasks.has(w.id) || !pages.has(w.state)) continue;
    tasks.set(w.id, { id: w.id, name: w.name, state: w.state });
  }
  const names = new Set([...tasks.values()].map((t) => t.name));
  const choices = ((m.impact?.unavailable_choices || []) as any[])
    .filter((c) => (c.workflow_id && tasks.has(c.workflow_id)) || (c.workflow && names.has(c.workflow)))
    .map((c) => ({ control: String(c.control || c.label || c.choice || ''), workflow: String(c.workflow || ''), options: Array.isArray(c.options) ? c.options.map(String) : [] }));
  const choiceCount = choices.reduce((n, c) => n + (c.options.length || 1), 0);
  return { tasks: [...tasks.values()], choices, choiceCount, pages: m.pages.filter((p) => pages.has(p.id)).map((p) => p.id) };
}

export function outcomeLabel(o: Outcome): string {
  return `Affects: ${o.tasks.length} task${o.tasks.length === 1 ? '' : 's'}, ${o.choiceCount} choice${o.choiceCount === 1 ? '' : 's'}`;
}

function pairStyle(es: EdgeRec[], kind: 'nav' | 'reveal', confirmed: Set<string>): GEdge['style'] {
  if (es.some((e) => confirmed.has(e.id))) return es.some((e) => e.keyboardOk === true) ? kind : 'barrier';
  if (es.some((e) => e.keyboardOk === true)) return kind;
  if (es.length && es.every((e) => e.keyboardOk === false)) return 'suspected';
  return es.length ? 'unchecked' : kind;
}

/** Journey edge labels: a confirmed barrier is "blocked"; a failure not reproduced is "unconfirmed", never blocked. */
function journeyLabel(style: GEdge['style'], es: EdgeRec[], confirmed: Set<string>): string | undefined {
  if (style === 'barrier') return `Keyboard blocked: “${short(es.find((e) => confirmed.has(e.id))?.label || '', 18)}”`;
  if (style === 'suspected') return `Unconfirmed: “${short(es[0]?.label || '', 18)}” failed by keyboard`;
  return undefined;
}

interface Ctx {
  m: AuditModel;
  view: GView;
  f: GFilters;
  sel: { selected: string | null; showPath: boolean; showAffected: boolean };
  reach: ReturnType<typeof reachability>;
  confirmed: Set<string>;
  findingByEdge: Map<string, FindingRec>;
  outEdges: Map<string, EdgeRec[]>;
  barriersOn: (sid: string) => number;
  start: string | undefined;
  expanded: Set<string>;
  selState: string | null;
}

interface Part {
  nodes: GNode[];
  edges: GEdge[];
  hiddenCount: number;
  anchorOf: (sid: string) => string | null;
  /** The drawn parent of each node (journey view): used to keep group nodes on routes and filters. */
  parentOf: Map<string, string>;
}

function taskReach(fnd: FindingRec): Reach {
  return fnd.status === 'confirmed' ? 'barrier' : fnd.status === 'passed' ? 'reachable' : fnd.status === 'potential' ? 'suspected' : 'unknown';
}

// ------------------------------------------------------------------------------------------------ structure / access

function treePart(c: Ctx): Part {
  const { m, view, f, sel, reach, confirmed, findingByEdge, outEdges, barriersOn, start, expanded } = c;
  const nodes: GNode[] = [];
  const edges: GEdge[] = [];
  let hiddenCount = 0;
  const visibleStates = new Set<string>();

  for (const p of m.pages) {
    if (p.kind === 'view') {
      const top = topPage(m, p.id);
      const show = view === 'access' || m.pages.length <= 40 || expanded.has(top);
      if (!show) { hiddenCount += 1; continue; }
    }
    visibleStates.add(p.id);
  }
  // Wide fan-outs (a home page linking to 40 pages): keep the pages that matter and fold the rest into one node.
  const folds: { parent: string; hidden: number; total: number; open: boolean }[] = [];
  if (view !== 'access') {
    const kids = new Map<string, PageRec[]>();
    for (const p of m.pages) if (visibleStates.has(p.id) && p.parent && visibleStates.has(p.parent)) (kids.get(p.parent) || kids.set(p.parent, []).get(p.parent)!).push(p);
    const route = c.selState ? new Set(routeTo(m, c.selState).states) : new Set<string>();
    for (const [parent, cs] of kids) {
      const leaves = cs.filter((x) => !kids.has(x.id));
      if (leaves.length <= FOLD_OVER) continue;
      const open = expanded.has(`more:${parent}`);
      if (open) { folds.push({ parent, hidden: 0, total: leaves.length, open }); continue; }
      const matters = (x: PageRec) => stateReach(m, reach, x.id) !== 'reachable' || barriersOn(x.id) > 0 || route.has(x.id) || x.id === sel.selected
        || (outEdges.get(x.id) || []).some((e) => e.keyboardOk === false || confirmed.has(e.id));
      const keep = new Set(leaves.filter(matters).map((x) => x.id));
      for (const x of leaves) { if (keep.size >= FOLD_KEEP) break; keep.add(x.id); }
      const hide = leaves.filter((x) => !keep.has(x.id));
      for (const x of hide) visibleStates.delete(x.id);
      hiddenCount += hide.length;
      folds.push({ parent, hidden: hide.length, total: leaves.length, open });
    }
  }
  // A view whose parent is hidden hangs on the nearest visible ancestor.
  const anchorOf = (sid: string): string | null => {
    let p = pageOf(m, sid);
    while (p && !visibleStates.has(p.id)) p = p.parent ? pageOf(m, p.parent) : undefined;
    return p?.id ?? null;
  };

  for (const p of m.pages) {
    if (!visibleStates.has(p.id)) continue;
    const outs = outEdges.get(p.id) || [];
    const ok = outs.filter((e) => e.keyboardOk === true).length;
    const fail = outs.filter((e) => e.keyboardOk === false).length;
    const hiddenViews = view === 'structure' ? m.pages.filter((v) => v.kind === 'view' && topPage(m, v.id) === p.id && !visibleStates.has(v.id)).length : 0;
    const viewDesc = m.pages.filter((v) => v.kind === 'view' && v.id !== p.id && topPage(m, v.id) === p.id).length;
    const failing = outs.filter((e) => e.keyboardOk === false || confirmed.has(e.id)).length;
    const canToggle = view === 'access' ? outs.length > failing : viewDesc > 0 && m.pages.length > 40;
    const [w, h] = p.kind === 'view' ? SIZE.view : SIZE.page;
    nodes.push({
      id: p.id, w, h,
      data: {
        kind: p.kind, label: p.label, sub: p.path, reach: stateReach(m, reach, p.id), page: p, ok, fail, barriers: barriersOn(p.id),
        mouse: reach.mouse.has(p.id), keyboard: reach.keyboard.has(p.id), hidden: view === 'access' && !expanded.has(p.id) ? outs.length - failing : hiddenViews,
        isStart: p.id === start, how: p.how ?? undefined, canToggle,
      },
    });
  }

  for (const fo of folds) {
    const id = `more:${fo.parent}`;
    nodes.push({ id, w: SIZE.more[0], h: SIZE.more[1],
      data: { kind: 'more', label: fo.open ? `All ${fo.total} pages shown` : `${fo.hidden} more pages`, sub: fo.open ? 'Show fewer' : `of ${fo.total} found from here`,
              reach: 'unknown', hidden: fo.hidden, canToggle: true } });
  }

  // Tree edges (how each state was found), then other links on request.
  const pairSeen = new Set<string>();
  const pairEdges = (a: string, b: string) => m.edges.filter((e) => e.source === a && e.target === b);
  const controlTargets = new Set<string>(); // pairs drawn through a control node in the access view
  if (view === 'access') {
    for (const p of m.pages) {
      if (!visibleStates.has(p.id)) continue;
      const outs = outEdges.get(p.id) || [];
      const isExpanded = expanded.has(p.id);
      const shown = isExpanded ? outs : outs.filter((e) => e.keyboardOk === false || confirmed.has(e.id));
      // Similar controls (a row of time slots) are one node.
      const groups = new Map<string, EdgeRec[]>();
      for (const e of shown) {
        const k = e.target && visibleStates.has(e.target) ? `${e.id}` : `${templateKey(e)}|${edgeReach(m, e, confirmed)}`;
        (groups.get(k) || groups.set(k, []).get(k)!).push(e);
      }
      for (const [, es] of groups) {
        const e = es[0];
        const r = edgeReach(m, e, confirmed);
        const id = `c:${e.id}`;
        const label = es.length > 2 ? `“${short(e.label, 18)}” and ${es.length - 1} similar` : `“${short(e.label, 30)}”`;
        nodes.push({ id, w: SIZE.control[0], h: SIZE.control[1],
          data: { kind: 'control', label, sub: e.role, reach: r, edge: e, edges: es, how: e.how, role: e.role, finding: findingByEdge.get(e.id) } });
        edges.push({ id: `pc:${e.id}`, source: p.id, target: id, style: 'control' });
        if (e.target && visibleStates.has(e.target) && e.target !== p.id) {
          edges.push({ id: `ct:${e.id}`, source: id, target: e.target, style: r === 'barrier' ? 'barrier' : r === 'suspected' ? 'suspected' : e.kind === 'reveal' ? 'reveal' : 'nav',
                       label: r === 'barrier' ? 'mouse only' : undefined });
          controlTargets.add(`${p.id}>${e.target}`);
        }
      }
      if (!isExpanded) hiddenCount += outs.length - shown.length;
    }
  }
  for (const p of m.pages) {
    if (!visibleStates.has(p.id) || !p.parent) continue;
    const from = anchorOf(p.parent);
    if (!from || from === p.id) continue;
    const key = `${from}>${p.id}`;
    if (pairSeen.has(key) || controlTargets.has(key)) continue;
    pairSeen.add(key);
    const es = pairEdges(p.parent, p.id);
    const style = pairStyle(es, p.kind === 'view' ? 'reveal' : 'nav', confirmed);
    const fe = es.find((e) => confirmed.has(e.id));
    edges.push({ id: `t:${key}`, source: from, target: p.id, style, label: style === 'barrier' ? `“${short(fe?.label || '', 18)}”: mouse only` : undefined });
  }
  if (f.allLinks) {
    for (const e of m.edges) {
      if (!e.target || e.target === e.source) continue;
      const a = anchorOf(e.source);
      const b = anchorOf(e.target);
      if (!a || !b || a === b) continue;
      const key = `${a}>${b}`;
      if (pairSeen.has(key) || controlTargets.has(key)) continue;
      pairSeen.add(key);
      const style = pairStyle(pairEdges(e.source, e.target), 'nav', confirmed);
      edges.push({ id: `x:${key}`, source: a, target: b, style, count: pairEdges(e.source, e.target).length });
    }
  }

  // After the tree edges, so the layout (which keeps model order) puts the "more" node at the end of its row.
  for (const fo of folds) edges.push({ id: `tm:${fo.parent}`, source: fo.parent, target: `more:${fo.parent}`, style: 'control' });

  // Tasks the AI tested (deep audits): under the page they start on.
  if (view === 'access') {
    for (const fnd of m.findings.filter((x) => x.isTask)) {
      const anchor = anchorOf(fnd.state);
      if (!anchor) continue;
      const r = taskReach(fnd);
      nodes.push({ id: `task:${fnd.id}`, w: SIZE.task[0], h: SIZE.task[1],
        data: { kind: 'task', label: fnd.name, sub: 'Task tested by both agents', reach: r, finding: fnd, mouse: fnd.standardCompleted ?? null, keyboard: fnd.keyboardCompleted ?? null } });
      edges.push({ id: `tk:${fnd.id}`, source: anchor, target: `task:${fnd.id}`, style: r === 'barrier' ? 'barrier' : 'control', label: r === 'barrier' ? 'keyboard blocked' : undefined });
    }
  }
  return { nodes, edges, hiddenCount, anchorOf, parentOf: new Map() };
}

// ------------------------------------------------------------------------------------------------ journey

function journeyPart(c: Ctx): Part {
  const { m, f, reach, confirmed, outEdges, barriersOn, start, expanded } = c;
  const nodes: GNode[] = [];
  const edges: GEdge[] = [];
  const parentOf = new Map<string, string>();
  const byId = new Map(m.pages.map((p) => [p.id, p]));
  if (!start) return { nodes, edges, hiddenCount: 0, anchorOf: () => null, parentOf };

  const nav = siteNavigation(m);
  const navSet = new Set(nav.targets.map((t) => t.id));
  // The journey tree: each state hangs on the state it was found from, except site navigation targets, which hang
  // on the one site navigation group (itself under the start page).
  const jpar = (id: string): string | null => {
    if (id === start) return null;
    if (id === NAV_ID) return navSet.size ? start : null;
    if (navSet.has(id)) return NAV_ID;
    const p = byId.get(id);
    return p?.parent && byId.has(p.parent) && p.parent !== id ? p.parent : null;
  };
  const kids = new Map<string, string[]>();
  for (const id of [...(navSet.size ? [NAV_ID] : []), ...m.pages.map((p) => p.id)]) {
    const pa = jpar(id);
    if (pa) (kids.get(pa) || kids.set(pa, []).get(pa)!).push(id);
  }

  // Blocked transitions (confirmed barrier edges into a state), by target, and what each takes away.
  const blockedInto = new Map<string, EdgeRec[]>();
  for (const e of m.edges) {
    if (!confirmed.has(e.id) || !e.target || e.target === e.source || !byId.has(e.target)) continue;
    (blockedInto.get(e.target) || blockedInto.set(e.target, []).get(e.target)!).push(e);
  }
  const outcomes = new Map<string, { o: Outcome; anchor: string; state: string; edges: EdgeRec[] }>();
  for (const [t, es] of blockedInto) {
    const o = outcomeOf(m, { edgeIds: es.map((e) => e.id) });
    if (o.pages.length || o.tasks.length || o.choiceCount) outcomes.set(`out:${t}`, { o, anchor: t, state: t, edges: es });
  }
  for (const fnd of m.findings) {
    if (!fnd.isTask || fnd.status !== 'confirmed') continue;
    const o = outcomeOf(m, { task: fnd });
    // The blocked task is already drawn as an outcome; a separate node only when it also takes away choices.
    if (o.choiceCount) outcomes.set(`out:task:${fnd.id}`, { o, anchor: `task:${fnd.id}`, state: fnd.state, edges: [] });
  }

  // What stays visible: the start, every state on the path to a barrier or a failure, the states tasks start on,
  // the selected route, and whatever the person expanded. Everything else is collapsed into its branch's "more" node.
  const seeds = new Set<string>([start]);
  for (const fnd of m.findings) if (fnd.isTask || fnd.status === 'confirmed' || fnd.status === 'potential') seeds.add(fnd.state);
  for (const w of m.workflows) if (w.state) seeds.add(w.state);
  for (const e of m.edges) {
    if (e.keyboardOk !== false && !confirmed.has(e.id)) continue;
    seeds.add(e.source);
    if (e.target) seeds.add(e.target);
  }
  if (c.selState) {
    seeds.add(c.selState);
    for (const s of routeTo(m, c.selState).states) seeds.add(s);
  }
  if (f.workflow) {
    const fnd = m.findings.find((x) => x.id === f.workflow);
    if (fnd) for (const s of routeTo(m, fnd.state).states) seeds.add(s);
  }
  const keep = new Set<string>();
  const keepChain = (id: string) => {
    let cur: string | null = id;
    for (let g = 0; cur && !keep.has(cur) && g < 500; g++) { keep.add(cur); cur = jpar(cur); }
  };
  if (navSet.size) keepChain(NAV_ID);
  for (const s of seeds) if (byId.has(s)) keepChain(s);
  for (const [oid, x] of outcomes) if (expanded.has(oid)) for (const p of x.o.pages) keepChain(p);
  if (expanded.has(NAV_ID)) for (const t of navSet) keepChain(t);
  const base = new Set(keep);
  // An opened branch shows its children; one of them can be opened in turn.
  for (let changed = true, g = 0; changed && g < 50; g++) {
    changed = false;
    for (const id of expanded) {
      if (!id.startsWith('more:')) continue;
      const k = id.slice(5);
      if (k === NAV_ID || !keep.has(k)) continue;
      for (const ch of kids.get(k) || []) if (!keep.has(ch)) { keepChain(ch); changed = true; }
    }
  }
  const under = (id: string, out: string[], seen = new Set<string>()) => {
    if (seen.has(id)) return;
    seen.add(id);
    if (byId.has(id)) out.push(id);
    for (const ch of kids.get(id) || []) under(ch, out, seen);
  };
  const anchorOf = (sid: string): string | null => {
    if (!byId.has(sid)) return null;
    let cur: string | null = sid;
    for (let g = 0; cur && !keep.has(cur) && g < 500; g++) cur = jpar(cur);
    return cur && keep.has(cur) ? cur : null;
  };

  // Nodes: start, site navigation, the kept pages and views, collapsed branches, tasks, outcomes.
  const stateNode = (p: PageRec): GNode => {
    const outs = outEdges.get(p.id) || [];
    const [w, h] = p.kind === 'view' ? SIZE.viewChips : SIZE.pageChips;
    return {
      id: p.id, w, h,
      data: {
        kind: p.kind, label: p.label, sub: p.path, reach: stateReach(m, reach, p.id), page: p,
        ok: outs.filter((e) => e.keyboardOk === true).length, fail: outs.filter((e) => e.keyboardOk === false).length, barriers: barriersOn(p.id),
        mouse: reach.mouse.has(p.id), keyboard: reach.keyboard.has(p.id), hidden: 0, isStart: p.id === start, how: p.how ?? undefined, canToggle: false,
      },
    };
  };
  const startPage = byId.get(start)!;
  nodes.push(stateNode(startPage));
  const navStyles = nav.targets.map((t) => pairStyle(t.edges, 'nav', confirmed));
  if (navSet.size) {
    const tReach = nav.targets.map((t) => stateReach(m, reach, t.id));
    const r: Reach = navStyles.includes('barrier') ? 'barrier' : navStyles.includes('suspected') ? 'suspected'
      : tReach.every((x) => x === 'reachable') ? 'reachable' : 'unknown';
    const hiddenT = nav.targets.filter((t) => !keep.has(t.id)).length;
    const n = nav.targets.length;
    nodes.push({ id: NAV_ID, w: SIZE.group[0], h: SIZE.group[1],
      data: { kind: 'group', label: 'Site navigation', sub: `${n} link${n === 1 ? '' : 's'} on ${nav.pagesWithNav} pages`, reach: r, members: nav.targets,
              hidden: hiddenT, canToggle: hiddenT > 0 || expanded.has(NAV_ID), barriers: navStyles.filter((s) => s === 'barrier').length } });
  }
  for (const p of m.pages) if (p.id !== start && keep.has(p.id)) nodes.push(stateNode(p));

  const navStyleOf = new Map(nav.targets.map((t, i) => [t.id, navStyles[i]]));
  const pairEdges = (a: string, b: string) => m.edges.filter((e) => e.source === a && e.target === b);
  const drawnInto = new Map<string, GEdge>();
  if (navSet.size) {
    edges.push({ id: `t:${start}>${NAV_ID}`, source: start, target: NAV_ID, style: 'nav' });
    parentOf.set(NAV_ID, start);
  }
  for (const p of m.pages) {
    if (!keep.has(p.id)) continue;
    const pa = jpar(p.id);
    if (!pa || !keep.has(pa)) continue;
    const es = pa === NAV_ID ? nav.targets.find((t) => t.id === p.id)!.edges : pairEdges(pa, p.id);
    const style = pa === NAV_ID ? navStyleOf.get(p.id)! : pairStyle(es, p.kind === 'view' ? 'reveal' : 'nav', confirmed);
    const ge: GEdge = { id: `t:${pa}>${p.id}`, source: pa, target: p.id, style, label: journeyLabel(style, es, confirmed) };
    edges.push(ge);
    drawnInto.set(p.id, ge);
    parentOf.set(p.id, pa);
  }
  // A confirmed barrier on a link that is not the tree edge (a cross link) is still drawn, unless the tree edge into
  // the same state already shows it.
  const pairSeen = new Set(edges.map((e) => `${e.source}>${e.target}`));
  for (const [t, es] of blockedInto) {
    if (drawnInto.get(t)?.style === 'barrier') continue;
    for (const e of es) {
      const a = anchorOf(e.source);
      const b = anchorOf(t);
      if (!a || !b || a === b || pairSeen.has(`${a}>${b}`)) continue;
      const style = pairStyle(pairEdges(e.source, t), 'nav', confirmed);
      if (style !== 'barrier') continue;
      pairSeen.add(`${a}>${b}`);
      edges.push({ id: `x:${a}>${b}`, source: a, target: b, style, label: journeyLabel(style, [e], confirmed) });
    }
  }
  if (f.allLinks) {
    // Every other link between visible states, except links to site navigation targets: the group stands for them.
    for (const e of m.edges) {
      if (!e.target || e.target === e.source || navSet.has(e.target)) continue;
      const a = anchorOf(e.source);
      const b = anchorOf(e.target);
      if (!a || !b || a === b) continue;
      const key = `${a}>${b}`;
      if (pairSeen.has(key)) continue;
      pairSeen.add(key);
      const style = pairStyle(pairEdges(e.source, e.target), 'nav', confirmed);
      edges.push({ id: `x:${key}`, source: a, target: b, style, count: pairEdges(e.source, e.target).length });
    }
  }

  // Collapsed branches: one "more" node per kept state with hidden children; an opened one offers "Show fewer".
  let hiddenCount = 0;
  for (const p of m.pages) {
    if (!keep.has(p.id)) continue;
    const ch = kids.get(p.id) || [];
    if (!ch.length) continue;
    const hiddenKids = ch.filter((x) => !keep.has(x));
    const id = `more:${p.id}`;
    const open = expanded.has(id);
    const all: string[] = [];
    for (const x of ch) under(x, all);
    const noun = (ids: string[]) => (ids.some((x) => byId.get(x)?.kind === 'view') ? (ids.length === 1 ? 'view' : 'pages and views') : ids.length === 1 ? 'page' : 'pages');
    if (hiddenKids.length) {
      const hid: string[] = [];
      for (const x of hiddenKids) under(x, hid);
      hiddenCount += hid.length;
      const notKb = hid.filter((x) => !reach.keyboard.has(x)).length;
      nodes.push({ id, w: SIZE.more[0], h: SIZE.more[1],
        data: { kind: 'more', label: `${hid.length} more ${noun(hid)}`, sub: notKb ? `${notKb} not reached by keyboard` : 'All reached by keyboard',
                reach: 'unknown', hidden: hid.length, canToggle: true } });
    } else if (open && ch.some((x) => !base.has(x))) {
      nodes.push({ id, w: SIZE.more[0], h: SIZE.more[1],
        data: { kind: 'more', label: `All ${ch.length} ${noun(ch)} shown`, sub: 'Show fewer', reach: 'unknown', hidden: 0, canToggle: true } });
    } else continue;
    edges.push({ id: `tm:${p.id}`, source: p.id, target: id, style: 'control' });
    parentOf.set(id, p.id);
  }
  // Hidden site navigation targets (and anything found from them) are counted as collapsed too.
  for (const t of nav.targets) if (!keep.has(t.id)) { const hid: string[] = []; under(t.id, hid); hiddenCount += hid.length; }

  // Task outcomes: under the state each task starts on.
  for (const fnd of m.findings.filter((x) => x.isTask)) {
    const anchor = anchorOf(fnd.state);
    if (!anchor) continue;
    const r = taskReach(fnd);
    const id = `task:${fnd.id}`;
    nodes.push({ id, w: SIZE.task[0], h: SIZE.task[1],
      data: { kind: 'task', label: fnd.name, sub: 'Task tested by both agents', reach: r, finding: fnd, mouse: fnd.standardCompleted ?? null, keyboard: fnd.keyboardCompleted ?? null } });
    const step = fnd.failedStep != null ? fnd.steps[fnd.failedStep] || '' : '';
    edges.push({ id: `tk:${fnd.id}`, source: anchor, target: id, style: r === 'barrier' ? 'barrier' : r === 'suspected' ? 'suspected' : 'control',
                 label: r === 'barrier' ? (step ? `Keyboard blocked: “${short(step, 18)}”` : 'Keyboard blocked') : r === 'suspected' ? 'Unconfirmed: failed once by keyboard' : undefined });
    parentOf.set(id, anchor);
  }

  // Downstream affected outcomes, attached to what each blocked transition blocks.
  const drawn = new Set(nodes.map((n) => n.id));
  for (const [oid, x] of outcomes) {
    if (!drawn.has(x.anchor)) continue;
    const hiddenP = x.o.pages.filter((p) => !keep.has(p)).length;
    const np = x.o.pages.length;
    nodes.push({ id: oid, w: SIZE.outcome[0], h: SIZE.outcome[1],
      data: { kind: 'outcome', label: outcomeLabel(x.o), sub: np ? `${np} page${np === 1 ? '' : 's'} only a mouse reaches` : 'Choices only a mouse can make',
              reach: 'barrier', outcome: x.o, anchorState: x.state, edges: x.edges, hidden: hiddenP, canToggle: hiddenP > 0 || expanded.has(oid) } });
    edges.push({ id: `oc:${oid}`, source: x.anchor, target: oid, style: 'affects' });
    parentOf.set(oid, x.anchor);
  }
  return { nodes, edges, hiddenCount, anchorOf, parentOf };
}

// ------------------------------------------------------------------------------------------------ build

export function buildGraph(m: AuditModel, view: GView, f: GFilters, sel: { selected: string | null; showPath: boolean; showAffected: boolean }): GraphOut {
  const reach = reachability(m.pages, m.edges, m.stats);
  const confirmed = confirmedEdgeIds(m);
  const findingByEdge = new Map(m.findings.filter((x) => x.edgeId).map((x) => [x.edgeId!, x]));
  const start = m.pages[0]?.id;
  const expanded = new Set(f.expanded);
  const outEdges = new Map<string, EdgeRec[]>();
  for (const e of m.edges) (outEdges.get(e.source) || outEdges.set(e.source, []).get(e.source)!).push(e);
  const barriersOn = (sid: string) => m.findings.filter((x) => x.state === sid && x.status === 'confirmed').length;
  const s = sel.selected;
  const selState = !s ? null
    : s.startsWith('c:') ? m.edges.find((e) => `c:${e.id}` === s)?.source ?? null
    : s.startsWith('task:') ? m.findings.find((x) => `task:${x.id}` === s)?.state ?? null
    : s.startsWith('out:task:') ? m.findings.find((x) => `out:task:${x.id}` === s)?.state ?? null
    : s.startsWith('out:') ? s.slice(4)
    : m.pages.some((p) => p.id === s) ? s : null;
  const ctx: Ctx = { m, view, f, sel, reach, confirmed, findingByEdge, outEdges, barriersOn, start, expanded, selState };
  const { nodes, edges, hiddenCount, anchorOf, parentOf } = view === 'journey' ? journeyPart(ctx) : treePart(ctx);

  // Verified keyboard alternatives (deep audits): the route the keyboard can take instead.
  for (const fnd of m.findings) {
    const alt = fnd.alternative;
    if (!alt?.keyboard_completed || !Array.isArray(alt.route)) continue;
    for (const step of alt.route) {
      const a = step.from && anchorOf(step.from);
      const b = step.to && anchorOf(step.to);
      if (!a || !b || a === b) continue;
      edges.push({ id: `alt:${fnd.id}:${step.edge}`, source: a, target: b, style: 'alt', label: `alternative: ${short(step.label || '', 22)}` });
    }
  }

  // The state a node stands for (its route from the start, what it blocks).
  const stateOf = (n: GNode): string | null => {
    switch (n.data.kind) {
      case 'control': return n.data.edge!.source;
      case 'task': return n.data.finding!.state;
      case 'outcome': return n.data.anchorState ?? null;
      case 'group': return start ?? null;
      case 'more': return n.id.slice(5);
      default: return n.id;
    }
  };
  const chain = (id: string, into: Set<string>) => {
    for (let cur: string | undefined = id, g = 0; cur && g < 500; cur = parentOf.get(cur), g++) into.add(cur);
  };

  // Selection: route from the start, and what a barrier blocks.
  const selNode = sel.selected ? nodes.find((n) => n.id === sel.selected) : undefined;
  const pathStates = new Set<string>();
  const pathPairs = new Set<string>();
  if (selNode && sel.showPath) {
    const target = stateOf(selNode);
    const anchors: string[] = [];
    for (const st of target ? routeTo(m, target).states : []) { const a = anchorOf(st); if (a && !anchors.includes(a)) anchors.push(a); }
    // A step through a group node (site navigation) passes through the group.
    const arr: string[] = [];
    for (const a of anchors) {
      const prev = arr[arr.length - 1];
      const via = parentOf.get(a);
      if (prev && via && via !== prev && parentOf.get(via) === prev) arr.push(via);
      arr.push(a);
    }
    arr.forEach((x) => pathStates.add(x));
    for (let i = 0; i + 1 < arr.length; i++) pathPairs.add(`${arr[i]}>${arr[i + 1]}`);
    if (selNode.data.kind !== 'page' && selNode.data.kind !== 'view') {
      const from = parentOf.get(selNode.id) ?? (target ? anchorOf(target) : null);
      if (from) {
        // An outcome hangs on a task: the step into the task is on the route too.
        if (!pathStates.has(from) && parentOf.get(from)) pathPairs.add(`${parentOf.get(from)}>${from}`);
        pathStates.add(from);
        pathPairs.add(`${from}>${selNode.id}`);
      }
      pathStates.add(selNode.id);
    }
  }
  const affected = new Set<string>();
  if (selNode && sel.showAffected) {
    const into = selNode.data.kind === 'outcome' ? selNode.data.anchorState : selNode.id;
    const blockEdges = selNode.data.kind === 'control' ? (selNode.data.edges || []).map((e) => e.id)
      : selNode.data.kind === 'outcome' && selNode.data.edges?.length ? selNode.data.edges.map((e) => e.id)
      : m.edges.filter((e) => e.target === into && (confirmed.has(e.id) || e.keyboardOk === false)).map((e) => e.id);
    for (const eid of blockEdges) for (const st of restoredBy(m, eid)) { const a = anchorOf(st); if (a) affected.add(a); }
  }

  // Filters.
  const keep = new Set<string>(nodes.map((n) => n.id));
  if (f.barriersOnly) {
    const hot = new Set<string>();
    for (const n of nodes) if (n.data.reach === 'barrier' || (n.data.barriers || 0) > 0) hot.add(n.id);
    // Keep each barrier's route from the start for context (through any group node it hangs on).
    for (const id of [...hot]) {
      const n = nodes.find((x) => x.id === id)!;
      const sid = stateOf(n);
      if (sid && pageOf(m, sid)) for (const st of routeTo(m, sid).states) { const a = anchorOf(st); if (a) chain(a, hot); }
      if (sid && n.data.kind !== 'page' && n.data.kind !== 'view') { const a = anchorOf(sid); if (a) chain(a, hot); }
      chain(id, hot);
    }
    for (const id of [...keep]) if (!hot.has(id)) keep.delete(id);
  }
  let wfStates: Set<string> | null = null;
  if (f.workflow) {
    const fnd = m.findings.find((x) => x.id === f.workflow);
    if (fnd) {
      wfStates = new Set(routeTo(m, fnd.state).states.map((st) => anchorOf(st)).filter(Boolean) as string[]);
      for (const id of [...wfStates]) chain(id, wfStates);
      wfStates.add(`task:${fnd.id}`);
      chain(`task:${fnd.id}`, wfStates);
      for (const n of nodes) if (parentOf.get(n.id) === `task:${fnd.id}`) wfStates.add(n.id);
    }
  }
  const outNodes = nodes.filter((n) => keep.has(n.id)).map((n) => {
    const dimByMode = f.mode === 'keyboard' && (n.data.kind === 'page' || n.data.kind === 'view') ? !n.data.keyboard
      : f.mode === 'keyboard' && n.data.kind === 'control' ? n.data.reach === 'barrier' || n.data.reach === 'suspected' : false;
    const dimByWf = wfStates ? !wfStates.has(n.id) && !(n.data.kind === 'control' && wfStates.has(n.data.edge!.source)) : false;
    return { ...n, data: { ...n.data, dim: dimByMode || dimByWf, onPath: pathStates.has(n.id), affected: affected.has(n.id), selected: n.id === sel.selected } };
  });
  const outEdgesList = edges.filter((e) => keep.has(e.source) && keep.has(e.target)).map((e) => ({
    ...e,
    onPath: pathPairs.has(`${e.source}>${e.target}`),
    dim: f.mode === 'keyboard' && (e.style === 'barrier' || e.style === 'suspected'),
  }));
  return { nodes: outNodes, edges: outEdgesList, direction: view === 'journey' ? 'RIGHT' : 'DOWN', hiddenCount, reach };
}
