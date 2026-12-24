import { ClipboardCheck, UserCheck } from 'lucide-react';
import { useEffect, useMemo, useState } from 'react';
import { api, type PersonReview } from '../../lib/api';
import type { AuditModel } from '../../lib/audit';
import { navigate } from '../../lib/router';
import { Empty } from '../ui';
import { keyboardDimensions } from './Dimensions';
import { focusData } from './Focus';

export interface ReviewItem { id: string; group: string; title: string; detail: string; link?: string }

/** A short, stable id for a review item (the API accepts letters, digits and : _ . -). */
export function itemId(prefix: string, key: string): string {
  let h = 5381;
  for (let i = 0; i < key.length; i++) h = ((h << 5) + h + key.charCodeAt(i)) >>> 0;
  return `${prefix}:${h.toString(36)}`;
}

const GROUPS = ['Focus visibility', 'Focus order', 'Not tested by AccessPath'];

/** Everything in this audit that a person has to judge: what AccessPath could not decide, what it only flags, and the
 * parts of keyboard access it does not test. */
export function reviewItems(m: AuditModel): ReviewItem[] {
  const out: ReviewItem[] = [];
  const fd = focusData(m);
  const base = `/audits/${m.id}`;
  if (fd && !fd.error) {
    for (const f of fd.findings) {
      if (f.status !== 'review') continue;
      out.push({ id: `focus:${f.id}`, group: 'Focus visibility', title: f.title,
        detail: f.result === 'insufficient'
          ? 'The indicator may be too faint to see (WCAG 2.4.13 Focus Appearance, AAA). Look at it with focus on: can you see it easily?'
          : 'Not confirmed by the independent repeat. Press Tab to the control: can you see where focus is?',
        link: `${base}/focus?f=${encodeURIComponent(f.id)}` });
    }
    const inFindings = new Set(fd.findings.map((f) => f.element.fp));
    for (const c of fd.controls) {
      if (inFindings.has(c.fp)) continue;
      if (c.result === 'insufficient' || c.result === 'inconclusive') {
        out.push({ id: itemId('ctl', `${c.state}|${c.fp}`), group: 'Focus visibility',
          title: `“${c.name || c.role || c.tag}”: ${c.result === 'insufficient' ? 'focus indicator may be faint' : 'focus visibility inconclusive'}`,
          detail: `${c.reason || ''}${c.reason ? '. ' : ''}Press Tab to it and check whether you can see where focus is.`,
          link: `${base}/focus` });
      }
    }
    for (const f of fd.order?.flags || []) {
      out.push({ id: `order:${f.id}`, group: 'Focus order', title: `Tab stop ${f.n}${f.state && f.state !== 'S0' ? ` (${f.state})` : ''}`, detail: `${f.text}.`, link: `${base}/focus?view=order` });
    }
    if (fd.order?.pages.length) {
      out.push({ id: 'dim:order', group: 'Focus order', title: 'The whole Tab order makes sense',
        detail: 'Tab through the page from the top: does focus follow the order in which the page is read and used (WCAG 2.4.3)?', link: `${base}/focus?view=order` });
    }
  }
  for (const d of keyboardDimensions(m)) {
    if (d.result !== 'Not tested') continue;
    out.push({ id: `dim:${d.key}`, group: 'Not tested by AccessPath', title: d.name, detail: `${d.question} ${typeof d.detail === 'string' ? d.detail : ''}`.trim() });
  }
  return out;
}

function ReviewRow({ m, item, value, onSaved }: { m: AuditModel; item: ReviewItem; value?: PersonReview; onSaved: (r: PersonReview | null) => void }) {
  const [note, setNote] = useState(value?.note || '');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => setNote(value?.note || ''), [value?.note]);
  const save = async (verdict: PersonReview['verdict'], n: string) => {
    setBusy(true); setErr(null);
    try {
      const r = await api.setReview(m.id, item.id, { verdict, note: n, label: item.title });
      onSaved(r.review);
    } catch (e) {
      setErr(e instanceof Error ? e.message : 'not saved');
    } finally {
      setBusy(false);
    }
  };
  const v = value?.verdict ?? null;
  const labels: [NonNullable<PersonReview['verdict']>, string][] = [['passes', 'Passes'], ['fails', 'Fails'], ['skip', 'Skip']];
  return (
    <li className="review-item">
      <div>
        <div style={{ fontWeight: 500 }}>
          {item.title}{' '}
          {value?.verdict && <span className="badge plain"><UserCheck size={12} aria-hidden />Reviewed by a person</span>}
        </div>
        <div className="faint" style={{ fontSize: 12.5 }}>
          {item.detail}{item.link && <> <a href={`#${item.link}`} onClick={(e) => { e.preventDefault(); navigate(item.link!); }}>Open</a></>}
        </div>
      </div>
      <div className="seg" role="group" aria-label={`Your check: ${item.title}`}>
        {labels.map(([k, l]) => (
          <button key={k} type="button" className={`v-${k}`} aria-pressed={v === k} disabled={busy} onClick={() => save(v === k ? null : k, note)}>{l}</button>
        ))}
      </div>
      <textarea aria-label={`Note: ${item.title}`} placeholder="Note (optional)" value={note} maxLength={1000}
        onChange={(e) => setNote(e.target.value)} onBlur={() => { if (note !== (value?.note || '')) save(v, note); }} />
      {err && <div className="faint" role="alert" style={{ color: 'var(--danger-text)', fontSize: 12.5 }}>Not saved: {err}</div>}
    </li>
  );
}

export function ReviewView({ m }: { m: AuditModel }) {
  const items = useMemo(() => reviewItems(m), [m]);
  const [reviews, setReviews] = useState<Record<string, PersonReview> | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api.reviews(m.id).then((r) => live && setReviews(r.reviews)).catch((e) => live && setError(e instanceof Error ? e.message : 'could not load'));
    return () => { live = false; };
  }, [m.id]);
  if (!items.length) {
    return <div className="pane-pad"><Empty icon={<ClipboardCheck size={28} aria-hidden />} title="Nothing to review">This audit left nothing for a person to judge.</Empty></div>;
  }
  const done = items.filter((i) => reviews?.[i.id]?.verdict).length;
  return (
    <div className="pane-pad" style={{ maxWidth: 980 }}>
      <div className="alert info auto-scope">
        <ClipboardCheck size={16} aria-hidden />
        <span>
          <b>For a person to check.</b> What AccessPath could not decide, what it only flags, and the parts of keyboard access it does not test.
          Your checks are saved with this audit and included in its exports, marked as reviewed by a person. They never change AccessPath’s own results.
        </span>
      </div>
      <p className="muted" style={{ margin: '10px 0' }}>{done} of {items.length} checked.</p>
      {error && <div className="alert warning">Your saved checks could not be loaded ({error}).</div>}
      {GROUPS.map((g) => {
        const list = items.filter((i) => i.group === g);
        if (!list.length) return null;
        return (
          <section key={g}>
            <h2 className="sec-title">{g} <span className="faint" style={{ fontWeight: 400 }}>{list.length}</span></h2>
            <ul className="plain-list" style={{ listStyle: 'none', paddingLeft: 0 }}>
              {list.map((i) => <ReviewRow key={i.id} m={m} item={i} value={reviews?.[i.id]} onSaved={(r) => setReviews((old) => {
                const next = { ...(old || {}) };
                if (r) next[i.id] = r; else delete next[i.id];
                return next;
              })} />)}
            </ul>
          </section>
        );
      })}
    </div>
  );
}
