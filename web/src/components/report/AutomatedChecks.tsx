import { ChevronRight, ExternalLink, LoaderCircle, ScanSearch } from 'lucide-react';
import { useEffect, useState } from 'react';
import { type AutomatedChecks as Checks, api } from '../../lib/api';
import { type AuditModel, isRunning } from '../../lib/audit';
import { navigate } from '../../lib/router';

const IMPACT: Record<string, { label: string; cls: string }> = {
  critical: { label: 'Critical', cls: 'danger' }, serious: { label: 'Serious', cls: 'warning' },
  moderate: { label: 'Moderate', cls: 'plain' }, minor: { label: 'Minor', cls: 'plain' },
};

const pathOf = (u: string) => { try { const x = new URL(u); return x.pathname || '/'; } catch { return u; } };

/** The audit's automated checks, loaded once (and again when the audit finishes). */
export function useAutomatedChecks(m: AuditModel): { data: Checks | null; loading: boolean; failed: boolean } {
  const [data, setData] = useState<Checks | null>(null);
  const [loading, setLoading] = useState(true);
  const [failed, setFailed] = useState(false);
  const done = !isRunning(m);
  useEffect(() => {
    if (!m.record) return;
    let alive = true;
    setLoading(true);
    api.automatedChecks(m.id).then((d) => { if (alive) { setData(d); setFailed(false); } })
      .catch(() => { if (alive) setFailed(true); }).finally(() => { if (alive) setLoading(false); });
    return () => { alive = false; };
  }, [m.id, done, !!m.record]); // eslint-disable-line react-hooks/exhaustive-deps
  return { data, loading, failed };
}

/** What every automated-check view says about itself: what it is, and what it is not. */
function Scope({ data }: { data: Checks | null }) {
  return (
    <div className="alert info auto-scope">
      <ScanSearch size={16} aria-hidden />
      <span>
        <b>Automatically detected WCAG violations (axe-core).</b> These come from rules applied to each page's code. They are
        separate from AccessPath's keyboard barriers: the agents did not test them, they are not reproduced, and no repair was
        attempted. Automated tools find only part of the issues people meet, so neither list proves a site is accessible.
        {data && data.pages_checked.length > 0 && <> Checked: {data.pages_checked.length} {data.pages_checked.length === 1 ? 'page' : 'pages'}, the ones where tasks ran ({data.states_checked} page states).</>}
      </span>
    </div>
  );
}

/** Summary card: the count, kept apart from the keyboard results, with a link to the full list. */
export function AutomatedChecksCard({ m }: { m: AuditModel }) {
  const { data, loading, failed } = useAutomatedChecks(m);
  return (
    <section className="panel" style={{ marginTop: 24 }} aria-labelledby="auto-h">
      <div className="panel-head"><h2 id="auto-h">Automated WCAG checks</h2><span className="faint" style={{ fontSize: 12 }}>axe-core · detected in page code, not tested by the agents</span></div>
      <div className="panel-body auto-card">
        {loading ? <p className="muted"><LoaderCircle size={14} className="spin" aria-hidden /> Loading…</p>
          : failed ? <p className="muted">The automated checks could not be loaded.</p>
            : !data?.available ? <p className="muted">{isRunning(m) ? 'Appears once tasks have run.' : 'No automated checks were recorded for this audit.'}</p>
              : (
                <>
                  <div className="auto-stats">
                    <div><span className="v">{data.rule_count}</span><span className="l">WCAG rules violated</span></div>
                    <div><span className="v">{data.element_count}</span><span className="l">elements affected</span></div>
                    <div><span className="v">{data.pages_checked.length}</span><span className="l">{data.pages_checked.length === 1 ? 'page checked' : 'pages checked'}</span></div>
                  </div>
                  {data.rules.length > 0 && (
                    <ul className="auto-top">
                      {data.rules.slice(0, 4).map((r) => (
                        <li key={r.rule}><span className={`badge ${IMPACT[r.impact]?.cls || 'plain'}`}>{IMPACT[r.impact]?.label || r.impact}</span>
                          <span className="grow">{r.help}</span><span className="faint num">{r.element_count}</span></li>
                      ))}
                    </ul>
                  )}
                  <button type="button" className="btn sm" onClick={() => navigate(`/audits/${m.id}/checks`)}>See every automated check<ChevronRight size={13} aria-hidden /></button>
                </>
              )}
        <p className="faint" style={{ fontSize: 12, margin: '12px 0 0' }}>
          Zero confirmed keyboard barriers does not mean a site is fully accessible: it means the tasks and controls tested also
          worked with only the keyboard.
        </p>
      </div>
    </section>
  );
}

/** The full list: one entry per WCAG rule, with its criteria, what to change and the elements affected. */
export function AutomatedChecksView({ m }: { m: AuditModel }) {
  const { data, loading, failed } = useAutomatedChecks(m);
  const [open, setOpen] = useState<string | null>(null);
  if (loading) return <div className="empty"><LoaderCircle size={22} className="spin" aria-hidden /><p>Loading the automated checks…</p></div>;
  return (
    <div className="page" style={{ maxWidth: 1180 }}>
      <Scope data={data} />
      {failed ? <p className="muted">The automated checks could not be loaded.</p>
        : !data?.available ? <p className="muted">{isRunning(m) ? 'Automated checks appear once tasks have run.' : 'No automated checks were recorded for this audit.'}</p>
          : data.rules.length === 0 ? <p className="muted">axe-core detected no WCAG violations on the {data.pages_checked.length} pages checked. Many requirements cannot be checked automatically.</p>
            : (
              <div className="auto-rules">
                {data.rules.map((r) => {
                  const isOpen = open === r.rule;
                  return (
                    <section key={r.rule} className="panel auto-rule">
                      <button type="button" className="auto-rule-head" aria-expanded={isOpen} onClick={() => setOpen(isOpen ? null : r.rule)}>
                        <ChevronRight size={15} aria-hidden className={isOpen ? 'rot' : ''} />
                        <span className={`badge ${IMPACT[r.impact]?.cls || 'plain'}`}>{IMPACT[r.impact]?.label || r.impact}</span>
                        <span className="grow t">{r.help}</span>
                        <span className="faint" style={{ fontSize: 12 }}>WCAG {r.criteria.map((c) => c.id).join(', ')} · Level {r.level}</span>
                        <span className="num auto-n">{r.element_count} {r.element_count === 1 ? 'element' : 'elements'}</span>
                      </button>
                      {isOpen && (
                        <div className="auto-rule-body">
                          <dl className="auto-dl">
                            <dt>WCAG</dt>
                            <dd>{r.criteria.map((c, i) => <span key={c.id}>{i > 0 && ', '}{c.url ? <a href={c.url} target="_blank" rel="noreferrer">{c.id} {c.name}</a> : `${c.id} ${c.name}`}</span>)} (Level {r.level})</dd>
                            {r.fix && <><dt>How to fix</dt><dd>{r.fix}</dd></>}
                            <dt>Rule</dt>
                            <dd><code>{r.rule}</code>{r.help_url && <> · <a href={r.help_url} target="_blank" rel="noreferrer">axe-core guidance<ExternalLink size={11} aria-hidden style={{ marginLeft: 3 }} /></a></>}</dd>
                            <dt>Pages</dt><dd>{r.pages.map(pathOf).join(', ')}</dd>
                          </dl>
                          <table className="t auto-els">
                            <caption className="sr-only">Elements affected by {r.help}</caption>
                            <thead><tr><th>Element</th><th>Code</th><th>Pages</th></tr></thead>
                            <tbody>
                              {r.elements.map((e) => (
                                <tr key={`${e.selector}|${e.html}`}>
                                  <td className="mono">{e.selector}</td>
                                  <td><code className="auto-html">{e.html}</code></td>
                                  <td className="faint">{e.pages.map(pathOf).join(', ')}</td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                          {r.element_count > r.elements.length && <p className="faint" style={{ fontSize: 12 }}>Showing {r.elements.length} of {r.element_count} elements.</p>}
                        </div>
                      )}
                    </section>
                  );
                })}
              </div>
            )}
    </div>
  );
}
