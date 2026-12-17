import { useMemo, useRef, useState, type KeyboardEvent } from 'react';
import type { Journey, JourneyNode, JourneyStatus } from '../types';

const W = 180;
const H = 54;
const GAP_X = 18;
const GAP_Y = 64;
const PAD = 16;

export const STATUS_LABEL: Record<JourneyStatus, string> = {
  works: 'Works with the keyboard',
  blocked: 'Blocked for keyboard users (confirmed)',
  blocked_upstream: 'Blocked: only reachable through a blocked page',
  broken: 'Not completed with the mouse either',
  unknown: 'Not established',
};

const STATUS_SHORT: Record<JourneyStatus, string> = {
  works: '✓ works',
  blocked: '✕ blocked',
  blocked_upstream: '✕ behind a block',
  broken: '– mouse fails too',
  unknown: '? not established',
};

export interface Placed extends JourneyNode {
  x: number;
  y: number;
  layer: number;
  index: number;
}

/** Top-down layered layout: layer = depth in the journey tree (home at the top); within a layer, nodes follow their
 * parent's order, so each subtree stays together. Deterministic, no layout library. */
export function layoutJourney(journey: Journey): Placed[] {
  const byParent: Record<string, JourneyNode[]> = {};
  const ids = new Set(journey.nodes.map((n) => n.id));
  const roots: JourneyNode[] = [];
  for (const n of journey.nodes) {
    if (n.parent && ids.has(n.parent) && n.parent !== n.id) (byParent[n.parent] ??= []).push(n);
    else roots.push(n);
  }
  const layers: JourneyNode[][] = [];
  const layerOf: Record<string, number> = {};
  let level = roots;
  const seen = new Set<string>();
  for (let depth = 0; level.length > 0 && depth < 40; depth++) {
    const fresh = level.filter((n) => !seen.has(n.id));
    fresh.forEach((n) => { seen.add(n.id); layerOf[n.id] = depth; });
    if (fresh.length) layers.push(fresh);
    // Pages before tasks among siblings, so navigation reads left to right.
    level = fresh.flatMap((n) => [...(byParent[n.id] ?? [])].sort((a, b) => (a.kind === b.kind ? 0 : a.kind === 'page' ? -1 : 1)));
  }
  const widest = Math.max(1, ...layers.map((l) => l.length));
  const totalW = widest * (W + GAP_X) - GAP_X;
  const out: Placed[] = [];
  layers.forEach((layer, li) => {
    const rowW = layer.length * (W + GAP_X) - GAP_X;
    const x0 = PAD + (totalW - rowW) / 2;
    layer.forEach((n, i) => out.push({ ...n, layer: li, index: i, x: x0 + i * (W + GAP_X), y: PAD + li * (H + GAP_Y) }));
  });
  return out;
}

function wrap(text: string, max = 24): string[] {
  const words = text.split(/\s+/);
  const lines: string[] = [];
  let cur = '';
  for (const w of words) {
    if ((cur + ' ' + w).trim().length > max && cur) { lines.push(cur); cur = w; } else cur = (cur + ' ' + w).trim();
  }
  if (cur) lines.push(cur);
  if (lines.length > 2) return [lines[0], lines[1].slice(0, max - 1) + '…'];
  return lines;
}

interface Props {
  journey: Journey;
  selected: string;
  onSelect: (id: string) => void;
}

/**
 * The journey map: pages and tasks, coloured by what a keyboard user can do (with a text label too, never colour
 * alone). One tab stop (roving tabindex): Left/Right move within a row, Up goes to the parent, Down to the first child,
 * Home/End to the first/last node. The same content is listed as text by JourneyList.
 */
export function JourneyMap({ journey, selected, onSelect }: Props) {
  const nodes = useMemo(() => layoutJourney(journey), [journey]);
  const byId = useMemo(() => Object.fromEntries(nodes.map((n) => [n.id, n])), [nodes]);
  const refs = useRef<Record<string, SVGGElement | null>>({});
  const [focused, setFocused] = useState(false);
  const width = Math.max(...nodes.map((n) => n.x + W), 900) + PAD;
  const height = Math.max(...nodes.map((n) => n.y + H), 100) + PAD + 34;
  const cur = byId[selected] ?? nodes[0];

  function move(e: KeyboardEvent<SVGGElement>) {
    if (!cur) return;
    let next: Placed | undefined;
    const row = nodes.filter((n) => n.layer === cur.layer);
    switch (e.key) {
      case 'ArrowRight': next = row.find((n) => n.index === cur.index + 1); break;
      case 'ArrowLeft': next = row.find((n) => n.index === cur.index - 1); break;
      case 'ArrowUp': next = cur.parent ? byId[cur.parent] : undefined; break;
      case 'ArrowDown': next = nodes.find((n) => n.parent === cur.id); break;
      case 'Home': next = nodes[0]; break;
      case 'End': next = nodes[nodes.length - 1]; break;
      default: return;
    }
    e.preventDefault();
    if (next) {
      onSelect(next.id);
      refs.current[next.id]?.focus();
    }
  }

  const counts = journey.summary ?? {};
  return (
    <div className={`graph-wrap journey-wrap${focused ? ' focus-within' : ''}`}>
      <svg width="100%" viewBox={`0 0 ${width} ${height}`} style={{ maxWidth: width, display: 'block', margin: '0 auto' }}
        className="journey" role="group"
        aria-label={`Journey map: ${nodes.length} pages and tasks; ${counts.works ?? 0} work, ${(counts.blocked ?? 0) + (counts.blocked_upstream ?? 0)} blocked, ${counts.broken ?? 0} fail with the mouse too, ${counts.unknown ?? 0} not established. Arrow keys move between them.`}>
        <g aria-hidden="true">
          {journey.edges.map((e, i) => {
            const a = byId[e.source], b = byId[e.target];
            if (!a || !b) return null;
            const down = b.y > a.y;
            const x1 = a.x + W / 2, y1 = down ? a.y + H : a.y, x2 = b.x + W / 2, y2 = down ? b.y : b.y + H;
            const hl = e.source === cur?.id || e.target === cur?.id;
            return <line key={i} x1={x1} y1={y1} x2={x2} y2={y2}
              className={`jedge${e.tree ? '' : ' jedge-extra'}${e.keyboard === false ? ' jedge-mouse' : ''}${hl ? ' hl' : ''}`} />;
          })}
        </g>
        {nodes.map((n) => {
          const isSel = n.id === cur?.id;
          const lines = wrap(n.name);
          return (
            <g key={n.id} ref={(el) => { refs.current[n.id] = el; }} transform={`translate(${n.x},${n.y})`}
              className={`jnode j-${n.status} j-${n.kind}${isSel ? ' selected' : ''}`}
              role="button" aria-pressed={isSel} tabIndex={isSel ? 0 : -1}
              aria-label={`${n.kind === 'page' ? 'Page' : 'Task'} ${n.name}: ${STATUS_LABEL[n.status]}${n.fix?.verified ? '; verified fix available' : ''}`}
              onClick={() => onSelect(n.id)} onKeyDown={move} onFocus={() => setFocused(true)} onBlur={() => setFocused(false)}>
              <rect width={W} height={H} rx="8" />
              {lines.map((l, i) => <text key={i} x={W / 2} y={lines.length === 1 ? 24 : 17 + i * 15} textAnchor="middle" className="jname">{l}</text>)}
              <text x={W / 2} y={H - 8} textAnchor="middle" className="jstatus">{STATUS_SHORT[n.status]}{n.fix?.verified ? ' · fix ✓' : ''}</text>
            </g>
          );
        })}
        <g aria-hidden="true" transform={`translate(${PAD},${height - 22})`} className="legend">
          {(['works', 'blocked', 'broken', 'unknown'] as JourneyStatus[]).map((s, i) => (
            <g key={s} transform={`translate(${i * 175},0)`} className={`jnode j-${s}`}>
              <rect width="22" height="14" rx="3" />
              <text x="28" y="11">{STATUS_SHORT[s].replace(/^\S+\s/, '')}</text>
            </g>
          ))}
          <g transform="translate(700,0)">
            <line x1="0" y1="7" x2="22" y2="7" className="jedge jedge-mouse" />
            <text x="28" y="11">route needs a mouse</text>
          </g>
        </g>
      </svg>
    </div>
  );
}

export function JourneyDetails({ node, explorationId }: { node: JourneyNode | undefined; explorationId: string }) {
  if (!node) return null;
  const fix = node.fix;
  return (
    <section className="state-details" aria-labelledby="journey-details-h">
      <h2 id="journey-details-h">{node.name}</h2>
      <p className={`jbadge j-${node.status}`}>{STATUS_LABEL[node.status]}</p>
      <dl className="kv">
        <dt>{node.kind === 'page' ? 'Page' : 'Task on'}</dt><dd className="mono">{node.path}</dd>
        <dt>Why</dt><dd>{node.reason}</dd>
        {node.finding?.title && <><dt>Finding</dt><dd>{node.finding.title}{node.finding.wcag?.length ? ` (WCAG ${node.finding.wcag.join(', ')})` : ''}</dd></>}
        {node.routes && node.routes.length > 0 && <><dt>Ways in</dt><dd><ul className="routes">
          {node.routes.map((r, i) => <li key={i}>'{r.label}' on {r.from_name}: {r.keyboard ? 'works with the keyboard' : 'needs a mouse'}</li>)}
        </ul></dd></>}
        {node.alternative?.name && <><dt>Keyboard alternative</dt><dd>{node.alternative.name}{node.alternative.keyboard_completed ? (node.alternative.outcome_preserved ? ' (same outcome)' : ' (outcome differs)') : ' (not completed with the keyboard)'}</dd></>}
      </dl>
      {node.status === 'blocked' && (
        fix?.verified ? (
          <div>
            <h3>Verified fix</h3>
            <p className="small">The fix was applied in an isolated copy and both agents re-ran the task: the barrier was gone and
              the site's other passing tasks still passed.</p>
            {fix.overlay?.suggested_source_change && <p><strong>Change to make:</strong> {fix.overlay.suggested_source_change}</p>}
            {fix.overlay?.rationale && <p className="small muted">{fix.overlay.rationale}</p>}
            {fix.source?.diff && (
              <details open><summary>Source patch{fix.source.file ? ` (${fix.source.file})` : ''}</summary><pre className="mono small">{fix.source.diff}</pre></details>
            )}
          </div>
        ) : <p className="small">{fix ? 'A repair was attempted but could not be verified; no fix is proposed.' : 'No verified fix yet.'}</p>
      )}
      {node.status === 'broken' && <p className="small muted">This did not work with a mouse either, so it is not reported as an accessibility barrier.</p>}
      {node.runs.filter(Boolean).length > 0 && (
        <p className="small">Evidence: {node.runs.filter(Boolean).map((r, i) => <span key={r!}>{i > 0 && ', '}<a href={`#/runs/${r}`}>run {i + 1}</a></span>)}
          {' '}(<a href={`#/explorations/${explorationId}`}>exploration</a>)</p>
      )}
    </section>
  );
}

export function JourneyList({ journey }: { journey: Journey }) {
  const order: JourneyStatus[] = ['blocked', 'blocked_upstream', 'broken', 'unknown', 'works'];
  const nodes = [...journey.nodes].sort((a, b) => order.indexOf(a.status) - order.indexOf(b.status));
  return (
    <ul className="journey-list">
      {nodes.map((n) => (
        <li key={n.id} className={`j-${n.status}`}>
          <strong>{n.name}</strong> ({n.kind}): {STATUS_LABEL[n.status]}
          {n.status !== 'works' && n.reason ? <> — {n.reason}</> : null}
          {n.fix?.verified ? ' Verified fix available.' : ''}
        </li>
      ))}
    </ul>
  );
}
