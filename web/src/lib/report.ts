/** Report helpers shared by the findings, repairs and impact views. Every value is read from the audit model. */
import type { FixKind } from '../components/ui';
import { type AuditModel, type FindingRec, type FixRec, restoredBy } from './audit';
import { routeTo } from './graph';
import { short } from './format';

export interface RepairItem {
  id: string;
  findingId: string;
  kind: FixKind;
  title: string;
  why: string;
  control: string;
  pageLabel: string;
  lang?: string;
  before?: string;
  after?: string;
  diff?: string;
  file?: string;
  note?: string;
  shots?: { before?: string | null; after?: string | null };
  shotCaptions?: { before: string; after: string };
  source: 'pattern' | 'ai-source' | 'deep-repair' | 'deep-source' | 'focus';
  verification: { label: string; before: string; after: string; tone?: 'good' | 'bad' | null }[];
  regression?: { filename: string; code: string } | null;
}

export function fixKind(fx: FixRec): FixKind {
  if (fx.verified) return 'browser_verified';
  if ((fx.note || '').startsWith('with the fix, the keyboard still fails')) return 'failed';
  return 'unverified';
}

const NOT_MEASURED = 'Not measured';

const cap = (t: string) => t.charAt(0).toUpperCase() + t.slice(1);

export function repairItems(m: AuditModel): RepairItem[] {
  const out: RepairItem[] = [];
  const pageLabel = (sid?: string) => m.pages.find((p) => p.id === sid)?.label || sid || '';
  for (const fx of Object.values(m.fixes)) {
    const f = m.findings.find((x) => x.id === fx.finding_id);
    const k = fixKind(fx);
    const kbAfter = k === 'browser_verified' ? 'Works' : k === 'failed' ? 'Still fails' : NOT_MEASURED;
    out.push({
      id: `fix:${fx.finding_id}`, findingId: fx.finding_id, kind: k, title: fx.title, why: fx.why, control: controlName(fx.name),
      pageLabel: pageLabel(fx.state || f?.state), lang: fx.lang, before: fx.before, after: fx.after, note: fx.note, shots: fx.shots,
      source: 'pattern',
      verification: [
        { label: 'Mouse', before: 'Works', after: NOT_MEASURED },
        { label: 'Keyboard', before: 'Fails (confirmed twice)', after: kbAfter, tone: k === 'browser_verified' ? 'good' : k === 'failed' ? 'bad' : null },
        { label: 'Where it was checked', before: 'Live page', after: k === 'unverified' ? NOT_MEASURED : 'Live page with the fix applied in the test browser' },
        { label: 'Your source code', before: '—', after: 'Not changed' },
      ],
    });
    const src = fx.source;
    if (src?.diff) {
      out.push({
        id: `src:${fx.finding_id}`, findingId: fx.finding_id, kind: 'ai_suggestion', title: `Edit ${src.file || 'source file'}`,
        why: src.explanation || fx.why, control: controlName(fx.name), pageLabel: pageLabel(fx.state || f?.state), diff: src.diff, file: src.file,
        note: src.note, source: 'ai-source',
        verification: [
          { label: 'Keyboard', before: 'Fails (confirmed twice)', after: NOT_MEASURED },
          { label: 'Site re-run with this edit', before: '—', after: NOT_MEASURED },
        ],
      });
    }
  }
  for (const f of m.findings) {
    const rep = f.repair;
    if (rep && Array.isArray(rep.attempts) && rep.attempts.length) {
      const ok = !!rep.verified;
      const att = [...rep.attempts].reverse().find((a: any) => a.verified) || rep.attempts[rep.attempts.length - 1] || {};
      const cmp = att.comparison || {};
      const sweep: any[] | undefined = Array.isArray(att.regression_sweep) ? att.regression_sweep : undefined;
      const specs: any[] = att.specs || (att.spec ? [att.spec] : []);
      out.push({
        id: `rep:${f.id}`, findingId: f.id, kind: ok ? 'browser_verified' : 'failed',
        title: specs.length ? cap(specs.map((x) => String(x.transform || x.op || 'repair').replace(/_/g, ' ')).join(' + ')) : 'Candidate repair',
        why: att.rationale || f.reason, control: f.name, pageLabel: pageLabel(f.state), lang: 'html',
        after: att.source_patch || (specs.length ? JSON.stringify(specs, null, 2) : undefined), source: 'deep-repair',
        note: att.error || att.verdict_reason,
        verification: [
          { label: 'Mouse task', before: f.standardCompleted ? 'Completed' : 'Did not complete', after: att.verdict === 'no_barrier' || att.verdict === 'barrier_confirmed' ? 'Completed' : att.verdict === 'app_failure' ? 'Did not complete' : NOT_MEASURED },
          { label: 'Keyboard task', before: f.keyboardCompleted ? 'Completed' : 'Did not complete', after: att.verdict === 'no_barrier' || ok ? 'Completed' : att.verdict === 'barrier_confirmed' ? 'Did not complete' : NOT_MEASURED, tone: ok ? 'good' : att.verdict === 'barrier_confirmed' ? 'bad' : null },
          { label: 'Barrier resolved', before: 'No', after: cmp.barrier_resolved == null ? NOT_MEASURED : cmp.barrier_resolved ? 'Yes' : 'No' },
          { label: 'New barriers', before: '—', after: Array.isArray(cmp.new_barriers) ? (cmp.new_barriers.length ? `${cmp.new_barriers.length} found` : 'None found') : NOT_MEASURED },
          { label: 'Other tasks re-run with the repair', before: '—', after: sweep == null ? NOT_MEASURED : sweep.length === 0 ? 'None to re-run' : `${sweep.filter((x) => !x.regressed).length} of ${sweep.length} still pass`, tone: sweep && sweep.some((x) => x.regressed) ? 'bad' : null },
        ],
        regression: f.regressionTest,
      });
    }
    const sr = f.sourceRepair;
    if (sr && (sr.diff || (sr.attempts || []).some((a: any) => a.diff))) {
      const last = [...(sr.attempts || [])].reverse().find((a: any) => a.diff) || {};
      out.push({
        id: `srcr:${f.id}`, findingId: f.id, kind: sr.verified ? 'source_verified' : 'failed', title: `Source patch${sr.file ? ` for ${sr.file}` : ''}`,
        why: last.rationale || sr.method || '', control: f.name, pageLabel: pageLabel(f.state), diff: sr.diff || last.diff, file: sr.file,
        source: 'deep-source', note: sr.note,
        verification: [
          { label: 'Keyboard task on a copy of the site', before: 'Did not complete', after: sr.verified ? 'Completed' : last.verdict ? 'Did not complete' : NOT_MEASURED, tone: sr.verified ? 'good' : 'bad' },
        ],
      });
    }
  }
  // Focus-visibility repairs (result.focus): a catalog CSS rule tested in the isolated test browser only.
  const focus = m.record?.result?.focus;
  for (const f of (focus && Array.isArray(focus.findings) ? focus.findings : []) as any[]) {
    const rep = f.repair;
    if (!rep || (rep.status !== 'verified' && rep.status !== 'failed')) continue;
    const ok = rep.status === 'verified';
    const checks: { check: string; ok: boolean; detail?: string }[] = rep.checks || [];
    out.push({
      id: `focus:${f.id}`, findingId: f.id, kind: ok ? 'browser_verified' : 'failed',
      title: `Visible focus indicator for “${short(f.element?.name || f.element?.tag || 'control', 40)}”`,
      why: rep.why || '', control: f.element?.name || f.element?.tag || '', pageLabel: pageLabel(f.state),
      lang: 'css', before: rep.code?.before, after: rep.code?.after, note: rep.note, source: 'focus',
      shots: { before: rep.shots?.focused || null, after: rep.shots?.repaired_focused || null },
      shotCaptions: { before: 'With keyboard focus, as the site is now', after: 'With keyboard focus, repair applied in the test browser' },
      verification: [
        { label: 'Visible focus indicator', before: 'None (confirmed twice)', after: ok ? 'Visible (measured twice)' : 'Not verified', tone: ok ? 'good' : 'bad' },
        ...checks.map((c) => ({ label: c.check, before: '—', after: c.ok ? 'Passed' : 'Failed', tone: (c.ok ? 'good' : 'bad') as 'good' | 'bad' })),
        { label: 'Your website', before: '—', after: 'Not changed' },
      ],
    });
  }
  return out;
}

export function controlName(name: string): string {
  const mm = name.match(/'(.+)'/);
  return mm ? mm[1] : name;
}

/** Steps a person can follow to reproduce the finding: the route from the start page, then the action. */
/** The controls a mouse-only control reveals, by name, from the follow-up checks that were left untested behind it
 * ("Use 'Plan a Trip' in what 'X' opens"): what a keyboard user never gets to. Generic parts (icons, close buttons,
 * images) are left out. */
export function revealedBy(m: AuditModel, f: FindingRec): string[] {
  if (!f.edgeId) return [];
  const out: string[] = [];
  for (const x of m.findings) {
    if (x.id === f.id || !x.id.startsWith(`${f.id}d`) || x.status !== 'dependent') continue;
    const n = /^Use '(.+?)' in what '/.exec(x.name)?.[1]?.trim();
    if (n && !/^(img|image|svg)$|icon|^close\b/i.test(n) && n !== controlName(f.name) && !out.includes(n)) out.push(n);
  }
  return out;
}

/** The control's own words: its label without the text of what it reveals (a container's text includes its popup). */
export function ownLabel(label: string, revealed: string[]): string {
  let t = label;
  for (const r of revealed) t = t.split(r).join(' ');
  t = t.replace(/\s+/g, ' ').trim();
  return t.length >= 2 ? t : label;
}

const quoteList = (xs: string[]) => xs.map((x) => `“${short(x, 50)}”`).join(xs.length === 2 ? ' and ' : ', ');
export { quoteList };

export function reproSteps(m: AuditModel, f: FindingRec): string[] {
  const steps: string[] = [];
  const start = m.pages[0];
  if (start) steps.push(`Open ${start.url}`);
  const r = routeTo(m, f.state);
  for (const e of r.edges) steps.push(`${e.how === 'hover' ? 'Hover over' : 'Click'} “${short(e.label, 60)}”`);
  if (f.isTask) {
    for (const s of f.steps) steps.push(s);
    steps.push('Repeat the same steps using only Tab, Shift+Tab, Enter, Space, the arrow keys and Escape');
  } else {
    const e = m.edges.find((x) => x.id === f.edgeId);
    const shows = revealedBy(m, f);
    const ctl = ownLabel(e?.label || controlName(f.name), shows);
    steps.push(`With the mouse, ${f.how === 'hover' ? 'hover over' : 'click'} “${short(ctl, 60)}”: ${e?.kind === 'navigate' ? 'a new page opens' : shows.length ? `${quoteList(shows)} appear` : e?.kind === 'reveal' ? 'new content appears' : 'the page changes'}`);
    steps.push(`Reload, then use only the keyboard: Tab to “${short(ctl, 60)}” and press Enter or Space`);
    steps.push(`Observed: ${e?.note || f.reason || 'the same result does not happen'}`);
  }
  return steps;
}

export function consequence(m: AuditModel, f: FindingRec): string[] {
  const out: string[] = [];
  if (f.edgeId) {
    const lost = restoredBy(m, f.edgeId);
    if (lost.length) out.push(`${lost.length} ${lost.length === 1 ? 'page or view is' : 'pages and views are'} reachable by mouse only through this control: ${lost.map((s) => m.pages.find((p) => p.id === s)?.label || s).slice(0, 4).join(', ')}${lost.length > 4 ? '…' : ''}`);
  }
  const imp = m.impact || {};
  if ((imp.lost_workflows || []).some((w: any) => w.workflow_id === f.id)) out.push('The task cannot be completed by keyboard (no other keyboard route was found).');
  const deg = (imp.degraded_workflows || []).find((w: any) => w.workflow_id === f.id);
  if (deg) out.push(`The task can be completed by keyboard only another way${deg.lost?.length ? `, losing: ${deg.lost.join(', ')}` : ''}.`);
  const alt = (imp.available_via_alternative || []).find((w: any) => w.workflow_id === f.id);
  if (alt) out.push('A keyboard user can still reach the same outcome another way.');
  const ch = (imp.unavailable_choices || []).filter((c: any) => c.workflow_id === f.id);
  for (const c of ch) out.push(`Choices unavailable by keyboard: ${c.label || c.choice || JSON.stringify(c).slice(0, 80)}`);
  if (!out.length && f.how === 'hover') out.push('Information shown on hover cannot be read by keyboard users.');
  return out;
}

/** Findings that are the same kind of control on the same page (a row of time slots) share one key. */
export function similarKey(f: FindingRec): string {
  return `${f.state}|${f.how}|${f.kind}|${controlName(f.name).replace(/\d+([.:,]\d+)*/g, '#').toLowerCase()}`;
}
