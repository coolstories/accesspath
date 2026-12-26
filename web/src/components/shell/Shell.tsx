import { Command } from 'cmdk';
import {
  ChartColumn, FlaskConical, History, LayoutDashboard, Menu, Moon, PanelLeftClose, PanelLeftOpen, Plus, Search, Settings, Share2,
  ShieldAlert, Sun, Wrench, Keyboard as KeyboardIcon, Play, FileText,
} from 'lucide-react';
import { createContext, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { api, type AuditRecord } from '../../lib/api';
import { ago, host } from '../../lib/format';

const STATUS_WORD: Record<string, string> = { scheduled: 'Waiting for reset', queued: 'Queued', running: 'Running', finished: 'Finished', error: 'Error', cancelled: 'Stopped' };
import { usePref, useTheme } from '../../lib/prefs';
import { href, navigate } from '../../lib/router';
import { isCloud, useConfig } from '../../lib/config';
import { limitMessages, usageText, useCloudLimits } from '../../lib/limits';

export function Mark({ size = 22 }: { size?: number }) {
  // Three states and two routes: one reached, one blocked.
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true">
      <rect x="0.5" y="0.5" width="23" height="23" rx="6" fill="var(--text)" />
      <path d="M8 8.5 L16 8.5 M8 8.5 L8 15.5" stroke="var(--bg)" strokeWidth="1.6" strokeLinecap="round" />
      <path d="M8 15.5 L16 15.5" stroke="var(--bg)" strokeWidth="1.6" strokeLinecap="round" strokeDasharray="1.6 2.2" />
      <circle cx="8" cy="8.5" r="2.2" fill="var(--bg)" />
      <circle cx="16" cy="8.5" r="2.2" fill="var(--bg)" />
      <circle cx="8" cy="15.5" r="2.2" fill="var(--bg)" />
      <circle cx="16.2" cy="15.5" r="2.2" fill="none" stroke="var(--bg)" strokeWidth="1.4" />
    </svg>
  );
}

export interface Crumb { label: string; to?: string }
interface ShellState { crumbs: Crumb[]; actions: ReactNode }
const ShellCtx = createContext<(s: ShellState) => void>(() => undefined);

/** Pages declare their breadcrumbs and top-bar actions. */
export function useShell(crumbs: Crumb[], actions: ReactNode = null, deps: unknown[] = []): void {
  const set = useContext(ShellCtx);
  useEffect(() => {
    set({ crumbs, actions });
    const last = crumbs[crumbs.length - 1]?.label;
    document.title = last ? `${last} · AccessPath` : 'AccessPath';
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
}

const NAV = [
  { to: '/', label: 'Overview', icon: LayoutDashboard, match: (p: string) => p === '/' },
  { to: '/new', label: 'New audit', icon: Plus, match: (p: string) => p === '/new' },
  { to: '/audits', label: 'Audit history', icon: History, match: (p: string) => p === '/audits' || p.startsWith('/audits/') },
  { to: '/graph', label: 'Accessibility graph', icon: Share2, match: (p: string) => p.startsWith('/graph') },
  { to: '/findings', label: 'Findings', icon: ShieldAlert, match: (p: string) => p.startsWith('/findings') },
  { to: '/repairs', label: 'Repairs', icon: Wrench, match: (p: string) => p.startsWith('/repairs') },
  { to: '/benchmarks', label: 'Benchmarks', icon: ChartColumn, match: (p: string) => p.startsWith('/benchmarks') },
];

export function Shell({ path, children }: { path: string; children: ReactNode }) {
  const [state, setState] = useState<ShellState>({ crumbs: [], actions: null });
  const [collapsed, setCollapsed] = usePref('sidebar-collapsed', false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [palette, setPalette] = useState(false);
  const [theme, setTheme] = useTheme();
  const cloud = isCloud(useConfig());
  const limits = useCloudLimits(cloud);
  const mainRef = useRef<HTMLElement>(null);

  useEffect(() => {
    const on = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setPalette((p) => !p);
      }
    };
    window.addEventListener('keydown', on);
    return () => window.removeEventListener('keydown', on);
  }, []);
  useEffect(() => { setMobileOpen(false); }, [path]);
  // Phone-width menu: focus moves into it, Escape or a tap outside closes it, and focus goes back to the menu button.
  const menuBtn = useRef<HTMLButtonElement>(null);
  const sideRef = useRef<HTMLElement>(null);
  const closeMobile = () => { setMobileOpen(false); menuBtn.current?.focus(); };
  useEffect(() => {
    if (!mobileOpen) return;
    window.requestAnimationFrame(() => (sideRef.current?.querySelector('a[aria-current="page"], a') as HTMLElement | null)?.focus());
    const on = (e: KeyboardEvent) => { if (e.key === 'Escape') closeMobile(); };
    window.addEventListener('keydown', on);
    return () => window.removeEventListener('keydown', on);
  }, [mobileOpen]); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <ShellCtx.Provider value={setState}>
      <a className="skip" href="#main" onClick={(e) => { e.preventDefault(); mainRef.current?.focus(); }}>Skip to content</a>
      <div className="app" data-collapsed={collapsed} data-mobile-open={mobileOpen}>
        {mobileOpen && <div className="mobile-scrim" onClick={closeMobile} aria-hidden />}
        <aside className="sidebar" aria-label="Primary" ref={sideRef}>
          <a className="brand" href={href('/')} aria-label="AccessPath overview"><Mark /><span className="label">AccessPath</span></a>
          <nav className="nav" aria-label="Main">
            {NAV.map((n) => {
              const on = n.match(path);
              return (
                <a key={n.to} href={href(n.to)} aria-current={on ? 'page' : undefined} title={collapsed ? n.label : undefined}>
                  <n.icon size={16} aria-hidden /><span className="label">{n.label}</span>
                </a>
              );
            })}
          </nav>
          <div className="nav foot">
            {!cloud && <a href={href('/demo')} aria-current={path.startsWith('/demo') ? 'page' : undefined} title={collapsed ? 'Demo' : undefined}><Play size={16} aria-hidden /><span className="label">Demo</span></a>}
            <a href={href('/settings')} aria-current={path.startsWith('/settings') ? 'page' : undefined} title={collapsed ? 'Settings' : undefined}><Settings size={16} aria-hidden /><span className="label">Settings</span></a>
            <button type="button" className="navbtn" onClick={() => setCollapsed(!collapsed)} aria-expanded={!collapsed} aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}>
              {collapsed ? <PanelLeftOpen size={16} aria-hidden /> : <PanelLeftClose size={16} aria-hidden />}<span className="label">Collapse</span>
            </button>
          </div>
        </aside>
        <div className="main">
          <header className="topbar">
            <button ref={menuBtn} type="button" className="btn ghost icon mobile-only" onClick={() => setMobileOpen(!mobileOpen)} aria-label="Navigation menu" aria-expanded={mobileOpen}><Menu size={16} aria-hidden /></button>
            <nav className="crumbs" aria-label="Breadcrumb">
              <ol>
                {state.crumbs.map((c, i) => (
                  <li key={`${c.label}-${i}`} className={i < state.crumbs.length - 1 ? '' : 'ellipsis'}>
                    {c.to && i < state.crumbs.length - 1 ? <a href={href(c.to)}>{c.label}</a> : <span aria-current="page" className="ellipsis">{c.label}</span>}
                  </li>
                ))}
              </ol>
            </nav>
            <div className="actions">
              {limits && (limits.you.owner
                ? <a className="faint" style={{ fontSize: 12.5, whiteSpace: 'nowrap' }} href="/owner">{usageText(limits)}</a>
                : <span className="faint" style={{ fontSize: 12.5, whiteSpace: 'nowrap' }} title="Your AI spend on this server today (UTC day). It resets at 00:00 UTC.">{usageText(limits)}</span>)}
              {state.actions}
              <button type="button" className="btn ghost sm" onClick={() => setPalette(true)} aria-label="Open command menu" aria-keyshortcuts="Meta+K Control+K">
                <Search size={14} aria-hidden /><span className="hide-sm">Search</span><kbd>⌘K</kbd>
              </button>
            </div>
          </header>
          {limitMessages(limits).map((b) => (
            <div key={b.kind} className="limit-banner" role="status" data-limit={b.kind}>{b.text}</div>
          ))}
          <main id="main" ref={mainRef} className="content" tabIndex={-1}>{children}</main>
        </div>
      </div>
      <Palette open={palette} setOpen={setPalette} theme={theme} setTheme={setTheme} cloud={cloud} />
      <div id="live-polite" className="sr-only" aria-live="polite" />
      <div id="live-assertive" className="sr-only" aria-live="assertive" />
    </ShellCtx.Provider>
  );
}

function Palette({ open, setOpen, theme, setTheme, cloud }: { open: boolean; setOpen: (v: boolean) => void; theme: string; setTheme: (t: 'light' | 'dark' | 'system') => void; cloud: boolean }) {
  const [audits, setAudits] = useState<AuditRecord[]>([]);
  useEffect(() => { if (open) api.audits(30).then(setAudits).catch(() => undefined); }, [open]);
  const go = (to: string) => { setOpen(false); navigate(to); };
  const dark = theme === 'dark' || (theme === 'system' && document.documentElement.dataset.theme === 'dark');
  const pages = useMemo(() => [...NAV, ...(cloud ? [] : [{ to: '/demo', label: 'Demo', icon: Play }]), { to: '/settings', label: 'Settings', icon: Settings }], [cloud]);
  return (
    <Command.Dialog open={open} onOpenChange={setOpen} label="Command menu" loop>
      <Command.Input placeholder="Go to a page, open an audit, run an action…" />
      <Command.List>
        <Command.Empty>Nothing matches.</Command.Empty>
        <Command.Group heading="Actions">
          <Command.Item onSelect={() => go('/new')}><Plus size={16} aria-hidden />New audit</Command.Item>
          {!cloud && <Command.Item onSelect={() => go('/demo')}><FlaskConical size={16} aria-hidden />Run the demo audit</Command.Item>}
          <Command.Item onSelect={() => { setTheme(dark ? 'light' : 'dark'); setOpen(false); }}>{dark ? <Sun size={16} aria-hidden /> : <Moon size={16} aria-hidden />}Switch to {dark ? 'light' : 'dark'} theme</Command.Item>
          <Command.Item onSelect={() => { go('/settings'); window.setTimeout(() => document.getElementById('shortcuts')?.scrollIntoView({ block: 'start' }), 80); }}><KeyboardIcon size={16} aria-hidden />Keyboard shortcuts</Command.Item>
        </Command.Group>
        <Command.Group heading="Go to">
          {pages.map((p) => <Command.Item key={p.to} value={`go ${p.label}`} onSelect={() => go(p.to)}><p.icon size={16} aria-hidden />{p.label}</Command.Item>)}
        </Command.Group>
        {audits.length > 0 && (
          <Command.Group heading="Recent audits">
            {audits.map((a) => (
              <Command.Item key={a.id} value={`audit ${host(a.start_url)} ${a.start_url} ${a.id}`} onSelect={() => go(`/audits/${a.id}`)}>
                <FileText size={16} aria-hidden />{host(a.start_url)}<span className="hint">{STATUS_WORD[a.status] || a.status} · {ago(a.created_at * 1000)}</span>
              </Command.Item>
            ))}
          </Command.Group>
        )}
      </Command.List>
    </Command.Dialog>
  );
}
