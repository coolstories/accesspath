import { ListOrdered, TriangleAlert } from 'lucide-react';
import { useState } from 'react';
import { shotUrl } from '../../lib/api';
import type { AuditModel } from '../../lib/audit';
import { Empty } from '../ui';
import type { FocusOrder, OrderFlag, OrderPage } from './Focus';

const KIND: Record<OrderFlag['kind'], string> = {
  backwards: 'Moves back up the page',
  jump: 'Large jump down the page',
  offscreen: 'Lands on something not visible',
};

/** The real Tab order of a page: every stop the crawl's Tab sweep reached, numbered, drawn where it is on the page.
 * Possible problems are listed for a person to check (WCAG 2.4.3 asks whether the order keeps the meaning, which only a
 * person can judge). Nothing here is counted as a failure. */
export function FocusOrderView({ m, order }: { m: AuditModel; order?: FocusOrder }) {
  const [pageIdx, setPageIdx] = useState(0);
  const [hot, setHot] = useState<number | null>(null);
  if (!order || (!order.pages.length && !order.error)) {
    return (
      <Empty icon={<ListOrdered size={28} aria-hidden />} title="The focus order was not recorded in this audit">
        This audit ran before AccessPath drew the Tab order. Run it again to see it.
      </Empty>
    );
  }
  if (order.error) return <div className="alert warning">{order.error}. The focus visibility results are not affected.</div>;
  const page: OrderPage = order.pages[Math.min(pageIdx, order.pages.length - 1)];
  const flags = order.flags.filter((f) => page.flags.includes(f.id));
  const flagged = new Set(flags.map((f) => f.n));
  const W = page.width || 1280;
  const H = page.height || 800;
  const drawn = page.stops.filter((s) => !s.offscreen && s.w > 0 && s.y < H);
  // Each stop's number sits just outside its top-left corner, so the control's own label stays readable.
  const at = (s: { x: number; y: number }) => ({ cx: Math.max(11, s.x - 4), cy: Math.max(11, s.y - 4) });
  const pts = drawn.map((s) => { const p = at(s); return `${p.cx},${p.cy}`; }).join(' ');
  return (
    <div className="focus-order">
      <div className="alert info auto-scope">
        <ListOrdered size={16} aria-hidden />
        <span>
          <b>Focus order.</b> Every control the keyboard reached, numbered in the order real Tab presses reached it, drawn where it sits on the page.
          AccessPath flags moves back up the page, large jumps and stops that cannot be seen for a person to check. Whether the order keeps the page’s
          meaning (WCAG 2.4.3 Focus Order) is a judgment AccessPath does not make, so nothing here counts as a pass or a failure.
        </span>
      </div>
      {order.pages.length > 1 && (
        <div className="focus-counts" role="group" aria-label="Page">
          {order.pages.map((p, i) => (
            <button key={p.state} type="button" className={`chipbtn${i === pageIdx ? ' on' : ''}`} aria-pressed={i === pageIdx} onClick={() => { setPageIdx(i); setHot(null); }}>
              {p.state === 'S0' ? 'Start page' : p.state} <span className="n">{p.stops.length}</span>
            </button>
          ))}
        </div>
      )}
      <h2 className="sec-title">For a person to check {flags.length ? <span className="badge warning">{flags.length}</span> : null}</h2>
      {flags.length === 0 ? (
        <p className="muted">No order problem was spotted on this page ({page.stops.length} Tab stops). A person should still check that the order makes sense.</p>
      ) : (
        <ul className="plain-list order-flags">
          {flags.map((f) => (
            <li key={f.id}>
              <button type="button" className="linkbtn" onClick={() => setHot(f.n)} aria-label={`Show Tab stop ${f.n} on the page`}>
                <TriangleAlert size={14} aria-hidden style={{ color: 'var(--warning)' }} /> <b>{KIND[f.kind]}</b> (stop {f.n}{f.prev ? ` after ${f.prev}` : ''})
              </button>
              <div className="faint" style={{ fontSize: 12.5 }}>{f.text}.</div>
            </li>
          ))}
        </ul>
      )}
      <h2 className="sec-title">Tab order on the page</h2>
      {page.shot ? (
        <div className="order-canvas" style={{ aspectRatio: `${W} / ${H}` }}>
          <img src={shotUrl(m.id, page.shot)} alt={`The page before any key was pressed: ${page.url}`} />
          <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" role="img" aria-label={`Tab order: ${drawn.length} stops drawn on the page`}>
            <polyline points={pts} className="order-path" />
            {drawn.map((s) => {
              const { cx, cy } = at(s);
              const cls = `order-stop${flagged.has(s.n) ? ' flag' : ''}${hot === s.n ? ' hot' : ''}`;
              return (
                <g key={s.fp} className={cls} onMouseEnter={() => setHot(s.n)}>
                  <rect x={s.x} y={s.y} width={s.w} height={s.h} rx={3} className="order-box" />
                  <circle cx={cx} cy={cy} r={11} />
                  <text x={cx} y={cy} dy="0.35em" textAnchor="middle">{s.n}</text>
                  <title>{`${s.n}. ${s.name || s.role || s.tag}`}</title>
                </g>
              );
            })}
          </svg>
        </div>
      ) : <p className="muted">No screenshot of this page was kept (only the first pages of an audit get one). The stops are listed below.</p>}
      <table className="t" style={{ marginTop: 12 }}>
        <caption className="sr-only">Tab stops in order</caption>
        <thead><tr><th scope="col" className="num">Stop</th><th scope="col">Control</th><th scope="col">Where</th></tr></thead>
        <tbody>
          {page.stops.map((s) => (
            <tr key={s.fp} className={hot === s.n ? 'selected' : undefined} onMouseEnter={() => setHot(s.n)}>
              <td className="num faint">{s.n}</td>
              <td>{s.name || s.role || s.tag}<span className="faint"> {s.role || s.tag}</span>{flagged.has(s.n) && <> <span className="badge warning">check</span></>}</td>
              <td className="faint" style={{ fontSize: 12.5 }}>{s.offscreen ? 'not visible on screen' : s.fixed ? 'fixed on screen (moves with the window)' : `${s.x}, ${s.y} px from the top left`}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
