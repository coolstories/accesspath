import {
  Check, CircleCheck, CircleDashed, CircleHelp, Copy, LoaderCircle, OctagonX, Route as RouteIcon, TriangleAlert, Wrench, X,
} from 'lucide-react';
import {
  cloneElement, useEffect, useId, useRef, useState, type KeyboardEvent, type ReactElement, type ReactNode,
} from 'react';
import { createPortal } from 'react-dom';
import type { FindingStatus, Reach, Severity } from '../../lib/audit';
import { parseUnifiedDiff, snippetDiff, type DiffLine } from '../../lib/diff';

export const ICON = 16;

// ---------------------------------------------------------------------------------------------- status language

export const REACH: Record<Reach, { label: string; cls: string; icon: ReactElement }> = {
  reachable: { label: 'Reached by keyboard', cls: 'success', icon: <CircleCheck size={ICON} aria-hidden /> },
  barrier: { label: 'Barrier', cls: 'danger', icon: <OctagonX size={ICON} aria-hidden /> },
  suspected: { label: 'Failed once', cls: 'warning', icon: <TriangleAlert size={ICON} aria-hidden /> },
  unknown: { label: 'Not checked', cls: 'plain', icon: <CircleDashed size={ICON} aria-hidden /> },
  checking: { label: 'Checking', cls: 'accent', icon: <LoaderCircle size={ICON} aria-hidden className="spin" /> },
};

export const FSTATUS: Record<FindingStatus, { label: string; cls: string; icon: ReactElement; help: string }> = {
  confirmed: { label: 'Confirmed barrier', cls: 'danger', icon: <OctagonX size={14} aria-hidden />, help: 'Failed with the keyboard, then failed again when reproduced from scratch, while a mouse succeeded.' },
  potential: { label: 'Potential barrier', cls: 'warning', icon: <TriangleAlert size={14} aria-hidden />, help: 'Failed with the keyboard once but did not fail again when reproduced. Not counted as a barrier.' },
  inconclusive: { label: 'Inconclusive', cls: 'plain', icon: <CircleHelp size={14} aria-hidden />, help: 'The evidence was not enough to decide.' },
  dependent: { label: 'Not tested', cls: 'plain', icon: <CircleDashed size={14} aria-hidden />, help: 'Reachable only through another barrier, so the keyboard could not get here to test it.' },
  agent_failure: { label: 'Test did not finish', cls: 'plain', icon: <CircleDashed size={14} aria-hidden />, help: 'The test itself did not finish (timeout, cancelled, or no independent completion check).' },
  site_error: { label: 'Website error', cls: 'warning', icon: <TriangleAlert size={14} aria-hidden />, help: 'The website failed for both agents.' },
  resolved: { label: 'Resolved', cls: 'success', icon: <CircleCheck size={14} aria-hidden />, help: 'A repair was verified on a copy of the source and the task then completed by keyboard.' },
  passed: { label: 'Passed', cls: 'success', icon: <CircleCheck size={14} aria-hidden />, help: 'Both agents completed the task, and the outcome was verified.' },
};

export const SEV: Record<Severity, { label: string; cls: string }> = {
  critical: { label: 'Critical', cls: 'danger' },
  serious: { label: 'Serious', cls: 'warning' },
  moderate: { label: 'Moderate', cls: 'plain' },
};

export function StatusBadge({ status }: { status: FindingStatus }) {
  const s = FSTATUS[status];
  return <Tooltip text={s.help}><span className={`badge ${s.cls}`}>{s.icon}{s.label}</span></Tooltip>;
}

export function ReachBadge({ reach }: { reach: Reach }) {
  const s = REACH[reach];
  return <span className={`badge ${s.cls}`}>{cloneElement(s.icon, { size: 14 })}{s.label}</span>;
}

export function SeverityBadge({ severity, from }: { severity: Severity; from?: 'engine' | 'rule' }) {
  const s = SEV[severity];
  return (
    <Tooltip text={from === 'rule' ? 'Derived by AccessPath’s severity rule (Critical: unusable with no keyboard alternative; Serious: unusable control; Moderate: hover-only information).' : 'Severity from the test engine.'}>
      <span className={`badge plain`}><span className={`dot ${s.cls === 'danger' ? 'bad' : s.cls === 'warning' ? 'warn' : 'faint'}`} aria-hidden />{s.label}</span>
    </Tooltip>
  );
}

export type FixKind = 'browser_verified' | 'source_verified' | 'ai_suggestion' | 'candidate' | 'failed' | 'unverified';
export const FIXKIND: Record<FixKind, { label: string; cls: string; help: string }> = {
  source_verified: { label: 'Source repair verified', cls: 'success', help: 'A source patch was applied to a temporary copy of the site and the task then completed by keyboard.' },
  browser_verified: { label: 'Verified in the browser', cls: 'success', help: 'The same keyboard check that found the barrier passed with this fix applied to the live page in the test browser. Your source code is not changed.' },
  ai_suggestion: { label: 'AI suggestion', cls: 'accent', help: 'An edit written by AI from your source code. Nothing re-ran the site with it: review before use.' },
  candidate: { label: 'Repair candidate', cls: 'plain', help: 'A known fix pattern for this kind of barrier, not yet checked.' },
  failed: { label: 'Repair failed', cls: 'danger', help: 'The fix was applied and the keyboard check still failed.' },
  unverified: { label: 'Unverified', cls: 'plain', help: 'The fix could not be checked automatically.' },
};

export function FixBadge({ kind }: { kind: FixKind }) {
  const s = FIXKIND[kind];
  return <Tooltip text={s.help}><span className={`badge ${s.cls}`}><Wrench size={13} aria-hidden />{s.label}</span></Tooltip>;
}

export function AltBadge() {
  return <span className="badge success"><RouteIcon size={13} aria-hidden />Keyboard alternative</span>;
}

// ---------------------------------------------------------------------------------------------- tooltip

/** A tooltip on hover and keyboard focus, linked by aria-describedby. Escape hides it. */
export function Tooltip({ text, children }: { text: ReactNode; children: ReactElement }) {
  const id = useId();
  const [pos, setPos] = useState<{ x: number; y: number } | null>(null);
  const timer = useRef<number>();
  const show = (el: Element) => {
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => {
      const r = el.getBoundingClientRect();
      setPos({ x: Math.min(window.innerWidth - 290, Math.max(8, r.left)), y: r.bottom + 6 });
    }, 300);
  };
  const hide = () => { window.clearTimeout(timer.current); setPos(null); };
  useEffect(() => () => window.clearTimeout(timer.current), []);
  const child = cloneElement(children, {
    'aria-describedby': pos ? id : undefined,
    onMouseEnter: (e: any) => { children.props.onMouseEnter?.(e); show(e.currentTarget); },
    onMouseLeave: (e: any) => { children.props.onMouseLeave?.(e); hide(); },
    onFocus: (e: any) => { children.props.onFocus?.(e); show(e.currentTarget); },
    onBlur: (e: any) => { children.props.onBlur?.(e); hide(); },
    onKeyDown: (e: any) => { children.props.onKeyDown?.(e); if (e.key === 'Escape') hide(); },
    tabIndex: children.props.tabIndex ?? (['button', 'a', 'input', 'select'].includes(children.type as string) ? undefined : 0),
  });
  return (
    <>
      {child}
      {pos && createPortal(<div id={id} role="tooltip" className="tip" style={{ left: pos.x, top: pos.y }}>{text}</div>, document.body)}
    </>
  );
}

// ---------------------------------------------------------------------------------------------- tabs, segmented

export function Tabs<T extends string>({ tabs, value, onChange, label, idBase }: {
  tabs: { value: T; label: ReactNode; count?: number; danger?: boolean }[];
  value: T;
  onChange: (v: T) => void;
  label: string;
  idBase: string;
}) {
  const onKey = (e: KeyboardEvent) => {
    const i = tabs.findIndex((t) => t.value === value);
    let j = -1;
    if (e.key === 'ArrowRight') j = (i + 1) % tabs.length;
    if (e.key === 'ArrowLeft') j = (i - 1 + tabs.length) % tabs.length;
    if (e.key === 'Home') j = 0;
    if (e.key === 'End') j = tabs.length - 1;
    if (j >= 0) {
      e.preventDefault();
      onChange(tabs[j].value);
      document.getElementById(`${idBase}-tab-${tabs[j].value}`)?.focus();
    }
  };
  return (
    <div className="tabs" role="tablist" aria-label={label} onKeyDown={onKey}>
      {tabs.map((t) => (
        <button key={t.value} id={`${idBase}-tab-${t.value}`} role="tab" type="button" aria-selected={t.value === value}
          aria-controls={`${idBase}-panel`} tabIndex={t.value === value ? 0 : -1} onClick={() => onChange(t.value)}>
          {t.label}
          {t.count != null && <span className={`count${t.danger && t.count ? ' danger' : ''}`}>{t.count}</span>}
        </button>
      ))}
    </div>
  );
}

export function Segmented<T extends string>({ value, onChange, options, label, size }: {
  value: T;
  onChange: (v: T) => void;
  options: { value: T; label: ReactNode; title?: string }[];
  label: string;
  size?: 'sm';
}) {
  const id = useId();
  const onKey = (e: KeyboardEvent) => {
    const i = options.findIndex((o) => o.value === value);
    let j = -1;
    if (e.key === 'ArrowRight' || e.key === 'ArrowDown') j = (i + 1) % options.length;
    if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') j = (i - 1 + options.length) % options.length;
    if (j >= 0) {
      e.preventDefault();
      onChange(options[j].value);
      document.getElementById(`${id}-${j}`)?.focus();
    }
  };
  return (
    <div className="seg" role="radiogroup" aria-label={label} onKeyDown={onKey} data-size={size}>
      {options.map((o, i) => (
        <button key={o.value} id={`${id}-${i}`} type="button" role="radio" aria-checked={o.value === value}
          tabIndex={o.value === value ? 0 : -1} title={o.title} onClick={() => onChange(o.value)}>{o.label}</button>
      ))}
    </div>
  );
}

// ---------------------------------------------------------------------------------------------- misc

export function Empty({ icon, title, children, actions, level = 2 }: { icon?: ReactNode; title: string; children?: ReactNode; actions?: ReactNode; level?: 1 | 2 | 3 }) {
  const H = `h${level}` as 'h1' | 'h2' | 'h3';
  return (
    <div className="empty">
      {icon}
      <H className="empty-title">{title}</H>
      {children && <p>{children}</p>}
      {actions && <div className="actions">{actions}</div>}
    </div>
  );
}

export function CopyButton({ text, label = 'Copy' }: { text: string; label?: string }) {
  const [done, setDone] = useState(false);
  return (
    <button type="button" className="btn ghost sm" onClick={() => {
      void navigator.clipboard?.writeText(text).then(() => { setDone(true); window.setTimeout(() => setDone(false), 1400); });
    }} aria-label={done ? 'Copied' : `${label} to clipboard`}>
      {done ? <Check size={14} aria-hidden /> : <Copy size={14} aria-hidden />}{done ? 'Copied' : label}
    </button>
  );
}

export function CodeBlock({ title, code, lang }: { title: string; code: string; lang?: string }) {
  return (
    <div className="code">
      <div className="code-head"><span className="name">{title}</span>{lang && <span className="faint">{lang}</span>}<span className="grow" /><CopyButton text={code} /></div>
      <pre tabIndex={0} aria-label={`${title} code`}>{code}</pre>
    </div>
  );
}

function DiffTable({ lines }: { lines: DiffLine[] }) {
  return (
    <div className="diff-scroll" tabIndex={0} role="region" aria-label="Code changes">
      <table className="diff">
        <tbody>
          {lines.filter((l) => l.kind !== 'file').map((l, i) => (
            <tr key={i} className={l.kind}>
              {l.kind === 'hunk' ? <td colSpan={4}>{l.text}</td> : (
                <>
                  <td className="n">{l.oldNo ?? ''}</td>
                  <td className="n">{l.newNo ?? ''}</td>
                  <td className="m" aria-label={l.kind === 'add' ? 'added' : l.kind === 'del' ? 'removed' : undefined}>{l.kind === 'add' ? '+' : l.kind === 'del' ? '−' : ' '}</td>
                  <td>{l.text}</td>
                </>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function DiffView({ title, diff, before, after, badge }: { title: string; diff?: string; before?: string; after?: string; badge?: ReactNode }) {
  const lines = diff ? parseUnifiedDiff(diff) : snippetDiff(before || '', after || '');
  const copy = diff || after || '';
  const adds = lines.filter((l) => l.kind === 'add').length;
  const dels = lines.filter((l) => l.kind === 'del').length;
  return (
    <div className="code">
      <div className="code-head">
        <span className="name ellipsis">{title}</span>
        <span className="ok num">+{adds}</span><span className="bad num">−{dels}</span>
        {badge}
        <span className="grow" />
        <CopyButton text={copy} label={diff ? 'Copy patch' : 'Copy fix'} />
      </div>
      <DiffTable lines={lines} />
    </div>
  );
}

export function Shot({ src, alt, caption, className, fallback = null }: { src: string | null | undefined; alt: string; caption?: string; className?: string; fallback?: ReactNode }) {
  const [broken, setBroken] = useState(false);
  const [open, setOpen] = useState(false);
  const closeRef = useRef<HTMLButtonElement>(null);
  useEffect(() => { setBroken(false); }, [src]);
  useEffect(() => {
    if (!open) return;
    const prev = document.activeElement as HTMLElement | null;
    closeRef.current?.focus();
    const on = (e: globalThis.KeyboardEvent) => { if (e.key === 'Escape') setOpen(false); };
    window.addEventListener('keydown', on);
    return () => { window.removeEventListener('keydown', on); prev?.focus(); };
  }, [open]);
  if (!src || broken) return <>{fallback}</>;
  return (
    <>
      <button type="button" className="shotbtn" onClick={() => setOpen(true)} aria-label={`Enlarge: ${alt}`} style={{ all: 'unset', display: 'block', cursor: 'zoom-in', width: '100%' }}>
        <img src={src} alt={alt} className={className} loading="lazy" onError={() => setBroken(true)} />
      </button>
      {open && createPortal(
        <div className="lightbox" role="dialog" aria-modal="true" aria-label={alt} onClick={() => setOpen(false)}>
          <figure onClick={(e) => e.stopPropagation()}>
            <img src={src} alt={alt} />
            <figcaption><span>{caption || alt}</span><button ref={closeRef} type="button" className="btn sm" onClick={() => setOpen(false)}><X size={14} aria-hidden />Close</button></figcaption>
          </figure>
        </div>, document.body)}
    </>
  );
}

export function Metric({ label, value, sub, icon }: { label: ReactNode; value: ReactNode; sub?: ReactNode; icon?: ReactNode }) {
  return (
    <div className="metric">
      <div className="l">{icon}{label}</div>
      <div className="v">{value}</div>
      {sub && <div className="s">{sub}</div>}
    </div>
  );
}

export function Kbd({ children }: { children: ReactNode }) {
  return <kbd>{children}</kbd>;
}
