import { Download, FileCode2, Info, Keyboard, ShieldCheck, Wrench, X } from 'lucide-react';
import { useEffect, useMemo, useState } from 'react';
import { regressionUrl, shotUrl } from '../../lib/api';
import type { AuditModel } from '../../lib/audit';
import { host, short } from '../../lib/format';
import { type RepairItem, repairItems } from '../../lib/report';
import { setQuery } from '../../lib/router';
import { isCloud, useConfig } from '../../lib/config';
import { CodeBlock, DiffView, Empty, FIXKIND, FixBadge, type FixKind, Shot } from '../ui';

export interface RepairRow { r: RepairItem; m: AuditModel }

export function repairRows(models: AuditModel[]): RepairRow[] {
  return models.flatMap((m) => repairItems(m).map((r) => ({ r, m })));
}

const ORDER: FixKind[] = ['source_verified', 'browser_verified', 'ai_suggestion', 'candidate', 'failed', 'unverified'];

export function RepairsView({ rows, selectedId, global }: { rows: RepairRow[]; selectedId: string | null; global?: boolean }) {
  const [kind, setKind] = useState<FixKind | 'all'>('all');
  const cloud = isCloud(useConfig());
  const counts = useMemo(() => {
    const c: Partial<Record<FixKind, number>> = {};
    for (const x of rows) c[x.r.kind] = (c[x.r.kind] || 0) + 1;
    return c;
  }, [rows]);
  const keyOf = (x: RepairRow) => (global ? `${x.m.id}:${x.r.id}` : x.r.id);
  const shown = rows.filter((x) => kind === 'all' || x.r.kind === kind).sort((a, b) => ORDER.indexOf(a.r.kind) - ORDER.indexOf(b.r.kind));
  const sel = rows.find((x) => keyOf(x) === selectedId) || null;
  const noRepo = rows.length > 0 && rows.every((x) => !x.m.repo);
  // Escape closes the open repair and puts focus back on its row (as in Findings).
  const close = () => {
    const key = selectedId;
    setQuery('r', null);
    window.requestAnimationFrame(() => (document.querySelector(`a.rowlink[data-key="${CSS.escape(key || '')}"]`) as HTMLElement | null)?.focus());
  };
  useEffect(() => {
    if (!selectedId) return;
    const on = (e: KeyboardEvent) => { if (e.key === 'Escape' && !(e.target as HTMLElement)?.closest('[role="dialog"], [role="menu"]')) close(); };
    window.addEventListener('keydown', on);
    return () => window.removeEventListener('keydown', on);
  }, [selectedId]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!rows.length) {
    return <Empty icon={<Wrench size={28} aria-hidden />} title="No repairs yet">Fixes are written for confirmed barriers. They appear here with their verification state.</Empty>;
  }
  return (
    <div className={`split-detail${sel ? ' has-detail' : ''}`}>
      <div className="listside" style={{ display: 'flex', flexDirection: 'column' }}>
        <div className="toolbar">
          <div className="chips-row" role="group" aria-label="Filter by repair status">
            <button type="button" className="filter-chip" aria-pressed={kind === 'all'} onClick={() => setKind('all')}>All<span className="count">{rows.length}</span></button>
            {ORDER.filter((k) => counts[k]).map((k) => (
              <button key={k} type="button" className="filter-chip" aria-pressed={kind === k} onClick={() => setKind(k)}>{FIXKIND[k].label}<span className="count">{counts[k]}</span></button>
            ))}
          </div>
        </div>
        <div style={{ flex: 1, minHeight: 0, overflow: 'auto' }}>
          {noRepo && (
            <div className="alert info" style={{ margin: 16 }}>
              <Info size={16} aria-hidden />
              <span>AccessPath cannot change the live site. These are tested fix patterns, checked in the test browser{cloud ? '. A local install can also take the site’s repository and suggest file-level edits.' : <>; <a href="#/new">add a repository</a> to also get file-level edits.</>}</span>
            </div>
          )}
          <table className="t" aria-label="Repairs">
            <thead><tr><th scope="col">Repair</th><th scope="col" className="wide-only">For</th><th scope="col" className="wide-only">Page</th>{global && <th scope="col" className="wide-only">Audit</th>}<th scope="col">Status</th></tr></thead>
            <tbody>
              {shown.map((x) => (
                <tr key={keyOf(x)} className="clickable" aria-selected={selectedId === keyOf(x)} onClick={() => setQuery('r', keyOf(x))}>
                  <td className="two">
                    <a className="rowlink" data-key={keyOf(x)} href="#" onClick={(e) => { e.preventDefault(); e.stopPropagation(); setQuery('r', keyOf(x)); }}><span className="cell-title ellipsis" style={{ display: 'block' }}>{x.r.title}</span></a>
                    <div className="cell-sub ellipsis">For “{short(x.r.control, 40)}” · {short(x.r.why, 100)}</div>
                  </td>
                  <td className="ellipsis wide-only" style={{ maxWidth: 220 }}>“{short(x.r.control, 40)}”</td>
                  <td className="faint ellipsis wide-only" style={{ maxWidth: 160 }}>{x.r.pageLabel}</td>
                  {global && <td className="mono faint ellipsis wide-only" style={{ maxWidth: 150 }}>{host(x.m.startUrl)}</td>}
                  <td><FixBadge kind={x.r.kind} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
      {sel && <RepairDetail x={sel} onClose={close} />}
    </div>
  );
}

function RepairDetail({ x, onClose }: { x: RepairRow; onClose: () => void }) {
  const { r, m } = x;
  const good = r.kind === 'browser_verified' || r.kind === 'source_verified';
  const kbRow = r.verification.find((v) => v.label.startsWith('Keyboard'));
  const patchName = `${(r.file || 'fix').replace(/[^\w.-]+/g, '_')}.patch`;
  const download = () => {
    const blob = new Blob([r.diff || ''], { type: 'text/x-diff' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = patchName;
    a.click();
    window.setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  };
  return (
    <aside className="sidepanel" aria-label="Repair details" style={{ width: 560 }}>
      <div className="sidepanel-head">
        <div className="grow">
          <div className="row" style={{ marginBottom: 6 }}><FixBadge kind={r.kind} /></div>
          <h2>{r.title}</h2>
          <a className="faint" style={{ fontSize: 12 }} href={`#/audits/${m.id}/findings?f=${encodeURIComponent(r.findingId)}`}>For “{short(r.control, 50)}” on {r.pageLabel}</a>
        </div>
        <button type="button" className="btn ghost sm icon" onClick={onClose} aria-label="Close details"><X size={14} aria-hidden /></button>
      </div>
      <section className="sp-sec">
        <p style={{ fontSize: 13 }}>{r.why ? r.why[0].toUpperCase() + r.why.slice(1) : ''}</p>
        <p className="faint" style={{ fontSize: 12, marginTop: 6 }}>{FIXKIND[r.kind].help}</p>
      </section>
      <section className="sp-sec">
        <h3>Keyboard outcome</h3>
        <div className="ba">
          <div className="ba-card danger"><div className="h">Before</div><div className="v"><Keyboard size={16} aria-hidden />{kbRow?.before || 'Fails'}</div></div>
          <div className={`ba-card ${good ? 'success' : r.kind === 'failed' ? 'danger' : 'neutral'}`}><div className="h">After</div><div className="v">{good ? <ShieldCheck size={16} aria-hidden /> : <Keyboard size={16} aria-hidden />}{kbRow?.after || 'Not measured'}</div></div>
        </div>
        {(r.shots?.before || r.shots?.after) && (
          <div className="evidence" style={{ marginTop: 10 }}>
            <figure className="evi" style={{ margin: 0 }}><div className="eh">Before</div><Shot src={r.shots?.before ? shotUrl(m.id, r.shots.before) : null} alt={r.shotCaptions ? `Before: ${r.shotCaptions.before}` : 'Before: the control outlined'} fallback={<div className="muted" style={{ padding: 16, fontSize: 12 }}>No screenshot</div>} /><figcaption className="et">{r.shotCaptions?.before || 'The control, outlined'}</figcaption></figure>
            <figure className="evi" style={{ margin: 0 }}><div className="eh">After</div><Shot src={r.shots?.after ? shotUrl(m.id, r.shots.after) : null} alt={r.shotCaptions ? `After: ${r.shotCaptions.after}` : 'After: keyboard focus on the fixed control'} fallback={<div className="muted" style={{ padding: 16, fontSize: 12 }}>No screenshot</div>} /><figcaption className="et">{r.shotCaptions?.after || 'Keyboard focus, fix applied'}</figcaption></figure>
          </div>
        )}
      </section>
      <section className="sp-sec">
        <h3 className="row" style={{ justifyContent: 'space-between' }}>Change {r.diff && <button type="button" className="btn sm" onClick={download}><Download size={13} aria-hidden />Download .patch</button>}</h3>
        {r.diff ? <DiffView title={r.file || 'patch'} diff={r.diff} />
          : r.before || r.after ? <DiffView title={r.lang === 'html' ? 'HTML' : r.lang || 'code'} before={r.before || ''} after={r.after || ''} />
          : <p className="muted" style={{ fontSize: 12.5 }}>No code was recorded for this repair.</p>}
        {r.note && <p className="faint" style={{ fontSize: 12, marginTop: 8 }}>{r.note}</p>}
      </section>
      <section className="sp-sec">
        <h3>Verification</h3>
        <table className="t verify-table">
          <thead><tr><th scope="col">Check</th><th scope="col">Before</th><th scope="col">After</th></tr></thead>
          <tbody>
            {r.verification.map((v) => (
              <tr key={v.label}><td>{v.label}</td><td>{v.before}</td><td className={v.tone === 'good' ? 'ok' : v.tone === 'bad' ? 'bad' : v.after === 'Not measured' ? 'faint' : ''}>{v.after}</td></tr>
            ))}
          </tbody>
        </table>
      </section>
      {r.regression && (
        <section className="sp-sec">
          <h3 className="row" style={{ justifyContent: 'space-between' }}>Regression test
            <a className="btn sm" href={regressionUrl(m.id, r.regression.filename)} download><FileCode2 size={13} aria-hidden />Download</a></h3>
          <CodeBlock title={r.regression.filename} code={r.regression.code} lang="python" />
        </section>
      )}
    </aside>
  );
}
