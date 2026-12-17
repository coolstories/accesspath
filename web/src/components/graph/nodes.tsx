import {
  BaseEdge, EdgeLabelRenderer, Handle, MarkerType, Position, getBezierPath, type EdgeProps, type NodeProps,
} from '@xyflow/react';
import {
  Ban, CircleCheck, CircleDashed, Hand, ListChecks, LoaderCircle, Menu, MousePointerClick, OctagonX, PanelTop, Route as RouteIcon, TriangleAlert, Plus, Minus, House,
} from 'lucide-react';
import { memo } from 'react';
import type { Reach } from '../../lib/audit';
import type { GEdge, GNodeData } from '../../lib/graph';

const ICONS: Record<Reach, JSX.Element> = {
  reachable: <CircleCheck size={16} aria-hidden />,
  barrier: <OctagonX size={16} aria-hidden />,
  suspected: <TriangleAlert size={16} aria-hidden />,
  unknown: <CircleDashed size={16} aria-hidden />,
  checking: <LoaderCircle size={16} aria-hidden />,
};

type StateData = GNodeData & { dir: 'DOWN' | 'RIGHT'; onToggle?: (id: string) => void; expanded?: boolean };

function handles(dir: 'DOWN' | 'RIGHT') {
  return (
    <>
      <Handle type="target" position={dir === 'DOWN' ? Position.Top : Position.Left} isConnectable={false} />
      <Handle type="source" position={dir === 'DOWN' ? Position.Bottom : Position.Right} isConnectable={false} />
    </>
  );
}

function cls(d: GNodeData, base: string): string {
  return [base, `s-${d.reach}`, d.selected && 'selected', d.onPath && 'onpath', d.affected && 'affected', d.dim && 'dim'].filter(Boolean).join(' ');
}

function Chip({ label, ok }: { label: string; ok: boolean | null | undefined }) {
  if (ok == null) return <span className="chip">{label} ?</span>;
  return <span className={`chip ${ok ? 'ok' : 'no'}`}>{label} {ok ? '✓' : '✕'}</span>;
}

export const StateNode = memo(({ id, data }: NodeProps) => {
  const d = data as StateData;
  // A blocked or unconfirmed task shows its status icon; a group shows the menu icon; an outcome shows "unavailable".
  const icon = d.kind === 'view' ? (d.how === 'hover' ? <Hand size={16} aria-hidden /> : <PanelTop size={16} aria-hidden />)
    : d.kind === 'task' ? (d.reach === 'barrier' || d.reach === 'suspected' ? ICONS[d.reach] : <ListChecks size={16} aria-hidden />)
    : d.kind === 'group' ? <Menu size={16} aria-hidden /> : d.kind === 'outcome' ? <Ban size={16} aria-hidden />
    : d.isStart ? <House size={16} aria-hidden /> : ICONS[d.reach];
  const chips = d.kind === 'task' || (d.dir === 'RIGHT' && (d.kind === 'page' || d.kind === 'view'));
  const what = d.kind === 'outcome' ? 'affected pages' : d.kind === 'group' ? 'links' : 'items';
  return (
    <div className={cls(d, `gnode${d.kind === 'view' ? ' view' : d.kind === 'group' ? ' group' : d.kind === 'outcome' ? ' outcome' : ''}`)}>
      {handles(d.dir)}
      <span className="gi" aria-hidden>{icon}</span>
      <div className="grow">
        <div className="gt ellipsis" title={d.label}>{d.label}</div>
        <div className="gp ellipsis">{d.isStart ? 'Start · ' : ''}{d.sub}</div>
        {chips && (
          <div className="chips"><Chip label="Mouse" ok={d.mouse} /><Chip label="Keyboard" ok={d.keyboard} /></div>
        )}
      </div>
      {(d.kind === 'page' || d.kind === 'view') && ((d.ok || 0) + (d.fail || 0) > 0 || (d.barriers || 0) > 0) && (
        <div className="gc" aria-hidden>
          {(d.ok || 0) > 0 && <span><b className="ok">{d.ok}</b> ok</span>}
          {(d.barriers || 0) > 0 ? <span><b className="bad">{d.barriers}</b> barrier{d.barriers === 1 ? '' : 's'}</span>
            : (d.fail || 0) > 0 ? <span><b className="warn">{d.fail}</b> failed</span> : null}
        </div>
      )}
      {d.onToggle && d.canToggle && ((d.hidden || 0) > 0 || d.expanded) && (
        <button type="button" className="expand nodrag" onClick={(e) => { e.stopPropagation(); d.onToggle!(id); }}
          aria-label={d.expanded ? `Hide the extra ${what} of ${d.label}` : `Show ${d.hidden} hidden ${what} of ${d.label}`}
          aria-expanded={!!d.expanded}
          title={d.expanded ? 'Show fewer' : `Show ${d.hidden} more`}>
          {d.expanded ? <Minus size={11} aria-hidden /> : <Plus size={11} aria-hidden />}{d.expanded ? 'fewer' : `${d.hidden} more`}
        </button>
      )}
    </div>
  );
});

export const ControlNode = memo(({ data }: NodeProps) => {
  const d = data as StateData;
  return (
    <div className={cls(d, 'gctl')}>
      {handles(d.dir)}
      <span className="gi" aria-hidden>{d.how === 'hover' ? <Hand size={14} /> : <MousePointerClick size={14} />}</span>
      <span className="gl" title={d.label}>{d.label}</span>
      <span className="gi" aria-hidden>{ICONS[d.reach]}</span>
    </div>
  );
});

const STROKE: Record<GEdge['style'], { color: string; width: number; dash?: string }> = {
  nav: { color: 'var(--text-3)', width: 1.4 },
  reveal: { color: 'var(--border-strong)', width: 1.4 },
  control: { color: 'var(--border-strong)', width: 1 },
  barrier: { color: 'var(--danger)', width: 3.2, dash: '8 4' }, // blocked transition: thick, danger colour, dashed
  affects: { color: 'var(--danger)', width: 1.2, dash: '2 3' },
  suspected: { color: 'var(--warning)', width: 1.6, dash: '4 4' },
  alt: { color: 'var(--success)', width: 2, dash: '7 5' },
  unchecked: { color: 'var(--neutral)', width: 1.2, dash: '2 4' },
};

export function markerFor(style: GEdge['style'], onPath?: boolean) {
  if (style === 'control' || style === 'affects') return undefined;
  return { type: MarkerType.ArrowClosed, width: 14, height: 14, color: onPath ? 'var(--accent)' : STROKE[style].color };
}

export const ApEdge = memo((p: EdgeProps) => {
  const d = (p.data || {}) as { style: GEdge['style']; label?: string; onPath?: boolean; dim?: boolean };
  const s = STROKE[d.style] || STROKE.nav;
  const [path, lx, ly] = getBezierPath({ sourceX: p.sourceX, sourceY: p.sourceY, targetX: p.targetX, targetY: p.targetY,
                                         sourcePosition: p.sourcePosition, targetPosition: p.targetPosition });
  const color = d.onPath ? 'var(--accent)' : s.color;
  return (
    <>
      <BaseEdge path={path} markerEnd={p.markerEnd}
        style={{ stroke: color, strokeWidth: d.onPath ? 2.6 : s.width, strokeDasharray: d.onPath ? undefined : s.dash, opacity: d.dim ? 0.2 : 1,
                 transition: 'stroke 160ms, opacity 160ms' }} />
      {d.label && !d.dim && (
        <EdgeLabelRenderer>
          <div className={`edge-label nodrag nopan${d.style === 'alt' ? ' alt' : d.style === 'barrier' ? ' blocked' : d.style === 'suspected' ? ' warn' : ' muted'}`}
            style={{ transform: `translate(-50%, -50%) translate(${lx}px, ${ly}px)` }}>
            {d.style === 'alt' ? <RouteIcon size={11} aria-hidden /> : d.style === 'barrier' ? <OctagonX size={11} aria-hidden />
              : d.style === 'suspected' ? <TriangleAlert size={11} aria-hidden /> : null}
            {d.label}
          </div>
        </EdgeLabelRenderer>
      )}
    </>
  );
});

export const MoreNode = memo(({ id, data }: NodeProps) => {
  const d = data as StateData;
  return (
    <div className={`gnode ${cls(d, 'gmore')}`} style={{ width: 200, minHeight: 40 }}>
      {handles(d.dir)}
      <button type="button" className="nodrag" onClick={(e) => { e.stopPropagation(); d.onToggle?.(id); }}
        aria-label={d.expanded ? 'Show fewer pages here' : `Show ${d.hidden} more pages here`} aria-expanded={!!d.expanded}>
        {d.expanded ? <Minus size={13} aria-hidden /> : <Plus size={13} aria-hidden />}
        <span className="gl">{d.label}</span>
        <span className="gs">{d.sub}</span>
      </button>
    </div>
  );
});

export const nodeTypes = { state: StateNode, control: ControlNode, more: MoreNode };
export const edgeTypes = { ap: ApEdge };
