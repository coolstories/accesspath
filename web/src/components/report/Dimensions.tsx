import { CircleCheck, CircleDashed, OctagonX, TriangleAlert } from 'lucide-react';
import type { ReactNode } from 'react';
import { type AuditModel, auditCounts, reachability } from '../../lib/audit';
import { navigate } from '../../lib/router';
import { focusData } from './Focus';

type Tone = 'pass' | 'fail' | 'review' | 'none';

interface Dim {
  key: string;
  name: string;
  question: string;
  tone: Tone;
  result: string;
  detail: ReactNode;
  link?: { label: string; to: string };
}

const ICON: Record<Tone, ReactNode> = {
  pass: <CircleCheck size={16} aria-hidden style={{ color: 'var(--success)' }} />,
  fail: <OctagonX size={16} aria-hidden style={{ color: 'var(--danger-text)' }} />,
  review: <TriangleAlert size={16} aria-hidden style={{ color: 'var(--warning)' }} />,
  none: <CircleDashed size={16} aria-hidden style={{ color: 'var(--text-3, var(--text-2))' }} />,
};

const plural = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;

/** One row per dimension of keyboard access, each with its own result and denominator. There is deliberately no overall
 * score: a control can be reachable and still unusable (focus invisible, wrong order), and "not tested" stays visible. */
export function keyboardDimensions(m: AuditModel): Dim[] {
  const reach = reachability(m.pages, m.edges, m.stats);
  const c = auditCounts(m, reach);
  const states = c.pages + c.views;
  const fd = focusData(m);
  const fs = fd?.summary;
  const dims: Dim[] = [];
  const base = `/audits/${m.id}`;

  dims.push({
    key: 'reach', name: 'Reachability', question: 'Can the keyboard get to every page and view a mouse can?',
    tone: !states ? 'none' : c.reachedByKeyboard < c.reachedByMouse ? 'fail' : 'pass',
    result: !states ? 'Not tested' : `${c.reachedByKeyboard} of ${c.reachedByMouse} reached`,
    detail: !states ? 'The crawl did not record any page.' : `Pages and in-page views reached from the start page by keyboard, out of those a mouse reached (${plural(states, 'state')} found).`,
    link: { label: 'Graph', to: `${base}/graph` },
  });

  const checked = c.checkedByKeyboard;
  dims.push({
    key: 'operate', name: 'Operability', question: 'Does pressing each control do what clicking it does?',
    tone: !checked ? 'none' : c.failedByKeyboard ? 'fail' : 'pass',
    result: !checked ? 'Not tested' : `${c.workedByKeyboard} of ${checked} worked`,
    detail: !checked ? 'No control effect was compared with the keyboard.'
      : <>Controls whose mouse effect was reproduced with Enter or Space.{c.notCheckedByKeyboard ? ` ${plural(c.notCheckedByKeyboard, 'control')} not checked.` : ''}{c.barriers.controls ? ` ${plural(c.barriers.controls, 'confirmed barrier')}.` : ''}</>,
    link: { label: 'Findings', to: `${base}/findings` },
  });

  if (fd && fs && !fd.error) {
    const k = fs.counts;
    const missing = (k.missing || 0) + (k.obscured || 0);
    const unsure = (k.inconclusive || 0) + (k.not_tested || 0);
    dims.push({
      key: 'focus', name: 'Focus visibility', question: 'Can a sighted keyboard user see where focus is?',
      tone: fs.confirmed_failures ? 'fail' : missing || k.insufficient ? 'review' : fs.reached ? 'pass' : 'none',
      result: fs.reached ? `${k.visible || 0} of ${fs.reached} visible` : 'Not tested',
      detail: <>Controls reached by Tab: {k.visible || 0} visible, {k.missing || 0} without a visible indicator{k.obscured ? `, ${k.obscured} hidden by other content` : ''}{k.insufficient ? `, ${k.insufficient} faint (review)` : ''}{unsure ? `, ${unsure} inconclusive or not tested` : ''}. {plural(fs.confirmed_failures, 'failure')} confirmed by an independent repeat.</>,
      link: { label: 'Focus visibility', to: `${base}/focus` },
    });
  } else {
    dims.push({
      key: 'focus', name: 'Focus visibility', question: 'Can a sighted keyboard user see where focus is?', tone: 'none',
      result: 'Not tested', detail: fd?.error ? `The check did not complete (${fd.error}).` : 'This audit ran before AccessPath checked focus visibility. Run it again to test it.',
    });
  }

  const ord = fd && !fd.error ? fd.order : undefined;
  if (ord && !ord.error && ord.pages.length) {
    const n = ord.flags.length;
    const stops = ord.pages.reduce((t, p) => t + p.stops.length, 0);
    dims.push({
      key: 'order', name: 'Focus order', question: 'Does Tab move through the page in an order that keeps its meaning?',
      tone: n ? 'review' : 'none',
      result: n ? `Needs review (${n})` : 'No order problems spotted',
      detail: <>{n ? `${plural(n, 'possible problem')} (focus moving back up the page, large jumps, stops that cannot be seen) in ${plural(stops, 'Tab stop')}.` : `${plural(stops, 'Tab stop')} drawn in order; nothing stood out.`} Whether the order keeps the page’s meaning (WCAG 2.4.3) is for a person to judge: review recommended.</>,
      link: { label: 'Focus order', to: `${base}/focus?view=order` },
    });
  } else {
    dims.push({
      key: 'order', name: 'Focus order', question: 'Does Tab move through the page in an order that keeps its meaning?',
      tone: 'none', result: 'Not tested', detail: 'This audit did not record the Tab order on the page. Run it again, or check the order by hand (WCAG 2.4.3).',
    });
  }

  const tasks = m.findings.filter((f) => f.isTask && !f.raw?.variant_of && f.raw?.workflow?.kind !== 'navigation');
  const done = tasks.filter((f) => f.status === 'passed' || f.status === 'resolved').length;
  const failed = tasks.filter((f) => f.status === 'confirmed' || f.status === 'resolved').length;
  const unsureTasks = tasks.length - tasks.filter((f) => ['passed', 'confirmed', 'resolved'].includes(f.status)).length;
  dims.push({
    key: 'tasks', name: 'Task completion', question: 'Can whole everyday tasks be finished by keyboard alone?',
    tone: !tasks.length ? 'none' : failed ? 'fail' : unsureTasks ? 'review' : 'pass',
    result: !tasks.length ? 'Not tested' : `${tasks.filter((f) => f.status === 'passed').length} of ${tasks.length} completed`,
    detail: !tasks.length ? (m.depth === 'quick' ? 'Quick audits do not run tasks.' : 'No task was run.')
      : <>Tasks run by a mouse agent and a keyboard-only agent.{failed ? ` ${plural(failed, 'confirmed barrier')}.` : ''}{unsureTasks ? ` ${unsureTasks} inconclusive or unfinished.` : ''}{done && m.findings.some((f) => f.status === 'resolved') ? ' A resolved task still fails on the live site; its repair was verified on a copy.' : ''}</>,
    link: tasks.length ? { label: 'Workflows', to: `${base}/workflows` } : undefined,
  });

  dims.push({
    key: 'at', name: 'Screen readers and other assistive technology', question: 'Does it work with the tools people actually use?',
    tone: 'none', result: 'Not tested', detail: 'AccessPath drives a browser with a keyboard. It does not run screen readers, switch access or voice control; test with them and with people who use them.',
  });
  return dims;
}

export function KeyboardDimensions({ m }: { m: AuditModel }) {
  const dims = keyboardDimensions(m);
  return (
    <div className="dims">
      <p className="faint" style={{ fontSize: 12.5, margin: '0 0 8px' }}>
        Each part of keyboard access is reported on its own, with what it was measured against. There is no overall score: passing one part says nothing about the others.
      </p>
      <table className="t">
        <caption className="sr-only">Keyboard access by dimension</caption>
        <thead><tr><th scope="col">Dimension</th><th scope="col">Result</th><th scope="col">What was measured</th></tr></thead>
        <tbody>
          {dims.map((d) => (
            <tr key={d.key}>
              <th scope="row" style={{ fontWeight: 500, whiteSpace: 'nowrap' }}>{d.name}<div className="faint" style={{ fontSize: 12, fontWeight: 400, whiteSpace: 'normal' }}>{d.question}</div></th>
              <td style={{ whiteSpace: 'nowrap' }}><span className="row" style={{ gap: 6 }}>{ICON[d.tone]}{d.result}</span></td>
              <td style={{ fontSize: 13 }}>
                {d.detail}
                {d.link && <> <a href={`#${d.link.to}`} onClick={(e) => { e.preventDefault(); navigate(d.link!.to); }}>{d.link.label}</a></>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

