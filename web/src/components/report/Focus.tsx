import { CircleCheck, CircleHelp, CircleSlash, Eye, EyeOff, Layers, ScanEye, Wrench, X } from 'lucide-react';
import { useEffect, useMemo, useState } from 'react';
import { shotUrl } from '../../lib/api';
import type { AuditModel } from '../../lib/audit';
import { setQuery } from '../../lib/router';
import { CodeBlock, CopyButton, Empty, Shot } from '../ui';
import { FocusOrderView } from './FocusOrder';

export type FocusResult = 'visible' | 'missing' | 'insufficient' | 'obscured' | 'inconclusive' | 'not_tested';

export interface FocusFinding {
  id: string; kind: string; result: FocusResult; confirmed: boolean; status: 'confirmed' | 'review';
  title: string; explanation: string; wcag: { sc: string; name: string; level: string; url: string }[];
  element: { name?: string; role?: string; tag?: string; fp: string; rect?: { x: number; y: number; width: number; height: number } };
  state?: string; url?: string; reproduction: string[]; css_evidence: string[]; pixels?: Record<string, any> | null;
  reproductions: number; reason?: string; confirm_note?: string; shots: { focused?: string; unfocused?: string; zoom?: string };
  members?: string[]; repair?: FocusRepair | null;
}
export interface FocusRepair {
  status: 'verified' | 'failed' | 'untested' | 'none'; label?: string; reason?: string; why?: string;
  checks?: { check: string; ok: boolean; detail?: string }[]; code?: { language: string; before: string; after: string };
  shots?: Record<string, string>; note?: string; method?: string;
}
export interface FocusControl {
  fp: string; tag?: string; role?: string; name?: string; state?: string; tab_index?: number; result?: FocusResult;
  reason?: string; evidence?: string[]; confirmed?: boolean; via_template?: string;
}
export interface FocusData {
  version: number; error?: string;
  summary: { counts: Record<FocusResult, number>; reached: number; discovered: number; evaluated: number; confirmed_failures: number; seconds?: number } | null;
  controls: FocusControl[]; findings: FocusFinding[]; method?: string; order?: FocusOrder;
}
export interface OrderStop { n: number; fp: string; name: string; role: string; tag: string; x: number; y: number; w: number; h: number; fixed?: boolean; offscreen?: boolean }
export interface OrderFlag { id: string; kind: 'backwards' | 'jump' | 'offscreen'; n: number; prev: number | null; text: string; state: string; url: string }
export interface OrderPage { state: string; url: string; shot: string | null; width?: number; height?: number; vw?: number; vh?: number; stops: OrderStop[]; flags: string[] }
export interface FocusOrder { version: number; pages: OrderPage[]; flags: OrderFlag[]; method?: string; error?: string }

export function focusData(m: AuditModel): FocusData | null {
  const f = m.record?.result?.focus;
  return f && typeof f === 'object' ? (f as FocusData) : null;
}

export const FOCUS_RESULT: Record<FocusResult, { label: string; cls: string; icon: JSX.Element }> = {
  visible: { label: 'Focus visible', cls: 'success', icon: <Eye size={14} aria-hidden /> },
  missing: { label: 'Visible focus missing', cls: 'danger', icon: <EyeOff size={14} aria-hidden /> },
  obscured: { label: 'Focus hidden by other content', cls: 'danger', icon: <Layers size={14} aria-hidden /> },
  insufficient: { label: 'Indicator may be hard to see', cls: 'warning', icon: <ScanEye size={14} aria-hidden /> },
  inconclusive: { label: 'Inconclusive', cls: 'plain', icon: <CircleHelp size={14} aria-hidden /> },
  not_tested: { label: 'Not tested', cls: 'plain', icon: <CircleSlash size={14} aria-hidden /> },
};

export function FocusChip({ result, confirmed, sameAs }: { result: FocusResult; confirmed?: boolean; sameAs?: boolean }) {
  const r = FOCUS_RESULT[result] || FOCUS_RESULT.not_tested;
  const review = (result === 'missing' || result === 'obscured') && !confirmed && !sameAs;
  return <span className={`badge ${review ? 'warning' : r.cls}`}>{r.icon}{r.label}{review ? ' (needs review)' : ''}</span>;
}

function RepairChip({ rep }: { rep?: FocusRepair | null }) {
  if (!rep || rep.status === 'none') return <span className="faint">No repair</span>;
  if (rep.status === 'verified') return <span className="badge success"><Wrench size={13} aria-hidden />Verified in test browser</span>;
  if (rep.status === 'failed') return <span className="badge danger"><Wrench size={13} aria-hidden />Repair not verified</span>;
  return <span className="badge plain"><Wrench size={13} aria-hidden />Repair untested</span>;
}

/** What the focus check covers, and what it does not. Shown above every focus view. */
export function FocusScope({ data }: { data: FocusData | null }) {
  const s = data?.summary;
  return (
    <div className="alert info auto-scope">
      <ScanEye size={16} aria-hidden />
      <span>
        <b>Visible keyboard focus.</b> At every control reached with real Tab presses, AccessPath compares how the control looks with and
        without focus (its styles, then cropped screenshots when the styles show no clear change). A missing indicator counts as a
        confirmed failure (WCAG 2.4.7 Focus Visible, AA) only when an independent repeat in a fresh browser agrees. A faint indicator is a
        review item for 2.4.13 Focus Appearance (AAA), never an AA failure.
        {s && <> Controls: {s.discovered} found by the crawl, {s.reached} reached by Tab, {s.evaluated} visually evaluated.</>}
      </span>
    </div>
  );
}

export function FocusView({ m, selectedId, view }: { m: AuditModel; selectedId: string | null; view?: string | null }) {
  const data = focusData(m);
  const [filter, setFilter] = useState<FocusResult | 'all'>('all');
  const sel = data?.findings.find((f) => f.id === selectedId) || null;
  const close = () => {
    setQuery('f', null);
    window.requestAnimationFrame(() => (document.querySelector(`a.rowlink[data-key="${selectedId}"]`) as HTMLElement | null)?.focus());
  };
  useEffect(() => {
    if (!sel) return;
    const on = (e: KeyboardEvent) => {
      if (e.key !== 'Escape' || (e.target as HTMLElement)?.closest?.('[role="dialog"], [role="menu"]')) return;
      close();
    };
    window.addEventListener('keydown', on);
    return () => window.removeEventListener('keydown', on);
  }, [sel?.id]); // eslint-disable-line react-hooks/exhaustive-deps
  const confirmedFps = useMemo(() => new Set((data?.controls || []).filter((c) => c.confirmed).map((c) => c.fp)), [data]);
  const controls = useMemo(() => (data?.controls || []).filter((c) => filter === 'all' || c.result === filter), [data, filter]);
  if (!data) {
    return (
      <div className="pane-pad">
        <Empty icon={<ScanEye size={28} aria-hidden />} title="Focus visibility was not tested in this audit">
          This audit ran before AccessPath checked whether keyboard focus is visible, or the check was switched off. Its other results are unchanged.
          Run the audit again to test focus visibility.
        </Empty>
      </div>
    );
  }
  if (data.error) {
    return <div className="pane-pad"><FocusScope data={data} /><div className="alert warning">{data.error}. No focus result is shown as passed or failed.</div></div>;
  }
  const subnav = (
    <div className="focus-counts" role="group" aria-label="Focus view" style={{ marginBottom: 10 }}>
      <button type="button" className={`chipbtn${view !== 'order' ? ' on' : ''}`} aria-pressed={view !== 'order'} onClick={() => setQuery('view', null)}>Visibility</button>
      <button type="button" className={`chipbtn${view === 'order' ? ' on' : ''}`} aria-pressed={view === 'order'} onClick={() => { setQuery('f', null); setQuery('view', 'order'); }}>
        Focus order{data.order?.flags.length ? <span className="n">{data.order.flags.length}</span> : null}
      </button>
    </div>
  );
  if (view === 'order') return <div className="pane-pad" style={{ height: '100%', overflow: 'auto' }}>{subnav}<FocusOrderView m={m} order={data.order} /></div>;
  const s = data.summary;
  const order: FocusResult[] = ['missing', 'obscured', 'insufficient', 'inconclusive', 'not_tested', 'visible'];
  return (
    <div className={`split-detail${sel ? ' has-detail' : ''}`}>
      <div className="listside pane-pad">
        {subnav}
        <FocusScope data={data} />
        {s && (
          <div className="focus-counts" role="group" aria-label="Filter controls by focus result">
            <button type="button" className={`chipbtn${filter === 'all' ? ' on' : ''}`} aria-pressed={filter === 'all'} onClick={() => setFilter('all')}>All <span className="n">{s.reached}</span></button>
            {order.filter((k) => s.counts[k]).map((k) => (
              <button key={k} type="button" className={`chipbtn${filter === k ? ' on' : ''}`} aria-pressed={filter === k} onClick={() => setFilter(k)}>
                {FOCUS_RESULT[k].label} <span className="n">{s.counts[k]}</span>
              </button>
            ))}
          </div>
        )}
        <h2 className="sec-title">Findings</h2>
        {data.findings.length === 0 ? (
          <p className="muted">No control was found without a visible focus indicator{s && s.counts.not_tested ? ` (${s.counts.not_tested} not tested)` : ''}.</p>
        ) : (
          <table className="t">
            <caption className="sr-only">Focus visibility findings</caption>
            <thead><tr><th scope="col">Finding</th><th scope="col">Result</th><th scope="col">WCAG</th><th scope="col">Repair</th></tr></thead>
            <tbody>
              {data.findings.map((f) => (
                <tr key={f.id} className={`clickable${f.id === selectedId ? ' selected' : ''}`} onClick={() => setQuery('f', f.id)}>
                  <td>
                    <a className="rowlink" data-key={f.id} href={`#/audits/${m.id}/focus?f=${encodeURIComponent(f.id)}`} onClick={(e) => e.stopPropagation()}>{f.title}</a>
                    {f.members && f.members.length > 0 && <div className="faint" style={{ fontSize: 12 }}>Same component: {f.members.length} more ({f.members.slice(0, 4).join(', ')}{f.members.length > 4 ? ', …' : ''})</div>}
                  </td>
                  <td><FocusChip result={f.result} confirmed={f.confirmed} /></td>
                  <td className="faint">{f.wcag.map((w) => `${w.sc} (${w.level})`).join(', ')}</td>
                  <td><RepairChip rep={f.repair} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        <h2 className="sec-title">Every control reached by Tab</h2>
        <table className="t">
          <caption className="sr-only">Focus visibility of every control reached by Tab, in Tab order</caption>
          <thead><tr><th scope="col" className="num" title="Position among the controls Tab reached (a control with several parts, like a date field, counts once)">Order</th><th scope="col">Control</th><th scope="col">Focus</th><th scope="col">How it was decided</th></tr></thead>
          <tbody>
            {controls.map((c) => (
              <tr key={`${c.state}:${c.fp}`}>
                <td className="num faint">{c.tab_index ?? '—'}</td>
                <td>{c.name || c.role || c.tag}<span className="faint"> {c.role || c.tag}{c.state && c.state !== 'S0' ? ` · ${c.state}` : ''}</span></td>
                <td><FocusChip result={c.result || 'not_tested'} confirmed={c.confirmed}
                  sameAs={!!c.evidence?.includes('same component') && confirmedFps.has(c.via_template || '')} /></td>
                <td className="faint" style={{ fontSize: 12.5 }}>{c.reason}{c.evidence?.length ? ` (${c.evidence.join(', ')})` : ''}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {sel && <FocusDetail m={m} f={sel} onClose={close} />}
    </div>
  );
}

function FocusDetail({ m, f, onClose }: { m: AuditModel; f: FocusFinding; onClose: () => void }) {
  const rep = f.repair;
  const px = f.pixels || {};
  return (
    <aside className="sidepanel" aria-label="Focus finding details" style={{ width: 560, overflow: 'auto' }}>
      <div className="sidepanel-head">
        <div className="grow">
          <div className="row" style={{ marginBottom: 6, gap: 6, flexWrap: 'wrap' }}>
            <FocusChip result={f.result} confirmed={f.confirmed} />
            {f.wcag.map((w) => <a key={w.sc} className="badge plain" href={w.url} target="_blank" rel="noreferrer">WCAG {w.sc} {w.name} ({w.level})</a>)}
          </div>
          <h2>{f.title}</h2>
        </div>
        <button type="button" className="btn ghost sm icon" onClick={onClose} aria-label="Close details"><X size={14} aria-hidden /></button>
      </div>
      <section className="sp-sec">
        <p style={{ fontSize: 13.5 }}>{f.explanation}</p>
        <dl className="kv" style={{ marginTop: 10 }}>
          <dt>Control</dt><dd>{f.element.name || '—'} <span className="faint">({f.element.role || f.element.tag})</span></dd>
          <dt>Page</dt><dd className="mono" style={{ fontSize: 12 }}>{f.url}</dd>
          {f.element.rect && <><dt>Location</dt><dd>{f.element.rect.width}×{f.element.rect.height} px at ({f.element.rect.x}, {f.element.rect.y}) in a 1280×800 window</dd></>}
          <dt>Reproduced</dt><dd>{f.reproductions} {f.reproductions === 1 ? 'time' : 'times'}{f.confirmed ? ' (the first check, then an independent repeat in a fresh browser)' : f.confirm_note ? ` (${f.confirm_note})` : ''}</dd>
        </dl>
      </section>
      <section className="sp-sec">
        <h3>Visual evidence</h3>
        <p className="faint" style={{ fontSize: 12.5, marginBottom: 8 }}>Raw screenshots of the same region, nothing drawn on them. Left: no focus. Right: after Tab moved focus to the control.</p>
        {f.shots.zoom ? <Shot src={shotUrl(m.id, f.shots.zoom)} alt={`Magnified comparison of ${f.element.name || 'the control'} without and with keyboard focus`} caption="Magnified: without focus | with focus" /> : <p className="muted">No screenshot was stored for this finding.</p>}
        {(f.shots.unfocused || f.shots.focused) && (
          <div className="shot-pair" style={{ marginTop: 8 }}>
            {f.shots.unfocused && <Shot src={shotUrl(m.id, f.shots.unfocused)} alt="Before keyboard focus" caption="Before focus" />}
            {f.shots.focused && <Shot src={shotUrl(m.id, f.shots.focused)} alt="With keyboard focus" caption="With keyboard focus" />}
          </div>
        )}
        {px.changed_px != null && (
          <p className="faint" style={{ fontSize: 12.5, marginTop: 8 }}>
            Pixel comparison: {px.changed_px} of {px.region_px} pixels changed ({px.strong_px} with at least 3:1 contrast); a 2 px outline around this control would be {px.perimeter_px} pixels.
            {px.unstable_px ? ` ${px.unstable_px} pixels that changed on their own were left out.` : ''}
          </p>
        )}
      </section>
      <section className="sp-sec">
        <h3>Why AccessPath says this</h3>
        <p style={{ fontSize: 13 }}>{f.reason}</p>
        {f.css_evidence.length > 0 && <ul className="plain-list" style={{ fontSize: 12.5 }}>{f.css_evidence.map((c, i) => <li key={i}>{c}</li>)}</ul>}
      </section>
      <section className="sp-sec">
        <div className="row" style={{ justifyContent: 'space-between' }}><h3>How to reproduce</h3><CopyButton text={f.reproduction.map((s, i) => `${i + 1}. ${s}`).join('\n')} label="Copy steps" /></div>
        <ol style={{ fontSize: 13, paddingLeft: 20 }}>{f.reproduction.map((s, i) => <li key={i}>{s}</li>)}</ol>
      </section>
      <section className="sp-sec">
        <h3>Repair</h3>
        {!rep || rep.status === 'none' ? <p className="muted">{rep?.reason || 'No repair was attempted.'}</p> : (
          <>
            <div className="row" style={{ gap: 8, marginBottom: 8 }}><RepairChip rep={rep} /></div>
            {rep.why && <p style={{ fontSize: 13 }}>{rep.why[0].toUpperCase() + rep.why.slice(1)}.</p>}
            {rep.shots?.zoom && <Shot src={shotUrl(m.id, rep.shots.zoom)} alt="With keyboard focus: before the repair, then with the repair applied in the test browser" caption="With focus: before | after the repair (test browser)" />}
            {rep.code && <><CodeBlock title="Before (what the page does now)" code={rep.code.before} lang="css" /><CodeBlock title="Repair" code={rep.code.after} lang="css" /></>}
            {rep.checks && rep.checks.length > 0 && (
              <ul className="checks" style={{ fontSize: 13, marginTop: 8 }}>
                {rep.checks.map((c, i) => (
                  <li key={i} className={c.ok ? 'ok' : 'bad'}>
                    {c.ok ? <CircleCheck size={14} aria-hidden /> : <X size={14} aria-hidden />}
                    <span>{c.ok ? 'Passed: ' : 'Failed: '}{c.check}{c.detail ? <span className="faint"> ({c.detail})</span> : null}</span>
                  </li>
                ))}
              </ul>
            )}
            <p className="faint" style={{ fontSize: 12, marginTop: 8 }}>{rep.note || 'Tested in AccessPath’s isolated test browser only. The website itself was not changed.'}</p>
          </>
        )}
      </section>
    </aside>
  );
}
