import { useMemo, useRef, useState, type KeyboardEvent } from 'react';
import type { Graph, GraphEdge, GraphState } from '../types';

const NODE_W = 190;
const NODE_H = 46;
const COL_W = 250;
const ROW_H = 66;
const PAD = 16;

export interface Positioned extends GraphState {
  x: number;
  y: number;
  col: number;
  row: number;
}

/** Column = crawl depth, row = discovery order within that depth. Deterministic, no layout library. */
export function layoutGraph(graph: Graph): Positioned[] {
  const rows: Record<number, number> = {};
  return graph.states.map((s) => {
    const col = s.depth;
    const row = rows[col] ?? 0;
    rows[col] = row + 1;
    return { ...s, col, row, x: PAD + col * COL_W, y: PAD + row * ROW_H };
  });
}

export function stateReachLabel(s: GraphState): string {
  if (s.keyboard_reached === false) return 'not reachable with the keyboard';
  if (s.keyboard_reached === true) return 'reachable with the keyboard';
  return 'keyboard reachability not checked';
}

export function edgeKeyboardLabel(e: GraphEdge): string {
  if (e.keyboard_ok) return 'works with the keyboard';
  if (e.keyboard_reachable === false) return 'control not reachable with Tab';
  if (e.keyboard_ok === false) return 'reachable, but keyboard activation has no effect';
  return 'not checked';
}

function edgePath(a: Positioned, b: Positioned): string {
  if (b.x > a.x) {
    const x1 = a.x + NODE_W, y1 = a.y + NODE_H / 2, x2 = b.x, y2 = b.y + NODE_H / 2;
    const mx = (x1 + x2) / 2;
    return `M${x1},${y1} C${mx},${y1} ${mx},${y2} ${x2},${y2}`;
  }
  // Back or same-column edge: arc below the nodes.
  const x1 = a.x + NODE_W / 2, y1 = a.y + NODE_H, x2 = b.x + NODE_W / 2 + 12, y2 = b.y + NODE_H;
  const dip = Math.max(y1, y2) + 26;
  return `M${x1},${y1} C${x1},${dip} ${x2},${dip} ${x2},${y2}`;
}

interface Props {
  graph: Graph;
  selected: string;
  onSelect: (id: string) => void;
  verdictFor?: (stateId: string) => string | undefined;
}

/**
 * Interactive accessibility graph. Keyboard: the graph is one tab stop (roving tabindex);
 * arrow keys move between states (Up/Down within a depth column, Left/Right across columns),
 * Home/End jump to the first/last state; the focused state is selected and its details shown.
 * A table equivalent is rendered separately (GraphTables).
 */
export function AccessGraph({ graph, selected, onSelect, verdictFor }: Props) {
  const nodes = useMemo(() => layoutGraph(graph), [graph]);
  const byId = useMemo(() => Object.fromEntries(nodes.map((n) => [n.id, n])), [nodes]);
  const refs = useRef<Record<string, SVGGElement | null>>({});
  const [focused, setFocused] = useState(false);
  const width = Math.max(...nodes.map((n) => n.x + NODE_W), 300) + PAD;
  const height = Math.max(...nodes.map((n) => n.y + NODE_H), 100) + PAD + 40;
  const cur = byId[selected] ?? nodes[0];

  function move(e: KeyboardEvent<SVGGElement>) {
    if (!cur) return;
    let next: Positioned | undefined;
    const sameCol = nodes.filter((n) => n.col === cur.col);
    const nearestIn = (col: number) => {
      const list = nodes.filter((n) => n.col === col);
      return list.sort((p, q) => Math.abs(p.row - cur.row) - Math.abs(q.row - cur.row))[0];
    };
    switch (e.key) {
      case 'ArrowDown': next = sameCol.find((n) => n.row === cur.row + 1); break;
      case 'ArrowUp': next = sameCol.find((n) => n.row === cur.row - 1); break;
      case 'ArrowRight': next = nearestIn(cur.col + 1); break;
      case 'ArrowLeft': next = nearestIn(cur.col - 1); break;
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

  return (
    <div className={`graph-wrap${focused ? ' focus-within' : ''}`}>
      <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} className="graph" role="group"
        aria-label={`Accessibility graph: ${graph.states.length} states, ${graph.edges.length} transitions. Arrow keys move between states.`}>
        <defs>
          <marker id="arrow-ok" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
            <path d="M0,0 L10,5 L0,10 z" className="arrow-ok" />
          </marker>
          <marker id="arrow-bad" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
            <path d="M0,0 L10,5 L0,10 z" className="arrow-bad" />
          </marker>
        </defs>
        <g aria-hidden="true">
          {graph.edges.map((e) => {
            const a = byId[e.source], b = byId[e.target];
            if (!a || !b) return null;
            const ok = !!e.keyboard_ok;
            const hl = e.source === cur?.id || e.target === cur?.id;
            return (
              <path key={e.id} d={edgePath(a, b)} className={`edge ${ok ? 'edge-ok' : 'edge-bad'} ${e.kind}${hl ? ' hl' : ''}`}
                markerEnd={`url(#${ok ? 'arrow-ok' : 'arrow-bad'})`} />
            );
          })}
        </g>
        {nodes.map((n) => {
          const isSel = n.id === cur?.id;
          const verdict = verdictFor?.(n.id);
          const label = `${n.id}: ${n.title || n.path}${n.reveal_label ? ` (after opening "${n.reveal_label}")` : ''}, ${stateReachLabel(n)}`
            + (verdict ? `, workflow verdict: ${verdict.replace('_', ' ')}` : '');
          return (
            <g key={n.id} ref={(el) => { refs.current[n.id] = el; }} transform={`translate(${n.x},${n.y})`}
              className={`node ${n.keyboard_reached === false ? 'node-unreach' : 'node-ok'}${isSel ? ' selected' : ''}`}
              role="button" aria-pressed={isSel} aria-label={label} tabIndex={isSel ? 0 : -1}
              onClick={() => onSelect(n.id)} onKeyDown={move} onFocus={() => setFocused(true)} onBlur={() => setFocused(false)}>
              <rect width={NODE_W} height={NODE_H} rx="3" />
              <text x="8" y="17" className="node-id">{n.id}{n.reveal_fp ? ' · revealed' : ''}{n.keyboard_reached === false ? ' · ✕ keyboard' : ''}</text>
              <text x="8" y="35" className="node-title">{(n.title || n.path).replace(/\s*\(synthetic test site\)/, '').slice(0, 26)}</text>
              {verdict === 'barrier_confirmed' && <circle cx={NODE_W - 10} cy="10" r="5" className="node-barrier" />}
            </g>
          );
        })}
        <g aria-hidden="true" transform={`translate(${PAD},${height - 22})`} className="legend">
          <line x1="0" y1="6" x2="26" y2="6" className="edge edge-ok" />
          <text x="32" y="10">works with keyboard</text>
          <line x1="170" y1="6" x2="196" y2="6" className="edge edge-bad" />
          <text x="202" y="10">fails with keyboard (dashed)</text>
          <circle cx="388" cy="6" r="5" className="node-barrier" />
          <text x="398" y="10">confirmed barrier</text>
        </g>
      </svg>
    </div>
  );
}

export function StateDetails({ graph, stateId, workflows }: { graph: Graph; stateId: string; workflows: { id: string; name: string; verdict: string }[] }) {
  const s = graph.states.find((x) => x.id === stateId);
  if (!s) return null;
  const out = graph.edges.filter((e) => e.source === s.id);
  const inc = graph.edges.filter((e) => e.target === s.id);
  return (
    <section className="state-details" aria-labelledby="state-details-h">
      <h2 id="state-details-h">{s.id}: {s.title || s.path}</h2>
      <dl className="kv">
        <dt>Path</dt><dd className="mono">{s.path}</dd>
        {s.reveal_label && <><dt>Revealed by</dt><dd>opening “{s.reveal_label}”</dd></>}
        <dt>Depth</dt><dd>{s.depth}</dd>
        <dt>Keyboard</dt><dd className={s.keyboard_reached === false ? 'bad-text' : undefined}>{stateReachLabel(s)}</dd>
        <dt>Tab sweep</dt><dd>{s.tab_stops} stops, ended by {s.tab_outcome || '—'}</dd>
      </dl>
      {workflows.length > 0 && (
        <>
          <h3>Workflows starting here</h3>
          <ul>{workflows.map((w) => <li key={w.id}>{w.name} — {w.verdict.replace('_', ' ')}</li>)}</ul>
        </>
      )}
      <h3>Transitions out ({out.length})</h3>
      {out.length === 0 ? <p className="muted small">None recorded.</p> : (
        <ul className="small">
          {out.map((e) => (
            <li key={e.id}>
              {e.kind === 'reveal' ? 'Reveals' : 'Navigates to'} {e.target} via “{e.label}”: pointer {e.pointer_ok ? 'ok' : 'failed'}, keyboard {edgeKeyboardLabel(e)}
              {e.note ? <span className="muted"> ({e.note})</span> : null}
            </li>
          ))}
        </ul>
      )}
      {inc.length > 0 && <p className="small muted">Reached from: {inc.map((e) => `${e.source} (“${e.label}”)`).join(', ')}</p>}
      <details>
        <summary>Compact observation sent to the model</summary>
        <pre className="code">{s.observation}</pre>
      </details>
    </section>
  );
}

export function GraphTables({ graph }: { graph: Graph }) {
  return (
    <>
      <h3>States</h3>
      <table className="dense">
        <caption className="sr-only">States discovered by the crawler</caption>
        <thead><tr><th scope="col">State</th><th scope="col">Title</th><th scope="col">Path</th><th scope="col">Depth</th><th scope="col">Keyboard</th><th scope="col">Tab sweep</th></tr></thead>
        <tbody>
          {graph.states.map((s) => (
            <tr key={s.id}>
              <th scope="row">{s.id}</th>
              <td>{s.title}{s.reveal_label ? ` (after “${s.reveal_label}”)` : ''}</td>
              <td className="mono">{s.path}</td>
              <td>{s.depth}</td>
              <td>{stateReachLabel(s)}</td>
              <td>{s.tab_stops} stops, {s.tab_outcome}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <h3>Transitions</h3>
      <table className="dense">
        <caption className="sr-only">Transitions between states, with pointer and keyboard results</caption>
        <thead><tr><th scope="col">Edge</th><th scope="col">From</th><th scope="col">To</th><th scope="col">Kind</th><th scope="col">Control</th><th scope="col">Pointer</th><th scope="col">Keyboard</th></tr></thead>
        <tbody>
          {graph.edges.map((e) => (
            <tr key={e.id} className={e.keyboard_ok ? undefined : 'diverge'}>
              <th scope="row">{e.id}</th><td>{e.source}</td><td>{e.target}</td><td>{e.kind}</td><td>{e.label}</td>
              <td>{e.pointer_ok ? 'ok' : 'failed'}</td><td>{edgeKeyboardLabel(e)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}
