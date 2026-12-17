import { useEffect, useRef, useState } from 'react';

/**
 * The live view of a running audit (GET /api/explorations/<id>/live, Server-Sent Events): the page the engine drives
 * as a JPEG screencast, where the pointer and keyboard focus are, and a feed of what the engine does. The engine
 * observes the browser only while this stream is open, so it is opened only while the panel is shown and the browser
 * tab is visible. Everything from the website (names, addresses) is data rendered as text, never as HTML.
 */

export interface LivePage { id: string; lane: string; phase: string; url: string; idle_s: number | null; cast: boolean }

export interface LiveDesc { tag?: string; role?: string; type?: string; name?: string; box?: [number, number, number, number]; none?: boolean }

export interface LiveItem {
  seq: number;
  t: number;
  kind: string;
  page?: string;
  lane?: string;
  action?: string;
  key?: string;
  chars?: number;
  field?: string;
  target?: string;
  x?: number;
  y?: number;
  dx?: number;
  dy?: number;
  url?: string;
  what?: string;
  s?: number;
  ms?: number;
  n?: number;
  last?: string;
  error?: string;
  phase?: string;
  purpose?: string;
  model?: string;
  input_tokens?: number;
  output_tokens?: number;
  cost_usd?: number;
  cached?: boolean;
  ok?: boolean;
  of?: number;
  // a read (kind "focus" / "target"): the element and its box in page coordinates
  tag?: string;
  role?: string;
  type?: string;
  name?: string;
  box?: [number, number, number, number];
  none?: boolean;
  // filled in when the matching read arrives
  focus?: LiveDesc;
  under?: LiveDesc;
  // set when it arrives: it happened in the browser shown at that moment
  onScreen?: boolean;
}

export interface LiveFrame { page: string; lane: string; url: string; t: number; data: string; dw: number; dh: number; top?: number }

export interface Overlay {
  pointer?: { x: number; y: number; click: number; seq: number };
  focus?: { box: [number, number, number, number]; label: string; key: string; seq: number };
  under?: { box: [number, number, number, number]; seq: number };
}

export interface LiveState {
  status: 'off' | 'connecting' | 'live' | 'ended' | 'error';
  phase: string;
  pages: LivePage[];
  pinned: string | null;
  cast: string | null;
  /** The other agent of the same task run, streamed beside the first (mouse and keyboard side by side). */
  cast2: string | null;
  frame: LiveFrame | null;
  frame2: LiveFrame | null;
  items: LiveItem[]; // oldest first, capped
  overlay: Record<string, Overlay>; // by page id
  dropped: number;
  version: number;
}

export const MAX_ITEMS = 400;
const B64 = /^[A-Za-z0-9+/=]+$/;

export function emptyLive(): LiveState {
  return { status: 'off', phase: '', pages: [], pinned: null, cast: null, cast2: null, frame: null, frame2: null, items: [], overlay: {}, dropped: 0, version: 0 };
}

const clipText = (s: unknown, n = 80) => {
  const t = String(s ?? '').replace(/\s+/g, ' ').trim();
  return t.length > n ? `${t.slice(0, n - 1)}…` : t;
};

/** An element as a person would name it: role or tag, then its name in quotes. */
export function descText(d?: LiveDesc | null): string {
  if (!d) return '';
  if (d.none) return 'the page itself (nothing focused)';
  const what = d.role || (d.tag === 'input' && d.type ? `${d.type} field` : d.tag === 'a' ? 'link' : d.tag || 'element');
  return d.name ? `${what} “${clipText(d.name, 60)}”` : what;
}

const at = (i: LiveItem) => (i.x != null && i.y != null ? ` at (${Math.round(i.x)}, ${Math.round(i.y)})` : '');
const ms = (v?: number) => (v == null ? '' : v >= 1000 ? `${(v / 1000).toFixed(1)} s` : `${v} ms`);

/** One feed line. Plain text: the caller renders it as text. */
export function itemText(i: LiveItem): string {
  const err = i.error ? ` (failed: ${i.error})` : '';
  switch (i.kind) {
    case 'key': {
      const verb = i.action === 'down' ? 'Held down' : i.action === 'up' ? 'Released' : 'Pressed';
      return `${verb} ${i.key}${i.focus ? ` → focus on ${descText(i.focus)}` : ''}${err}`;
    }
    case 'type':
      return `Typed ${i.chars} character${i.chars === 1 ? '' : 's'}${i.focus ? ` into ${descText(i.focus)}` : i.field ? ` into ${i.field}` : ''}${err}`;
    case 'pointer': {
      const on = i.under ? ` over ${descText(i.under)}` : i.target ? ` on ${i.target}` : '';
      if (i.action === 'move') return `Pointer moved${at(i)}${on}${err}`;
      if (i.action === 'click' || i.action === 'dblclick') return `${i.action === 'dblclick' ? 'Double-clicked' : 'Clicked'}${at(i)}${on}${err}`;
      if (i.action === 'hover') return `Hovered${on}${err}`;
      if (i.action === 'wheel') return `Scrolled by ${i.dy ?? 0} px${err}`;
      if (i.action === 'down' || i.action === 'up') return `Pointer button ${i.action}${at(i)}${err}`;
      return `${i.action ? i.action[0].toUpperCase() + i.action.slice(1).replace(/_/g, ' ') : 'Pointer'}${on}${err}`;
    }
    case 'form':
      if (i.action === 'fill') return `Typed ${i.chars ?? 0} characters into ${i.field || 'a field'}${err}`;
      if (i.action === 'select_option') return `Chose an option in ${i.field || 'a list'}${err}`;
      if (i.action === 'set_input_files') return `Attached a file to ${i.field || 'a field'}${err}`;
      return `${(i.action || 'form').replace(/_/g, ' ')} ${i.field || ''}${err}`.trim();
    case 'nav':
      if (i.action === 'goto') return `Opened ${i.url || 'a page'} · ${ms(i.ms)}${err}`;
      if (i.action === 'wait_for_url') return `Waited for the address ${i.url} · ${ms(i.ms)}${err}`;
      return `${i.action === 'reload' ? 'Reloaded' : i.action === 'go_back' ? 'Went back' : 'Navigated'} ${i.url || ''} · ${ms(i.ms)}${err}`;
    case 'wait':
      return `Waited for ${i.what} · ${ms(i.ms)}${err}`;
    case 'sleep':
      return (i.n || 1) > 1 ? `Fixed waits ×${i.n} · ${(i.s ?? 0).toFixed(2)} s in all` : `Fixed wait ${i.s} s`;
    case 'dom':
      return `Read the page ${i.n}× · ${ms(i.ms)}${i.last ? ` · last: ${i.last}` : ''}`;
    case 'shot':
      return 'Took a screenshot';
    case 'open':
      return `Opened a browser: ${i.lane}`;
    case 'close':
      return `Closed a browser: ${i.lane}`;
    case 'phase':
      return `Step: ${i.phase}`;
    case 'llm':
      return `AI call: ${i.purpose} · ${i.model} · ${i.input_tokens ?? 0} in / ${i.output_tokens ?? 0} out · $${(i.cost_usd ?? 0).toFixed(5)}${i.cached ? ' (cached)' : ''}${i.ok === false ? ' (failed)' : ''}`;
    default:
      return i.kind;
  }
}

/** A browser lane as a person would call it. */
export function laneName(lane?: string): string {
  const l = (lane || '').toLowerCase();
  if (l.includes('repair')) return 'Repair check';
  if (l.includes('idle')) return 'Control browser';
  if (l.includes('keyboard')) return 'Keyboard browser';
  if (l.includes('pointer') || l.includes('mouse')) return 'Mouse browser';
  return 'Browser';
}

/** The path of an address (the site is the same throughout an audit). */
export const pathOf = (url?: string) => (url || '').replace(/^[a-z]+:\/\/[^/]+/i, '') || '/';

/** The few things the simple feed shows: what the engine did that you can see, and its AI calls. */
export function isMoment(i: LiveItem): boolean {
  if (i.kind === 'key') return i.action === 'press';
  if (i.kind === 'pointer') return ['click', 'dblclick', 'hover', 'tap'].includes(i.action || '');
  if (i.kind === 'nav') return i.action === 'goto';
  return ['type', 'form', 'llm', 'phase'].includes(i.kind);
}

/** One short line for the simple feed and the caption. Plain text. */
export function shortText(i: LiveItem): string {
  const err = i.error ? ' (failed)' : '';
  switch (i.kind) {
    case 'key':
      return `${i.key}${i.focus ? ` → ${descText(i.focus)}` : ''}${err}`;
    case 'type':
      return `Typed ${i.chars} character${i.chars === 1 ? '' : 's'}${i.focus ? ` into ${descText(i.focus)}` : ''}${err}`;
    case 'pointer': {
      const verb = i.action === 'hover' ? 'Hover' : i.action === 'dblclick' ? 'Double-click' : 'Click';
      return `${verb}${i.under ? ` → ${descText(i.under)}` : ''}${err}`;
    }
    case 'nav':
      return `Opened ${pathOf(i.url)}${err}`;
    case 'llm':
      return `AI: ${i.purpose || 'call'}${i.ok === false ? ' (failed)' : ''}`;
    case 'phase':
      return `Step: ${i.phase}`;
    default:
      return itemText(i);
  }
}

export type FeedGroup = 'input' | 'nav' | 'ai' | 'other';
export function itemGroup(i: LiveItem): FeedGroup {
  if (['key', 'type', 'pointer', 'form'].includes(i.kind)) return 'input';
  if (['nav', 'wait', 'sleep', 'dom', 'shot', 'open', 'close'].includes(i.kind)) return 'nav';
  if (i.kind === 'llm') return 'ai';
  return 'other';
}

/** Applies one SSE message to the state (mutating; the caller bumps the version). Exported for tests. */
export function applyLive(s: LiveState, kind: string, data: any): void {
  if (kind === 'hello' || kind === 'pages') {
    s.phase = String(data?.phase ?? s.phase);
    s.pages = Array.isArray(data?.pages) ? data.pages : s.pages;
    s.pinned = data?.pinned ?? null;
    s.cast = data?.cast ?? null;
    s.cast2 = data?.cast2 ?? null;
    if (!s.cast2) s.frame2 = null;
    else if (s.frame2 && s.frame2.page !== s.cast2) s.frame2 = null;
    if (kind === 'hello') s.status = 'live';
    return;
  }
  if (kind === 'end') {
    s.status = 'ended';
    return;
  }
  if (kind === 'frame') {
    if (data && typeof data.data === 'string' && B64.test(data.data.slice(0, 200)) && data.dw > 0) {
      if (s.cast2 && data.page === s.cast2) s.frame2 = data as LiveFrame;
      else s.frame = data as LiveFrame;
    }
    return;
  }
  if (kind !== 'events' || !Array.isArray(data?.items)) return;
  s.dropped += Number(data.dropped) || 0;
  for (const raw of data.items as LiveItem[]) {
    const i = { ...raw };
    if (i.kind === 'phase' && i.phase) s.phase = i.phase;
    if (i.kind === 'focus' || i.kind === 'target') {
      // A read that belongs to an earlier key press or pointer action: merged into it, shown on the overlay.
      const desc: LiveDesc = { tag: i.tag, role: i.role, type: i.type, name: i.name, box: i.box, none: i.none };
      for (let k = s.items.length - 1; k >= 0 && k >= s.items.length - 200; k--) {
        const it = s.items[k];
        if (it.seq === i.of) {
          s.items[k] = i.kind === 'focus' ? { ...it, focus: desc } : { ...it, under: desc };
          break;
        }
      }
      if (i.page) {
        const o = (s.overlay[i.page] ||= {});
        if (i.kind === 'focus') {
          const key = s.items.find((it) => it.seq === i.of)?.key || '';
          if (desc.box && !desc.none) o.focus = { box: desc.box, label: descText(desc), key, seq: i.of || 0 };
          else delete o.focus;
        } else if (desc.box && !desc.none) {
          o.under = { box: desc.box, seq: i.of || 0 };
        }
      }
      continue;
    }
    i.onScreen = !!i.page && (i.page === s.cast || i.page === s.cast2 || i.page === s.frame?.page);
    if (i.page) {
      const o = (s.overlay[i.page] ||= {});
      if (i.kind === 'pointer' && i.x != null && i.y != null) o.pointer = { x: i.x, y: i.y, click: i.action === 'click' || i.action === 'dblclick' ? i.seq : o.pointer?.click || 0, seq: i.seq };
      if (i.kind === 'nav' && i.action === 'goto') s.overlay[i.page] = {}; // a new page: old marks no longer apply
    }
    if (i.kind === 'sleep') {
      // Fixed waits come many at a time: one line per run of them on a page, moved to the newest place.
      for (let k = s.items.length - 1; k >= 0 && k >= s.items.length - 8; k--) {
        const it = s.items[k];
        if (it.kind === 'sleep' && it.page === i.page) {
          s.items.splice(k, 1);
          i.n = (it.n || 1) + 1;
          i.s = Math.round(((it.s ?? 0) + (i.s ?? 0)) * 1000) / 1000;
          break;
        }
        if (it.page === i.page && it.kind !== 'dom') break; // something else happened on that page in between
      }
    }
    s.items.push(i);
  }
  if (s.items.length > MAX_ITEMS) s.items.splice(0, s.items.length - MAX_ITEMS);
}

/** The live stream while `on`; closed when off, when the browser tab is hidden, and on unmount. */
export function useLive(id: string, on: boolean): LiveState {
  const ref = useRef<LiveState>(emptyLive());
  const [, setV] = useState(0);
  const [visible, setVisible] = useState(() => typeof document === 'undefined' || document.visibilityState !== 'hidden');
  useEffect(() => {
    const onVis = () => setVisible(document.visibilityState !== 'hidden');
    document.addEventListener('visibilitychange', onVis);
    return () => document.removeEventListener('visibilitychange', onVis);
  }, []);
  useEffect(() => {
    const s = ref.current;
    if (!on || !visible || typeof EventSource === 'undefined') {
      if (s.status === 'live' || s.status === 'connecting') { s.status = 'off'; s.version++; setV((v) => v + 1); }
      return;
    }
    let raf = 0;
    const bump = () => {
      if (raf) return;
      raf = requestAnimationFrame(() => { raf = 0; s.version++; setV((v) => v + 1); });
    };
    s.status = 'connecting';
    bump();
    const es = new EventSource(`/api/explorations/${encodeURIComponent(id)}/live`, { withCredentials: true });
    const handler = (kind: string) => (e: MessageEvent) => {
      try {
        applyLive(s, kind, JSON.parse(e.data));
      } catch {
        /* ignore a malformed message */
      }
      if (kind === 'end') es.close();
      bump();
    };
    for (const k of ['hello', 'pages', 'events', 'frame', 'end']) es.addEventListener(k, handler(k) as EventListener);
    es.onerror = () => {
      if (s.status !== 'ended') { s.status = es.readyState === EventSource.CLOSED ? 'error' : 'connecting'; bump(); }
    };
    return () => { es.close(); cancelAnimationFrame(raf); };
  }, [id, on, visible]);
  return ref.current;
}

export async function pinPage(id: string, page: string | null): Promise<void> {
  await fetch(`/api/explorations/${encodeURIComponent(id)}/live/pin`, {
    method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ page }),
  });
}
