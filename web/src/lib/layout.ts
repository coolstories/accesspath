import type { GEdge, GNode } from './graph';

// ELK is large: it is loaded the first time a graph is drawn, not with the app.
let elkPromise: Promise<any> | null = null;
function getElk(): Promise<any> {
  elkPromise ??= import('elkjs/lib/elk.bundled.js').then((mod) => new mod.default());
  return elkPromise;
}

export interface Positions { [id: string]: { x: number; y: number } }

const cache = new Map<string, Positions>();

/**
 * Hierarchical (layered) layout. Positions are cached by the node and edge set, so re-renders that change only
 * state (colours, selection) never move anything.
 */
export async function layout(nodes: GNode[], edges: GEdge[], direction: 'DOWN' | 'RIGHT'): Promise<Positions> {
  const key = `${direction}|${edges.filter((e) => e.label).length}|${nodes.map((n) => `${n.id}:${n.w}x${n.h}`).join(',')}|${edges.filter((e) => e.style !== 'alt').map((e) => `${e.source}>${e.target}`).join(',')}`;
  const hit = cache.get(key);
  if (hit) return hit;
  const ids = new Set(nodes.map((n) => n.id));
  // Blocked and unconfirmed steps carry a wrapped label in the gap between columns: leave room for it.
  const labelled = direction === 'RIGHT' && edges.some((e) => e.label && (e.style === 'barrier' || e.style === 'suspected'));
  const graph = {
    id: 'root',
    layoutOptions: {
      'elk.algorithm': 'layered',
      'elk.direction': direction,
      'elk.layered.spacing.nodeNodeBetweenLayers': direction === 'DOWN' ? '64' : labelled ? '168' : '96',
      'elk.spacing.nodeNode': direction === 'DOWN' ? '28' : '20',
      'elk.layered.nodePlacement.strategy': 'BRANDES_KOEPF',
      'elk.layered.crossingMinimization.strategy': 'LAYER_SWEEP',
      'elk.layered.considerModelOrder.strategy': 'NODES_AND_EDGES',
      'elk.layered.cycleBreaking.strategy': 'DEPTH_FIRST',
      'elk.separateConnectedComponents': 'true',
      'elk.spacing.componentComponent': '64',
    },
    children: nodes.map((n) => ({ id: n.id, width: n.w, height: n.h })),
    // Alternative routes are drawn but do not shape the layout (they would pull unrelated pages together).
    edges: edges.filter((e) => e.style !== 'alt' && ids.has(e.source) && ids.has(e.target) && e.source !== e.target)
      .map((e) => ({ id: e.id, sources: [e.source], targets: [e.target] })),
  };
  const elk = await getElk();
  const res = await elk.layout(graph as any);
  const pos: Positions = {};
  for (const c of res.children || []) pos[c.id] = { x: c.x ?? 0, y: c.y ?? 0 };
  if (cache.size > 40) cache.delete(cache.keys().next().value as string);
  cache.set(key, pos);
  return pos;
}
