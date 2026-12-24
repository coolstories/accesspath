import '@xyflow/react/dist/base.css';
import {
  Background, BackgroundVariant, Controls, MiniMap, ReactFlow, ReactFlowProvider, useReactFlow, type Edge, type Node,
} from '@xyflow/react';
import {
  CircleCheck, Crosshair, LoaderCircle, Network, OctagonX, Route as RouteIcon, Search, Table2, TriangleAlert, X, CircleDashed,
  ExternalLink, Minus, Plus,
} from 'lucide-react';
import { useCallback, useEffect, useMemo, useRef, useState, type KeyboardEvent } from 'react';
import { shotUrl } from '../../lib/api';
import { type AuditModel, type EdgeRec, type Reach, confirmedEdgeIds, edgeReach, isRunning, restoredBy } from '../../lib/audit';
import { short } from '../../lib/format';
import { type GFilters, type GNode, type GView, type GraphOut, buildGraph, defaultExpanded, routeTo, topPage } from '../../lib/graph';
import { layout, type Positions } from '../../lib/layout';
import { usePref } from '../../lib/prefs';
import { navigate } from '../../lib/router';
import { FSTATUS, REACH, ReachBadge, Segmented, Shot, StatusBadge, Tooltip, FixBadge } from '../ui';

/** A node's status in words. A task says its own result (Inconclusive, Passed, …), the same words as everywhere else. */
const statusText = (d: { kind: string; reach: keyof typeof REACH; finding?: { status: keyof typeof FSTATUS } }) =>
  d.kind === 'task' && d.finding ? FSTATUS[d.finding.status].label : REACH[d.reach].label;
import { edgeTypes, markerFor, nodeTypes } from './nodes';

const VIEWS: { value: GView; label: string; title: string }[] = [
  { value: 'journey', label: 'Journeys', title: 'From the start page to the pages that matter for tasks and to each task outcome: site-wide links grouped, other branches collapsed, blocked steps and what they affect shown' },
  { value: 'structure', label: 'Structure', title: 'Pages and the menus, dialogs and panels found on them' },
  { value: 'access', label: 'Keyboard access', title: 'Every control checked, and whether a keyboard could use it' },
];

/** Group nodes opened by clicking them: collapsed branches. Site navigation and outcomes open with their own button. */
const isMore = (id: string) => id.startsWith('more:');

export function GraphView(props: { model: AuditModel; compact?: boolean; initialView?: GView; focus?: string | null }) {
  return <ReactFlowProvider><GraphInner {...props} /></ReactFlowProvider>;
}

function GraphInner({ model: m, compact, initialView, focus }: { model: AuditModel; compact?: boolean; initialView?: GView; focus?: string | null }) {
  const [view, setView] = usePref<GView>('graph-view-v2', initialView || 'journey');
  const [mode, setMode] = usePref<GFilters['mode']>('graph-mode', 'both');
  const [barriersOnly, setBarriersOnly] = usePref('graph-barriers-only', false);
  const [allLinks, setAllLinks] = usePref('graph-all-links', false);
  const [workflow, setWorkflow] = useState<string | null>(null);
  const [expanded, setExpanded] = useState<string[] | null>(null);
  const [selected, setSelected] = useState<string | null>(focus ?? null);
  const [showPath, setShowPath] = useState(true);
  const [showAffected, setShowAffected] = useState(true);
  const [table, setTable] = usePref('graph-table', false);
  const [pos, setPos] = useState<Positions>({});
  const [laying, setLaying] = useState(false);
  const userMoved = useRef(false);
  const pendingFit = useRef(false);
  const fitAnchor = useRef<string | null>(null); // the node just expanded or collapsed: kept in view when the whole graph cannot be

  const rf = useReactFlow();
  const running = isRunning(m);

  const exp = expanded ?? defaultExpanded(m);
  useEffect(() => { if (expanded === null && !running && m.findings.length) setExpanded(defaultExpanded(m)); }, [m.version, running]); // eslint-disable-line
  useEffect(() => { if (focus) setSelected(focus); }, [focus]);

  const filters: GFilters = { mode, barriersOnly, workflow, allLinks, expanded: exp };
  const g = useMemo(() => buildGraph(m, view, filters, { selected, showPath, showAffected }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [m.version, view, mode, barriersOnly, workflow, allLinks, exp.join(','), selected, showPath, showAffected]);

  // Layout: only when the set of nodes/edges changes; debounced while the audit is running.
  const shapeKey = `${view}|${g.nodes.map((n) => n.id).join(',')}|${g.edges.filter((e) => e.style !== 'alt').map((e) => e.id).join(',')}`;
  useEffect(() => {
    let alive = true;
    setLaying(true);
    const t = window.setTimeout(() => {
      layout(g.nodes, g.edges, g.direction).then((p) => {
        if (!alive) return;
        setPos(p);
        setLaying(false);
        pendingFit.current = !userMoved.current;
      }).catch(() => setLaying(false));
    }, running && Object.keys(pos).length ? 600 : 0);
    return () => { alive = false; window.clearTimeout(t); };
  }, [shapeKey]); // eslint-disable-line react-hooks/exhaustive-deps

  // Fit after React Flow has the new positions. If fitting everything would make labels unreadable (a wide site),
  // start at a readable zoom on the start page instead; the minimap and Fit button still show the whole graph.
  const canvasRef = useRef<HTMLDivElement>(null);
  const fitSmart = useCallback(() => {
    const box = canvasRef.current?.getBoundingClientRect();
    const ids = g.nodes.map((n) => n.id).filter((id) => pos[id]);
    if (!box || !ids.length) return;
    let x0 = Infinity; let y0 = Infinity; let x1 = -Infinity; let y1 = -Infinity;
    for (const n of g.nodes) {
      const p = pos[n.id];
      if (!p) continue;
      x0 = Math.min(x0, p.x); y0 = Math.min(y0, p.y); x1 = Math.max(x1, p.x + n.w); y1 = Math.max(y1, p.y + n.h);
    }
    // Room left for the graph: the count bar sits at the top and the legend at the bottom of the canvas.
    const TOP = 48; const BOTTOM = 56;
    const room = Math.max(120, box.height - TOP - BOTTOM);
    const zoom = Math.min(box.width / ((x1 - x0) * 1.12), room / ((y1 - y0) * 1.06));
    // Node text is 11.5-13px: below this zoom it is too small to read, so the view starts at a readable size instead.
    const READABLE = 0.8;
    if (zoom >= READABLE) {
      // From the laid-out positions, not React Flow's measurements (a node added this render is not measured yet).
      const z = Math.min(zoom, 1.1);
      rf.setViewport({ x: (box.width - (x1 - x0) * z) / 2 - x0 * z, y: TOP + (room - (y1 - y0) * z) / 2 - y0 * z, zoom: z }, { duration: 240 });
      return;
    }
    const z = 0.9;
    const anchor = fitAnchor.current ? g.nodes.find((n) => n.id === fitAnchor.current && pos[n.id]) : undefined;
    fitAnchor.current = null;
    if (anchor) {
      // After an expand or collapse: the node that was toggled, centred, at the same readable zoom.
      const ap = pos[anchor.id];
      rf.setViewport({ x: box.width / 2 - (ap.x + anchor.w / 2) * z, y: box.height / 2 - (ap.y + anchor.h / 2) * z, zoom: z }, { duration: 240 });
      return;
    }
    const start = g.nodes.find((n) => n.data.isStart && pos[n.id]) || g.nodes.find((n) => pos[n.id])!;
    const sp = pos[start.id];
    // Start node centred horizontally, near the top (DOWN) or left (RIGHT).
    const vx = g.direction === 'DOWN' ? box.width / 2 - (sp.x + start.w / 2) * z : 48 - sp.x * z;
    // RIGHT: start at the top of the graph (not centred on the start node), so the first branches are in view.
    const vy = g.direction === 'DOWN' ? TOP + 8 - sp.y * z : TOP + 8 - y0 * z;
    rf.setViewport({ x: vx, y: vy, zoom: z }, { duration: 240 });
  }, [g, pos, rf]);
  useEffect(() => {
    if (!pendingFit.current) return;
    pendingFit.current = false;
    const t = window.setTimeout(fitSmart, 30);
    return () => window.clearTimeout(t);
  }, [pos]); // eslint-disable-line react-hooks/exhaustive-deps

  // Expanding or collapsing re-fits the graph once it is laid out again (keeping the toggled node in view).
  const toggle = useCallback((id: string) => {
    const cur = expanded ?? defaultExpanded(m);
    userMoved.current = false;
    fitAnchor.current = id;
    setExpanded(cur.includes(id) ? cur.filter((x) => x !== id) : [...cur, id]);
  }, [expanded, m]);

  const nodes: Node[] = useMemo(() => g.nodes.map((n) => {
    const parentPos = pos[n.data.kind === 'control' ? n.data.edge!.source : n.data.page?.parent || ''];
    const p = pos[n.id] ?? (parentPos ? { x: parentPos.x, y: parentPos.y + 90 } : { x: 0, y: 0 });
    return {
      id: n.id, type: n.data.kind === 'control' ? 'control' : n.data.kind === 'more' ? 'more' : 'state', position: p, width: n.w, height: n.h,
      data: { ...n.data, dir: g.direction, onToggle: n.data.kind !== 'control' && n.data.kind !== 'task' ? toggle : undefined, expanded: exp.includes(n.id) },
      ariaLabel: ariaFor(n), draggable: false, connectable: false, selected: n.id === selected,
      style: { opacity: pos[n.id] ? 1 : 0, transition: 'opacity 150ms' },
    } as Node;
  }), [g, pos, selected, toggle, exp]); // eslint-disable-line react-hooks/exhaustive-deps

  const edges: Edge[] = useMemo(() => g.edges.map((e) => ({
    id: e.id, source: e.source, target: e.target, type: 'ap', focusable: false, selectable: false,
    markerEnd: markerFor(e.style, e.onPath), data: { style: e.style, label: e.label, onPath: e.onPath, dim: e.dim },
    zIndex: e.onPath ? 2 : e.style === 'barrier' || e.style === 'alt' ? 1 : 0,
  })), [g]);

  const selNode = g.nodes.find((n) => n.id === selected) || null;
  const centerOn = (id: string) => {
    userMoved.current = true;
    window.requestAnimationFrame(() => rf.fitView({ nodes: [{ id }], duration: 300, maxZoom: 1.1, padding: 0.6 }));
  };
  const selectNode = (id: string) => {
    let target = id;
    if (id.startsWith('c:') && !g.nodes.some((n) => n.id === id)) {
      // A control inside a collapsed page: switch to the keyboard-access view and expand that page.
      const e = m.edges.find((x) => `c:${x.id}` === id);
      if (e) {
        setView('access');
        setExpanded([...new Set([...exp, e.source])]);
      }
    } else if (!g.nodes.some((n) => n.id === id)) {
      target = topPage(m, id);
      setExpanded([...new Set([...exp, target])]);
      target = id;
    }
    setSelected(target);
    window.setTimeout(() => centerOn(target), 80);
  };

  const workflows = m.findings.filter((f) => f.isTask);
  const stateNodes = g.nodes.filter((n) => n.data.kind === 'page' || n.data.kind === 'view');
  const counts = {
    reachable: stateNodes.filter((n) => n.data.keyboard).length,
    notReachable: stateNodes.filter((n) => n.data.mouse && !n.data.keyboard).length,
  };

  const onViewChange = (v: GView) => { setView(v); userMoved.current = false; fitAnchor.current = null; };
  return (
    <div className="graph-shell">
      <div className="graph-toolbar" role="toolbar" aria-label="Graph controls">
        <Segmented label="Graph view" value={view} onChange={onViewChange} options={VIEWS.map((v) => ({ value: v.value, label: v.label, title: v.title }))} />
        <NodeSearch m={m} onPick={selectNode} />
        <Segmented label="Interaction mode" value={mode} onChange={setMode} options={[
          { value: 'both', label: 'Both' }, { value: 'mouse', label: 'Mouse' }, { value: 'keyboard', label: 'Keyboard' },
        ]} />
        <button type="button" className="btn sm" aria-pressed={barriersOnly} onClick={() => setBarriersOnly(!barriersOnly)}
          style={barriersOnly ? { borderColor: 'var(--danger)', color: 'var(--danger-text)' } : undefined}>
          <OctagonX size={14} aria-hidden />Barriers only
        </button>
        {workflows.length > 0 && (
          <label className="row" style={{ gap: 6 }}>
            <span className="sr-only">Workflow</span>
            <select className="select" style={{ height: 28, width: 150, fontSize: 12.5 }} value={workflow || ''} onChange={(e) => setWorkflow(e.target.value || null)}>
              <option value="">All workflows</option>
              {workflows.map((w) => <option key={w.id} value={w.id}>{short(w.name, 40)}</option>)}
            </select>
          </label>
        )}
        {!compact && view !== 'access' && (
          <button type="button" className="btn sm ghost" aria-pressed={allLinks} onClick={() => setAllLinks(!allLinks)} title="Show every link between pages, not only how each was first reached">
            <Network size={14} aria-hidden />{allLinks ? 'All links' : 'Tree links'}
          </button>
        )}
        <span className="spacer" />
        <button type="button" className="btn sm" aria-pressed={table} onClick={() => setTable(!table)}>
          {table ? <Network size={14} aria-hidden /> : <Table2 size={14} aria-hidden />}{table ? 'Graph' : 'Table'}
        </button>
      </div>
      <div className="graph-main">
        {table ? <GraphTable g={g} m={m} selected={selected} onSelect={(id) => setSelected(id)} onToggle={toggle} expanded={exp} /> : (
          <div className="graph-canvas" ref={canvasRef} onKeyDown={(e) => {
            // Enter or Space on a focused node opens it in the inspector (selection is controlled here, not by React Flow).
            if (e.key !== 'Enter' && e.key !== ' ') return;
            const el = (e.target as HTMLElement).closest('.react-flow__node') as HTMLElement | null;
            const nid = el?.dataset.id;
            if (nid) { e.preventDefault(); if (isMore(nid)) toggle(nid); else setSelected(nid); }
          }}>
            <ReactFlow
              nodes={nodes} edges={edges} nodeTypes={nodeTypes} edgeTypes={edgeTypes}
              nodesDraggable={false} nodesConnectable={false} edgesFocusable={false} nodesFocusable elementsSelectable
              minZoom={0.08} maxZoom={2} onlyRenderVisibleElements={g.nodes.length > 250}
              onNodeClick={(_, n) => (isMore(n.id) ? toggle(n.id) : setSelected(n.id))}
              onPaneClick={() => setSelected(null)}
              onMoveStart={(e) => { if (e) userMoved.current = true; }}
              onSelectionChange={({ nodes: ns }) => { if (ns.length === 1 && ns[0].id !== selected && !isMore(ns[0].id)) setSelected(ns[0].id); }}
              proOptions={{ hideAttribution: true }}
              ariaLabelConfig={{ 'node.a11yDescription.default': 'Press Enter or Space to inspect this item. Use the Table button for a list view of the same graph.' } as any}
              fitView
            >
              <Background variant={BackgroundVariant.Dots} gap={20} size={1.2} color="var(--dot)" />
              <MiniMap pannable zoomable ariaLabel="Graph overview" nodeStrokeWidth={0}
                nodeColor={(n) => {
                  const r = (n.data as any)?.reach;
                  return r === 'barrier' ? 'var(--danger)' : r === 'suspected' ? 'var(--warning)' : r === 'reachable' ? 'var(--success)' : 'var(--neutral)';
                }} maskColor="color-mix(in srgb, var(--bg) 70%, transparent)" />
              <Controls showInteractive={false} position="top-left" />
            </ReactFlow>
            <div className="graph-legend" aria-hidden>
              <span><CircleCheck size={13} className="ok" />Reached by keyboard</span>
              <span><OctagonX size={13} className="bad" />Barrier</span>
              <span><TriangleAlert size={13} className="warn" />Failed once</span>
              <span><CircleDashed size={13} className="faint" />Not checked</span>
              <span><i className="lg-line barrier" />Keyboard blocked</span>
              <span><i className="lg-line suspected" />Unconfirmed</span>
              <span><i className="lg-line alt" />Keyboard alternative</span>
              <span><i className="lg-line path" />Selected route</span>
            </div>
            <div className="graph-status" role="status">
              {laying ? <><LoaderCircle size={13} className="spin" aria-hidden />Arranging</> : (
                <><span className="num">{stateNodes.length}</span> {stateNodes.length === 1 ? 'page or view' : 'pages and views'} · <span className="num ok">{counts.reachable}</span> reached by keyboard
                  {counts.notReachable > 0 && <> · <span className="num bad">{counts.notReachable}</span> mouse only</>}
                  {g.hiddenCount > 0 && <> · <span className="num">{g.hiddenCount}</span> collapsed</>}</>
              )}
            </div>
            {g.nodes.length === 0 && <div className="graph-empty">{running ? 'The first page is loading…' : barriersOnly ? 'No barriers in this audit.' : 'Nothing was mapped.'}</div>}
          </div>
        )}
        {selNode && (
          <Inspector m={m} n={selNode} onClose={() => setSelected(null)} onSelect={selectNode} onToggle={toggle} expanded={exp}
            showPath={showPath} setShowPath={setShowPath} showAffected={showAffected} setShowAffected={setShowAffected} />
        )}
      </div>
    </div>
  );
}

function ariaFor(n: GNode): string {
  const d = n.data;
  if (d.kind === 'group') return `Group: ${d.label}, ${d.sub}. ${REACH[d.reach].label}.${d.hidden ? ` ${d.hidden} links collapsed.` : ''}`;
  if (d.kind === 'outcome') return `Downstream outcome. ${d.label}. ${d.sub}.`;
  if (d.kind === 'more') return `Collapsed branch: ${d.label}. ${d.sub}.`;
  const what = d.kind === 'page' ? 'Page' : d.kind === 'view' ? 'In-page view' : d.kind === 'task' ? 'Task' : 'Control';
  const counts = d.kind === 'page' || d.kind === 'view' ? `. ${d.ok || 0} controls work by keyboard, ${d.barriers || 0} barriers` : '';
  return `${what}: ${d.label}. ${statusText(d)}${counts}.`;
}

function NodeSearch({ m, onPick }: { m: AuditModel; onPick: (id: string) => void }) {
  const [q, setQ] = useState('');
  const [open, setOpen] = useState(false);
  const [i, setI] = useState(0);
  const items = useMemo(() => {
    const t = q.trim().toLowerCase();
    if (!t) return [];
    const pages = m.pages.filter((p) => `${p.label} ${p.path} ${p.title}`.toLowerCase().includes(t)).slice(0, 8)
      .map((p) => ({ id: p.id, label: p.label, sub: p.path, kind: p.kind }));
    const ctl = m.edges.filter((e) => e.label.toLowerCase().includes(t)).slice(0, 8)
      .map((e) => ({ id: `c:${e.id}`, label: `“${short(e.label, 36)}”`, sub: m.pages.find((p) => p.id === e.source)?.label || '', kind: 'control' }));
    return [...pages, ...ctl];
  }, [q, m.version]); // eslint-disable-line react-hooks/exhaustive-deps
  const pick = (id: string) => { onPick(id); setOpen(false); setQ(''); };
  const onKey = (e: KeyboardEvent) => {
    if (e.key === 'ArrowDown') { e.preventDefault(); setI((x) => Math.min(items.length - 1, x + 1)); setOpen(true); }
    if (e.key === 'ArrowUp') { e.preventDefault(); setI((x) => Math.max(0, x - 1)); }
    if (e.key === 'Enter' && items[i]) { e.preventDefault(); pick(items[i].id); }
    if (e.key === 'Escape') { setOpen(false); }
  };
  return (
    <div className="graph-search">
      <Search size={14} aria-hidden />
      <input className="input" role="combobox" aria-expanded={open && items.length > 0} aria-controls="graph-search-list"
        aria-activedescendant={open && items[i] ? `gs-${i}` : undefined} aria-autocomplete="list" aria-label="Find a page or control"
        placeholder="Find a page or control" value={q}
        onChange={(e) => { setQ(e.target.value); setOpen(true); setI(0); }} onKeyDown={onKey} onBlur={() => window.setTimeout(() => setOpen(false), 150)} onFocus={() => setOpen(true)} />
      {open && items.length > 0 && (
        <ul id="graph-search-list" role="listbox" aria-label="Matches">
          {items.map((it, k) => (
            <li key={it.id} id={`gs-${k}`} role="option" aria-selected={k === i} onMouseDown={(e) => { e.preventDefault(); pick(it.id); }}>
              <span className="badge plain" style={{ height: 18, fontSize: 11 }}>{it.kind === 'control' ? 'Control' : it.kind === 'view' ? 'View' : 'Page'}</span>
              <span className="grow ellipsis">{it.label}</span><span className="faint ellipsis" style={{ maxWidth: 90, fontSize: 12 }}>{it.sub}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function Inspector({ m, n, onClose, onSelect, onToggle, expanded, showPath, setShowPath, showAffected, setShowAffected }: {
  m: AuditModel; n: GNode; onClose: () => void; onSelect: (id: string) => void; onToggle: (id: string) => void; expanded: string[];
  showPath: boolean; setShowPath: (v: boolean) => void; showAffected: boolean; setShowAffected: (v: boolean) => void;
}) {
  const d = n.data;
  const confirmed = confirmedEdgeIds(m);
  const isState = d.kind === 'page' || d.kind === 'view';
  const stateId = d.kind === 'control' ? d.edge!.source : d.kind === 'task' ? d.finding!.state : d.kind === 'outcome' ? d.anchorState || '' : d.kind === 'group' ? '' : n.id;
  const page = m.pages.find((p) => p.id === stateId);
  const route = stateId ? routeTo(m, stateId) : { states: [], edges: [] };
  const outs = m.edges.filter((e) => e.source === stateId);
  const findings = d.kind === 'control' ? m.findings.filter((f) => (d.edges || []).some((e) => e.id === f.edgeId))
    : d.kind === 'task' ? [d.finding!]
    : d.kind === 'outcome' ? m.findings.filter((f) => (d.edges || []).some((e) => e.id === f.edgeId) || n.id === `out:task:${f.id}`)
    : d.kind === 'group' ? [] : m.findings.filter((f) => f.state === stateId && f.status !== 'passed');
  const restores = d.kind === 'control' ? [...new Set((d.edges || []).flatMap((e) => restoredBy(m, e.id)))]
    : d.kind === 'outcome' ? d.outcome?.pages || [] : d.kind === 'group' ? []
    : m.edges.filter((e) => e.target === n.id && (confirmed.has(e.id) || e.keyboardOk === false)).flatMap((e) => restoredBy(m, e.id));
  const kindLabel = d.kind === 'page' ? 'Page' : d.kind === 'view' ? 'In-page view' : d.kind === 'task' ? 'Task'
    : d.kind === 'group' ? 'Group of repeated links' : d.kind === 'outcome' ? 'Downstream outcome' : 'Control';
  const open = expanded.includes(n.id);
  const pageLabel = (id: string) => m.pages.find((p) => p.id === id)?.label || id;
  const goFinding = (fid: string) => navigate(`/audits/${m.id}/findings?f=${encodeURIComponent(fid)}`);
  return (
    <aside className="inspector" aria-label={`${kindLabel} details`}>
      <div className="ih">
        <div className="grow">
          <div className="faint" style={{ fontSize: 12 }}>{kindLabel}</div>
          <h2>{d.label}</h2>
        </div>
        <button type="button" className="btn ghost sm icon" onClick={onClose} aria-label="Close details"><X size={14} aria-hidden /></button>
      </div>
      <div className="isec">
        <div className="row" style={{ flexWrap: 'wrap' }}>
          {d.kind === 'task' && d.finding ? <StatusBadge status={d.finding.status} /> : <ReachBadge reach={d.reach} />}
          {isState && <span className={`badge ${d.mouse ? 'plain' : 'warning'}`}>Mouse {d.mouse ? 'reaches it' : 'did not reach'}</span>}
          {isState && <span className={`badge ${d.keyboard ? 'success' : 'danger'}`}>Keyboard {d.keyboard ? 'reaches it' : 'cannot reach'}</span>}
        </div>
        {d.kind !== 'group' && d.kind !== 'outcome' && page && <div className="mono faint ellipsis" style={{ marginTop: 8 }} title={page.url}>{page.url}</div>}
        <div className="row" style={{ marginTop: 10, flexWrap: 'wrap' }}>
          {d.kind !== 'group' && <button type="button" className="btn sm" aria-pressed={showPath} onClick={() => setShowPath(!showPath)}><RouteIcon size={14} aria-hidden />Route from start</button>}
          {(d.kind === 'group' || d.kind === 'outcome') && d.canToggle && (
            <button type="button" className="btn sm" aria-expanded={open} onClick={() => onToggle(n.id)}>
              {open ? <Minus size={14} aria-hidden /> : <Plus size={14} aria-hidden />}
              {open ? 'Collapse in the graph' : `Show ${d.hidden || 0} more in the graph`}
            </button>
          )}
          {restores.length > 0 && (
            <button type="button" className="btn sm" aria-pressed={showAffected} onClick={() => setShowAffected(!showAffected)}><Crosshair size={14} aria-hidden />What this blocks</button>
          )}
        </div>
      </div>
      {d.kind === 'control' && d.edge && (
        <div className="isec">
          <h3>What happened</h3>
          <dl className="kv" style={{ gridTemplateColumns: '84px 1fr' }}>
            <dt>Action</dt><dd>{d.edge.how === 'hover' ? 'Hover' : 'Click'} · {d.edge.role || 'element'}</dd>
            <dt>Mouse</dt><dd className={d.edge.pointerOk ? 'ok' : 'bad'}>{d.edge.pointerOk ? (d.edge.kind === 'navigate' ? 'Went to another page' : d.edge.kind === 'reveal' ? 'Opened new content' : 'Changed the page') : 'No effect'}</dd>
            <dt>Keyboard</dt><dd className={d.edge.keyboardOk ? 'ok' : d.edge.keyboardOk === false ? 'bad' : 'faint'}>{d.edge.keyboardOk ? 'Same result' : d.edge.keyboardOk === false ? 'Could not do it' : 'Not checked'}</dd>
            {d.edge.note && <><dt>Evidence</dt><dd className="muted">{d.edge.note}</dd></>}
            {(d.edges || []).length > 1 && <><dt>Similar</dt><dd className="muted">{(d.edges || []).map((e) => `“${short(e.label, 16)}”`).join(', ')}</dd></>}
          </dl>
          {restores.length > 0 && (
            <div className="alert info" style={{ marginTop: 10 }}>
              <RouteIcon size={15} aria-hidden /><span>Fixing this makes <b>{restores.length}</b> more {restores.length === 1 ? 'page or view' : 'pages and views'} reachable by keyboard.</span>
            </div>
          )}
        </div>
      )}
      {d.kind === 'group' && d.members && (
        <div className="isec">
          <h3>Links found on most pages <span className="faint">{d.members.length}</span></h3>
          <p className="muted" style={{ fontSize: 12.5, marginTop: 0 }}>{d.sub}. Drawn once here, not as an edge from every page.</p>
          <div className="ctl-list">
            {d.members.map((mem) => {
              const r = memberReach(mem.edges, confirmed);
              return (
                <button key={mem.id} type="button" onClick={() => onSelect(mem.id)}>
                  <span className={reachCls(r)} style={{ display: 'flex' }}>{REACH[r].icon}</span>
                  <span className="grow ellipsis">{short(mem.label, 40)}</span><span className="faint">on {mem.pages} pages</span>
                </button>
              );
            })}
          </div>
        </div>
      )}
      {d.kind === 'outcome' && d.outcome && (
        <div className="isec">
          <h3>What a keyboard user loses</h3>
          {(d.edges || []).length > 0 && (
            <p className="muted" style={{ fontSize: 12.5, marginTop: 0 }}>Because the keyboard cannot use {(d.edges || []).map((e) => `“${short(e.label, 30)}”`).join(', ')} (confirmed).</p>
          )}
          <dl className="kv" style={{ gridTemplateColumns: '84px 1fr' }}>
            <dt>Tasks</dt>
            <dd>{d.outcome.tasks.length ? d.outcome.tasks.map((t, i) => (
              <span key={t.id}>{i > 0 && ', '}{m.findings.some((f) => f.id === t.id && f.isTask)
                ? <button type="button" className="btn ghost sm" style={{ padding: 0, height: 'auto' }} onClick={() => onSelect(`task:${t.id}`)}>{short(t.name, 50)}</button>
                : short(t.name, 50)}</span>)) : <span className="faint">None found</span>}</dd>
            <dt>Choices</dt>
            <dd>{d.outcome.choices.length ? d.outcome.choices.map((c, i) => (
              <div key={i}>{c.control ? <b>{c.control}</b> : null}{c.options.length ? `: ${c.options.join(', ')}` : ''}</div>)) : <span className="faint">None found</span>}</dd>
            <dt>Pages</dt>
            <dd>{d.outcome.pages.length ? d.outcome.pages.map((pid, i) => (
              <span key={pid}>{i > 0 && ', '}<button type="button" className="btn ghost sm" style={{ padding: 0, height: 'auto' }} onClick={() => onSelect(pid)}>{short(pageLabel(pid), 40)}</button></span>))
              : <span className="faint">None</span>}</dd>
          </dl>
          <p className="faint" style={{ fontSize: 12, marginTop: 8 }}>Pages: reached by mouse only through the blocked step. Choices: from the impact analysis of the tasks above.</p>
        </div>
      )}
      {isState && page?.shot && (
        <div className="isec"><h3>What it looked like</h3><Shot src={shotUrl(m.id, page.shot)} alt={`Screenshot of ${d.label}`} className="thumb" /></div>
      )}
      {route.edges.length > 0 && (
        <div className="isec">
          <h3>How a person gets here <span className="faint">{route.edges.length} step{route.edges.length === 1 ? '' : 's'}</span></h3>
          <ol className="route">
            {route.edges.map((e) => {
              const r = edgeReach(m, e, confirmed);
              return (
                <li key={e.id}>
                  <span className={r === 'barrier' ? 'bad' : r === 'reachable' ? 'ok' : r === 'suspected' ? 'warn' : 'faint'} style={{ display: 'flex', paddingTop: 2 }}>{REACH[r].icon}</span>
                  <span>{e.how === 'hover' ? 'Hover' : 'Click'} “{short(e.label, 40)}” <span className="faint">on {m.pages.find((p) => p.id === e.source)?.label}</span></span>
                </li>
              );
            })}
          </ol>
        </div>
      )}
      {findings.length > 0 && (
        <div className="isec">
          <h3>Findings</h3>
          <div className="col">
            {findings.map((f) => (
              <button key={f.id} type="button" className="list-item" style={{ padding: '8px 0', borderBottom: 0 }} onClick={() => goFinding(f.id)}>
                <div className="grow"><div className="t">{f.title}</div><div className="row" style={{ marginTop: 4 }}><StatusBadge status={f.status} />
                  {m.fixes[f.id] && <FixBadge kind={m.fixes[f.id].verified ? 'browser_verified' : 'unverified'} />}</div></div>
                <ExternalLink size={14} aria-hidden className="faint" />
              </button>
            ))}
          </div>
        </div>
      )}
      {isState && outs.length > 0 && (
        <div className="isec">
          <h3>Controls checked here <span className="faint">{outs.length}</span></h3>
          <div className="ctl-list">
            {outs.slice(0, 40).map((e) => {
              const r = edgeReach(m, e, confirmed);
              return (
                <Tooltip key={e.id} text={e.note || REACH[r].label}>
                  <button type="button" onClick={() => onSelect(`c:${e.id}`)}>
                    <span className={r === 'barrier' ? 'bad' : r === 'reachable' ? 'ok' : r === 'suspected' ? 'warn' : 'faint'} style={{ display: 'flex' }}>{REACH[r].icon}</span>
                    <span className="grow ellipsis">“{short(e.label, 44)}”</span><span className="faint">{e.how}</span>
                  </button>
                </Tooltip>
              );
            })}
            {outs.length > 40 && <span className="faint" style={{ padding: 6 }}>and {outs.length - 40} more (see the table view)</span>}
          </div>
        </div>
      )}
      {d.kind === 'task' && d.finding && (
        <div className="isec">
          <h3>Task result</h3>
          <dl className="kv" style={{ gridTemplateColumns: '84px 1fr' }}>
            <dt>Mouse</dt><dd className={d.finding.standardCompleted ? 'ok' : 'bad'}>{d.finding.standardCompleted ? 'Completed' : 'Did not complete'}</dd>
            <dt>Keyboard</dt><dd className={d.finding.keyboardCompleted ? 'ok' : 'bad'}>{d.finding.keyboardCompleted ? 'Completed' : 'Did not complete'}</dd>
          </dl>
          <p className="muted" style={{ marginTop: 8, fontSize: 12.5 }}>{d.finding.reason}</p>
        </div>
      )}
    </aside>
  );
}

function memberReach(es: EdgeRec[], confirmed: Set<string>): Reach {
  if (es.some((e) => e.keyboardOk === true)) return 'reachable';
  if (es.some((e) => confirmed.has(e.id))) return 'barrier';
  if (es.length && es.every((e) => e.keyboardOk === false)) return 'suspected';
  return 'unknown';
}

function reachCls(r: Reach): string {
  return r === 'barrier' ? 'bad' : r === 'reachable' ? 'ok' : r === 'suspected' ? 'warn' : 'faint';
}

/** The same graph as a table: pages and views, the groups (site navigation, collapsed branches) with the same
 *  expand and collapse, and every blocked or unconfirmed transition with what it affects. */
export function GraphTable({ m, g, selected, onSelect, onToggle, expanded }: {
  m: AuditModel; g: GraphOut; selected: string | null; onSelect: (id: string) => void; onToggle: (id: string) => void; expanded: string[];
}) {
  const rows = g.nodes.filter((n) => n.data.kind === 'page' || n.data.kind === 'view');
  const groups = g.nodes.filter((n) => n.data.kind === 'group' || n.data.kind === 'more' || n.data.kind === 'outcome');
  const nav = g.nodes.find((n) => n.data.kind === 'group');
  const byId = new Map(m.pages.map((p) => [p.id, p]));
  const nodeById = new Map(g.nodes.map((n) => [n.id, n]));
  const confirmed = confirmedEdgeIds(m);
  const problems = g.edges.filter((e) => e.style === 'barrier' || e.style === 'suspected');
  // Outcome nodes are `out:<blocked state>` and `out:task:<id>`: the target of the blocked step with a prefix.
  const outcomeFor = (target: string) => nodeById.get(`out:${target}`);
  const nameOf = (id: string) => nodeById.get(id)?.data.label || byId.get(id)?.label || id;
  const rowBtn = (id: string, text: string) => (
    <button type="button" className="btn ghost sm" style={{ padding: 0, height: 'auto', color: 'var(--text)' }} onClick={(e) => { e.stopPropagation(); onSelect(id); }}>{text}</button>
  );
  return (
    <div className="graph-canvas graph-table" style={{ overflow: 'auto', padding: 12 }}>
      <div className="table-wrap">
        <table className="t">
          <caption className="sr-only">Pages and in-page views found, with mouse and keyboard reachability</caption>
          <thead><tr><th scope="col">Page or view</th><th scope="col">Path</th><th scope="col">Found from</th><th scope="col">Mouse</th><th scope="col">Keyboard</th><th scope="col">Controls (ok / failed)</th><th scope="col">Barriers</th></tr></thead>
          <tbody>
            {rows.map((n) => {
              const p = n.data.page!;
              return (
                <tr key={n.id} className="clickable" aria-selected={selected === n.id} onClick={() => onSelect(n.id)}>
                  <th scope="row" style={{ fontWeight: 500, textAlign: 'left', padding: '0 12px' }}>
                    {rowBtn(n.id, `${p.kind === 'view' ? '↳ ' : ''}${short(p.label, 60)}`)}
                  </th>
                  <td className="mono faint">{short(p.path, 40)}</td>
                  <td className="faint">{p.parent ? short(byId.get(p.parent)?.label || '', 30) : 'Start'}</td>
                  <td>{n.data.mouse ? <span className="ok">Reaches</span> : <span className="faint">No</span>}</td>
                  <td>{n.data.keyboard ? <span className="ok">Reaches</span> : <span className="bad">Cannot reach</span>}</td>
                  <td className="num"><span className="ok">{n.data.ok || 0}</span> / <span className={(n.data.fail || 0) ? 'bad' : 'faint'}>{n.data.fail || 0}</span></td>
                  <td className="num">{n.data.barriers ? <span className="bad">{n.data.barriers}</span> : <span className="faint">0</span>}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {rows.length === 0 && <p className="muted" style={{ padding: 16 }}>No pages to list.</p>}
      {groups.length > 0 && (
        <div className="table-wrap" style={{ marginTop: 16 }}>
          <table className="t">
            <caption>Groups and collapsed branches</caption>
            <thead><tr><th scope="col">Group</th><th scope="col">Attached to</th><th scope="col">Contains</th><th scope="col">Keyboard</th><th scope="col">Shown in the graph</th></tr></thead>
            <tbody>
              {groups.map((n) => {
                const d = n.data;
                const parent = g.edges.find((e) => e.target === n.id)?.source;
                const open = expanded.includes(n.id);
                return (
                  <tr key={n.id} aria-selected={selected === n.id}>
                    <th scope="row" style={{ fontWeight: 500, textAlign: 'left', padding: '0 12px' }}>
                      {d.kind === 'more' ? d.label : rowBtn(n.id, d.label)}
                    </th>
                    <td className="faint">{parent ? short(nameOf(parent), 30) : 'Start'}</td>
                    <td className="muted">{d.sub}</td>
                    <td>{d.kind === 'more' ? <span className="faint">—</span> : <span className={reachCls(d.reach)}>{d.kind === 'outcome' ? 'Unavailable' : statusText(d)}</span>}</td>
                    <td>
                      {d.canToggle && ((d.hidden || 0) > 0 || open) ? (
                        <button type="button" className="btn sm" aria-expanded={open} onClick={() => onToggle(n.id)}>
                          {open ? <Minus size={13} aria-hidden /> : <Plus size={13} aria-hidden />}{open ? 'Collapse' : `Expand (${d.hidden})`}
                        </button>
                      ) : <span className="faint">All shown</span>}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
      {nav?.data.members && (
        <div className="table-wrap" style={{ marginTop: 16 }}>
          <table className="t">
            <caption>Site navigation: links found on most pages ({nav.data.sub})</caption>
            <thead><tr><th scope="col">Links to</th><th scope="col">Path</th><th scope="col">Found on</th><th scope="col">Keyboard</th></tr></thead>
            <tbody>
              {nav.data.members.map((mem) => {
                const r = memberReach(mem.edges, confirmed);
                return (
                  <tr key={mem.id} aria-selected={selected === mem.id}>
                    <th scope="row" style={{ fontWeight: 500, textAlign: 'left', padding: '0 12px' }}>{rowBtn(mem.id, short(mem.label, 60))}</th>
                    <td className="mono faint">{short(mem.path, 40)}</td>
                    <td className="num">{mem.pages} pages</td>
                    <td><span className={reachCls(r)}>{REACH[r].label}</span></td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
      <div className="table-wrap" style={{ marginTop: 16 }}>
        <table className="t">
          <caption>Blocked and unconfirmed steps</caption>
          <thead><tr><th scope="col">From</th><th scope="col">To</th><th scope="col">Status</th><th scope="col">Step</th><th scope="col">Affects</th></tr></thead>
          <tbody>
            {problems.map((e) => {
              const o = e.style === 'barrier' ? outcomeFor(e.target) : undefined;
              return (
                <tr key={e.id}>
                  <td>{short(nameOf(e.source), 40)}</td>
                  <th scope="row" style={{ fontWeight: 500, textAlign: 'left', padding: '0 12px' }}>{rowBtn(e.target, short(nameOf(e.target), 50))}</th>
                  <td>{e.style === 'barrier' ? <span className="bad">Keyboard blocked (confirmed)</span> : <span className="warn">Unconfirmed</span>}</td>
                  <td className="muted">{e.label || '—'}</td>
                  <td>{o ? rowBtn(o.id, `${o.data.label} · ${o.data.sub}`) : <span className="faint">—</span>}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
        {problems.length === 0 && <p className="muted" style={{ padding: 12 }}>No blocked or unconfirmed steps in this view.</p>}
      </div>
    </div>
  );
}
