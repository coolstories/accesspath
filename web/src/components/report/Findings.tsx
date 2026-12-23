import {
  ArrowDown, ArrowUp, ChevronsUpDown, CircleCheck, ExternalLink, Keyboard, MousePointer2, OctagonX, RefreshCw, Route as RouteIcon,
  Search, ShieldAlert, ShieldCheck, X,
} from 'lucide-react';
import { useEffect, useMemo, useState } from 'react';
import { api, frameUrl, shotUrl } from '../../lib/api';
import { type AuditModel, type FindingRec, type FindingStatus, SEVERITY_RULE } from '../../lib/audit';
import { host, short } from '../../lib/format';
import { consequence, fixKind, reproSteps, similarKey } from '../../lib/report';
import { usePref } from '../../lib/prefs';
import { navigate, setQuery } from '../../lib/router';
import { CodeBlock, CopyButton, Empty, FSTATUS, FixBadge, SEV, SeverityBadge, Shot, StatusBadge, Tooltip } from '../ui';

export interface Row { f: FindingRec; m: AuditModel }

const SEV_ORDER = { critical: 0, serious: 1, moderate: 2 } as const;
const STATUS_ORDER: Record<FindingStatus, number> = { confirmed: 0, potential: 1, site_error: 2, agent_failure: 3, inconclusive: 4, dependent: 5, resolved: 6, passed: 7 };
type SortKey = 'finding' | 'severity' | 'status' | 'page' | 'repair';
type GroupKey = 'none' | 'similar' | 'page' | 'status' | 'audit';

export function FindingsView({ rows, global, selectedId, emptyText }: { rows: Row[]; global?: boolean; selectedId: string | null; emptyText?: string }) {
  const [q, setQ] = useState('');
  const [statuses, setStatuses] = usePref<FindingStatus[]>('findings-status', ['confirmed', 'potential']);
  const [sev, setSev] = usePref<string>('findings-sev', 'all');
  const [sort, setSort] = usePref<{ k: SortKey; dir: 1 | -1 }>('findings-sort', { k: 'severity', dir: 1 });
  const [group, setGroup] = usePref<GroupKey>('findings-group', 'similar');
  const all = rows.filter((r) => r.f.status !== 'passed' || statuses.includes('passed'));
  const statusCounts = useMemo(() => {
    const c: Partial<Record<FindingStatus, number>> = {};
    for (const r of rows) c[r.f.status] = (c[r.f.status] || 0) + 1;
    return c;
  }, [rows]);
  const filtered = all.filter((r) => (statuses.length === 0 || statuses.includes(r.f.status)) && (sev === 'all' || r.f.severity === sev)
    && (!q || `${r.f.title} ${r.f.name} ${pageOf(r)} ${host(r.m.startUrl)}`.toLowerCase().includes(q.toLowerCase())));
  const sorted = [...filtered].sort((a, b) => {
    const k = sort.k;
    const v = k === 'severity' ? SEV_ORDER[a.f.severity] - SEV_ORDER[b.f.severity]
      : k === 'status' ? STATUS_ORDER[a.f.status] - STATUS_ORDER[b.f.status]
      : k === 'page' ? pageOf(a).localeCompare(pageOf(b))
      : k === 'repair' ? repairRank(a) - repairRank(b)
      : a.f.title.localeCompare(b.f.title);
    return v * sort.dir || a.f.title.localeCompare(b.f.title);
  });
  const groups = useMemo(() => {
    if (group === 'none') return [{ key: '', label: '', rows: sorted }];
    const map = new Map<string, Row[]>();
    for (const r of sorted) {
      const k = group === 'page' ? pageOf(r) : group === 'status' ? FSTATUS[r.f.status].label : group === 'audit' ? `${host(r.m.startUrl)} · ${r.m.id}` : `${r.m.id}|${similarKey(r.f)}`;
      (map.get(k) || map.set(k, []).get(k)!).push(r);
    }
    return [...map.entries()].map(([key, rs]) => ({ key, label: group === 'similar' ? (rs.length > 1 ? `${rs.length} similar: ${pageOf(rs[0])}` : '') : key, rows: rs }));
  }, [sorted, group]);
  const keyOf = (r: Row) => (global ? `${r.m.id}:${r.f.id}` : r.f.id);
  const selected = rows.find((r) => keyOf(r) === selectedId) || null;
  const toggleStatus = (s: FindingStatus) => setStatuses(statuses.includes(s) ? statuses.filter((x) => x !== s) : [...statuses, s]);
  const sortBy = (k: SortKey) => setSort(sort.k === k ? { k, dir: (sort.dir * -1) as 1 | -1 } : { k, dir: 1 });
  const select = (id: string | null) => setQuery('f', id);
  // `/` focuses search.
  useEffect(() => {
    const on = (e: KeyboardEvent) => {
      if (e.key === '/' && !(e.target as HTMLElement)?.closest('input, textarea, select')) { e.preventDefault(); document.getElementById('findings-search')?.focus(); }
      if (e.key === 'Escape' && selectedId && !(e.target as HTMLElement)?.closest('[role="dialog"]')) select(null);
    };
    window.addEventListener('keydown', on);
    return () => window.removeEventListener('keydown', on);
  }, [selectedId]); // eslint-disable-line react-hooks/exhaustive-deps

  const th = (k: SortKey, label: string, cls?: string) => (
    <th scope="col" className={cls} aria-sort={sort.k === k ? (sort.dir === 1 ? 'ascending' : 'descending') : 'none'}>
      <button type="button" onClick={() => sortBy(k)}>{label}{sort.k === k ? (sort.dir === 1 ? <ArrowUp size={12} aria-hidden /> : <ArrowDown size={12} aria-hidden />) : <ChevronsUpDown size={12} aria-hidden className="faint" />}</button>
    </th>
  );
  const STATUS_CHIPS: FindingStatus[] = ['confirmed', 'potential', 'inconclusive', 'dependent', 'agent_failure', 'site_error', 'resolved', 'passed'];
  return (
    <div className={`split-detail${selected ? ' has-detail' : ''}`}>
      <div className="listside" style={{ display: 'flex', flexDirection: 'column' }}>
        <div className="toolbar" role="search">
          <div className="search"><Search size={14} aria-hidden /><input id="findings-search" className="input" placeholder="Search findings (press /)" aria-label="Search findings" value={q} onChange={(e) => setQ(e.target.value)} /></div>
          <div className="chips-row" role="group" aria-label="Filter by status">
            {STATUS_CHIPS.filter((s) => statusCounts[s] || statuses.includes(s)).map((s) => (
              <button key={s} type="button" className="filter-chip" aria-pressed={statuses.includes(s)} onClick={() => toggleStatus(s)}>
                {FSTATUS[s].label}<span className="count">{statusCounts[s] || 0}</span>
              </button>
            ))}
          </div>
          <span className="grow" />
          <label className="row" style={{ gap: 6, fontSize: 12.5 }}><span className="muted">Severity</span>
            <select className="select" value={sev} onChange={(e) => setSev(e.target.value)}>
              <option value="all">All</option>{Object.entries(SEV).map(([k, v]) => <option key={k} value={k}>{v.label}</option>)}
            </select>
          </label>
          <label className="row" style={{ gap: 6, fontSize: 12.5 }}><span className="muted">Group</span>
            <select className="select" value={group} onChange={(e) => setGroup(e.target.value as GroupKey)}>
              <option value="similar">Similar controls</option><option value="none">None</option><option value="page">Page</option><option value="status">Status</option>{global && <option value="audit">Audit</option>}
            </select>
          </label>
        </div>
        <div style={{ flex: 1, minHeight: 0, overflow: 'auto' }}>
          {rows.length === 0 ? <Empty icon={<ShieldAlert size={28} aria-hidden />} title="No findings">{emptyText || 'Nothing was found to report.'}</Empty>
            : sorted.length === 0 && !q && sev === 'all' && statuses.length > 0 && statuses.every((x) => x === 'confirmed' || x === 'potential')
              ? <Empty icon={<ShieldCheck size={28} aria-hidden />} title="No keyboard barriers found"
                  actions={<button type="button" className="btn sm" onClick={() => setStatuses([])}>Show all {rows.length} results</button>}>
                  Every task and control this audit settled also worked with only the keyboard. The other results are passes and checks that could not be settled.
                  {' '}This does not mean the site is fully accessible: automatically detected WCAG violations are listed separately, under Automated checks.
                </Empty>
            : sorted.length === 0 ? <Empty icon={<Search size={28} aria-hidden />} title="No findings match these filters" actions={<button type="button" className="btn sm" onClick={() => { setQ(''); setStatuses([]); setSev('all'); }}>Clear filters</button>}>{rows.length} findings are hidden by the filters.</Empty>
            : (
              <table className="t" aria-label="Findings">
                <thead><tr>{th('finding', 'Finding')}{th('severity', 'Severity', 'mid-hide')}{th('status', 'Status')}{th('page', 'Page', 'wide-only')}{global && <th scope="col" className="wide-only">Audit</th>}{th('repair', 'Repair', 'wide-only')}</tr></thead>
                <tbody>
                  {groups.map((g) => (
                    <GroupRows key={g.key} label={g.label} rows={g.rows} global={!!global} selectedId={selectedId} onSelect={select} cols={global ? 6 : 5} keyOf={keyOf} />
                  ))}
                </tbody>
              </table>
            )}
          <p className="faint" style={{ fontSize: 12, padding: '10px 16px' }}>
            Showing {sorted.length} of {rows.length}. <Tooltip text={SEVERITY_RULE}><span style={{ textDecoration: 'underline dotted' }}>How severity is set</span></Tooltip>
          </p>
        </div>
      </div>
      {selected && <FindingDetail row={selected} onClose={() => select(null)} global={global} />}
    </div>
  );
}

function GroupRows({ label, rows, global, selectedId, onSelect, cols, keyOf }: { label: string; rows: Row[]; global: boolean; selectedId: string | null; onSelect: (id: string) => void; cols: number; keyOf: (r: Row) => string }) {
  return (
    <>
      {label && <tr className="group"><td colSpan={cols}>{label}</td></tr>}
      {rows.map((r) => {
        const fx = r.m.fixes[r.f.id];
        return (
          <tr key={`${r.m.id}-${r.f.id}`} className="clickable" aria-selected={selectedId === keyOf(r)} onClick={() => onSelect(keyOf(r))}>
            <td className="two">
              <a className="rowlink" href={global ? `#/findings?f=${encodeURIComponent(keyOf(r))}` : `#/audits/${r.m.id}/findings?f=${encodeURIComponent(r.f.id)}`}
                onClick={(e) => { e.preventDefault(); e.stopPropagation(); onSelect(keyOf(r)); }}>
                <span className="cell-title ellipsis" style={{ display: 'block' }}>{r.f.title}</span>
              </a>
              <div className="cell-sub ellipsis">{r.f.isTask ? 'Task' : r.f.how === 'hover' ? 'Hover' : 'Click'} · {short(r.f.reason, 90)}</div>
            </td>
            <td className="mid-hide"><SeverityBadge severity={r.f.severity} from={r.f.severityFrom} /></td>
            <td><StatusBadge status={r.f.status} /></td>
            <td className="faint ellipsis wide-only" style={{ maxWidth: 180 }}>{pageOf(r)}</td>
            {global && <td className="mono faint ellipsis wide-only" style={{ maxWidth: 160 }}>{host(r.m.startUrl)}</td>}
            <td className="wide-only">{fx ? <FixBadge kind={fixKind(fx)} /> : r.f.repair?.verified ? <FixBadge kind="browser_verified" /> : <span className="faint">—</span>}</td>
          </tr>
        );
      })}
    </>
  );
}

function pageOf(r: Row): string {
  return r.m.pages.find((p) => p.id === r.f.state)?.label || r.f.state || '';
}
function repairRank(r: Row): number {
  const fx = r.m.fixes[r.f.id];
  if (fx?.verified || r.f.repair?.verified) return 0;
  if (fx) return 1;
  return 2;
}

// ------------------------------------------------------------------------------------------------ detail

export function FindingDetail({ row, onClose, global }: { row: Row; onClose: () => void; global?: boolean }) {
  const { f, m } = row;
  const fx = m.fixes[f.id];
  const edge = m.edges.find((e) => e.id === f.edgeId);
  const page = m.pages.find((p) => p.id === f.state);
  const steps = reproSteps(m, f);
  const cons = consequence(m, f);
  const [retest, setRetest] = useState<{ busy: boolean; err?: string }>({ busy: false });
  const runFrames = (mode: 'standard' | 'keyboard') => {
    const fr = m.frames.filter((x) => x.runId === f.runId && x.mode === mode);
    return fr[fr.length - 1];
  };
  const stdFrame = runFrames('standard');
  const kbFrame = runFrames('keyboard');
  const doRetest = async () => {
    if (!f.runId) return;
    setRetest({ busy: true });
    try {
      const r = await api.retest(f.runId);
      navigate(`/runs/${r.run_id}`);
    } catch (e) {
      setRetest({ busy: false, err: (e as Error).message });
    }
  };
  const rerunHref = `#/new?url=${encodeURIComponent(m.startUrl)}&depth=${m.depth}`;
  return (
    <aside className="sidepanel" aria-label="Finding details">
      <div className="sidepanel-head">
        <div className="grow">
          <div className="row" style={{ marginBottom: 6, flexWrap: 'wrap' }}><StatusBadge status={f.status} /><SeverityBadge severity={f.severity} from={f.severityFrom} />{f.wcag.map((w) => <span key={w} className="badge plain">WCAG {w}</span>)}</div>
          <h2>{f.title}</h2>
          {global && <a href={`#/audits/${m.id}/summary`} className="faint" style={{ fontSize: 12 }}>{host(m.startUrl)} audit</a>}
        </div>
        <button type="button" className="btn ghost sm icon" onClick={onClose} aria-label="Close details"><X size={14} aria-hidden /></button>
      </div>

      <section className="sp-sec">
        <h3>What happened</h3>
        <p style={{ fontSize: 13 }}>{explain(f, edge?.note)}</p>
        <dl className="kv" style={{ gridTemplateColumns: '108px minmax(0,1fr)', marginTop: 10, fontSize: 12.5 }}>
          <dt>{f.isTask ? 'Task' : 'Control'}</dt><dd>{f.isTask ? f.name : `“${edge?.label || f.name}”`} {edge?.role && <span className="faint mono">({edge.role})</span>}</dd>
          <dt>Page</dt><dd>{page?.label || f.state} {page && <span className="mono faint" style={{ display: 'block' }}>{page.path}</span>}</dd>
          {f.isTask && f.failedStep != null && <><dt>Failed at</dt><dd>Step {f.failedStep + 1}{f.steps[f.failedStep] ? `: ${f.steps[f.failedStep]}` : ''}</dd></>}
          <dt>Evidence</dt><dd className="muted">{f.reason || '—'}</dd>
        </dl>
      </section>

      <section className="sp-sec">
        <h3>Evidence</h3>
        {f.isTask ? (
          stdFrame || kbFrame ? (
            <div className="evidence">
              <Evi icon={<MousePointer2 size={13} aria-hidden />} title="Mouse" src={stdFrame ? frameUrl(stdFrame.runId, stdFrame.file) : null} text={f.standardCompleted ? 'Completed the task' : 'Did not complete'} />
              <Evi icon={<Keyboard size={13} aria-hidden />} title="Keyboard only" src={kbFrame ? frameUrl(kbFrame.runId, kbFrame.file) : null} text={f.keyboardCompleted ? 'Completed the task' : 'Did not complete'} />
            </div>
          ) : <p className="muted" style={{ fontSize: 12.5 }}>Step screenshots were not kept for this run.</p>
        ) : (
          fx?.shots?.before || page?.shot ? (
            <div className="evidence">
              <Evi icon={<OctagonX size={13} aria-hidden />} title="The control" src={fx?.shots?.before ? shotUrl(m.id, fx.shots.before) : page?.shot ? shotUrl(m.id, page.shot) : null} text={fx?.shots?.before ? 'Outlined in red' : 'The page it is on'} />
              <Evi icon={<CircleCheck size={13} aria-hidden />} title="With the fix" src={fx?.shots?.after ? shotUrl(m.id, fx.shots.after) : null} text={fx?.shots?.after ? 'Keyboard focus on the fixed control' : 'No screenshot'} />
            </div>
          ) : <p className="muted" style={{ fontSize: 12.5 }}>No screenshot was kept for this audit.</p>
        )}
      </section>

      <section className="sp-sec">
        <h3 className="row" style={{ justifyContent: 'space-between' }}>How to reproduce <CopyButton text={steps.map((s, i) => `${i + 1}. ${s}`).join('\n')} label="Copy steps" /></h3>
        <ol className="steps">{steps.map((s, i) => <li key={i}>{s}</li>)}</ol>
      </section>

      {cons.length > 0 && (
        <section className="sp-sec">
          <h3>Consequence</h3>
          <ul className="steps" style={{ listStyle: 'disc' }}>{cons.map((c, i) => <li key={i}>{c}</li>)}</ul>
        </section>
      )}

      <section className="sp-sec">
        <h3>Keyboard alternative</h3>
        {f.alternative?.keyboard_completed ? (
          <div className="col" style={{ gap: 6, fontSize: 13 }}>
            <span className="ok row" style={{ gap: 6 }}><RouteIcon size={14} aria-hidden />A keyboard user can reach the outcome another way</span>
            <ol className="steps">{(f.alternative.route || []).map((s: any, i: number) => <li key={i}>{s.label || s.edge}{s.key_presses ? <span className="faint"> · {s.key_presses} keys</span> : null}</li>)}</ol>
            {f.alternative.outcome?.lost?.length > 0 && <span className="bad">Lost on this route: {f.alternative.outcome.lost.join(', ')}</span>}
          </div>
        ) : <p className="muted" style={{ fontSize: 12.5 }}>{m.depth === 'quick' ? 'Quick audits do not search for alternatives.' : 'None found.'}</p>}
      </section>

      {(fx?.before || fx?.dom) && (
        <section className="sp-sec">
          <h3>Element</h3>
          <CodeBlock title={fx.selector || fx.element?.tag || 'element'} code={fx.dom || fx.before} lang="html" />
        </section>
      )}

      <section className="sp-sec">
        <h3>Fix</h3>
        {fx ? (
          <div className="col" style={{ gap: 8 }}>
            <div className="row" style={{ flexWrap: 'wrap' }}><b style={{ fontSize: 13 }}>{fx.title}</b><FixBadge kind={fixKind(fx)} /></div>
            <p className="muted" style={{ fontSize: 12.5 }}>{fx.why}</p>
            {fx.note && <p className="faint" style={{ fontSize: 12 }}>{fx.note}</p>}
            <a className="btn sm" href={`#/audits/${m.id}/repairs?r=${encodeURIComponent(`fix:${f.id}`)}`} style={{ alignSelf: 'flex-start' }}>Open in Repairs<ExternalLink size={13} aria-hidden /></a>
          </div>
        ) : f.repair?.attempts?.length ? (
          <a className="btn sm" href={`#/audits/${m.id}/repairs?r=${encodeURIComponent(`rep:${f.id}`)}`}>{f.repair.verified ? 'Verified repair' : 'Repair attempts'}: open in Repairs</a>
        ) : <p className="muted" style={{ fontSize: 12.5 }}>{f.status === 'confirmed' ? 'No fix was produced for this finding.' : 'Fixes are written for confirmed barriers only.'}</p>}
      </section>

      <section className="sp-sec row" style={{ flexWrap: 'wrap' }}>
        {f.isTask && f.runId ? (
          <button type="button" className="btn primary sm" onClick={doRetest} disabled={retest.busy}><RefreshCw size={14} aria-hidden className={retest.busy ? 'spin' : ''} />{retest.busy ? 'Starting…' : 'Re-test this task'}</button>
        ) : (
          <Tooltip text="Quick findings are re-checked by running the audit again (after the site is changed)."><a className="btn sm" href={rerunHref}><RefreshCw size={14} aria-hidden />Re-run audit</a></Tooltip>
        )}
        <CopyButton text={`${f.title}\n\n${steps.map((s, i) => `${i + 1}. ${s}`).join('\n')}`} label="Copy as issue" />
        {retest.err && <span className="bad" style={{ fontSize: 12.5 }}>{retest.err}</span>}
      </section>
    </aside>
  );
}

function explain(f: FindingRec, note?: string): string {
  if (f.isTask) {
    if (f.status === 'confirmed') return 'A mouse user completed this task. A keyboard-only user could not, and failed again when the run was repeated from scratch.';
    if (f.status === 'passed') return 'Both the mouse agent and the keyboard-only agent completed this task, and the outcome was checked independently.';
    return f.reason || 'The result was not conclusive.';
  }
  const what = f.how === 'hover' ? 'Hovering over it with a mouse shows content' : f.kind === 'navigate' ? 'Clicking it with a mouse opens another page' : f.kind === 'reveal' ? 'Clicking it with a mouse opens new content' : 'Clicking it with a mouse changes the page';
  const kb = f.status === 'confirmed' ? 'Using only the keyboard, the same thing did not happen, twice, from a fresh page.' : f.status === 'potential' ? 'The keyboard failed once but succeeded when retried, so this is not counted as a barrier.' : '';
  return `${what}. ${kb}${note ? ` (${short(note, 140)})` : ''}`;
}

function Evi({ icon, title, src, text }: { icon: React.ReactNode; title: string; src: string | null; text: string }) {
  return (
    <figure className="evi" style={{ margin: 0 }}>
      <div className="eh">{icon}{title}</div>
      <Shot src={src} alt={`${title}: ${text}`} fallback={<div className="muted" style={{ padding: 16, fontSize: 12, textAlign: 'center' }}>No screenshot was kept</div>} />
      <figcaption className="et">{text}</figcaption>
    </figure>
  );
}
