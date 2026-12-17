// @vitest-environment jsdom
import { act, cleanup, fireEvent, render } from '@testing-library/react';
import { afterEach, beforeAll, describe, expect, it } from 'vitest';
import { LiveView } from '../components/audit/LiveView';
import { applyLive, emptyLive, itemText } from '../lib/live';

beforeAll(() => {
  window.matchMedia ||= ((q: string) => ({ matches: false, media: q, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {}, onchange: null, dispatchEvent: () => false })) as any;
});
afterEach(cleanup);

/** A stand-in EventSource the test drives by hand. */
class FakeES {
  static last: FakeES | null = null;
  static CLOSED = 2;
  url: string;
  readyState = 1;
  closed = false;
  listeners: Record<string, ((e: MessageEvent) => void)[]> = {};
  onerror: (() => void) | null = null;
  constructor(url: string) { this.url = url; FakeES.last = this; }
  addEventListener(k: string, fn: (e: MessageEvent) => void) { (this.listeners[k] ||= []).push(fn); }
  close() { this.closed = true; this.readyState = 2; }
  emit(kind: string, data: unknown) { for (const fn of this.listeners[kind] || []) fn({ data: JSON.stringify(data) } as MessageEvent); }
}

const PAGES = { phase: 'crawl', pinned: null, cast: 'p1', pages: [{ id: 'p1', lane: 'crawl: keyboard copy', phase: 'crawl', url: 'http://127.0.0.1/sites/x/home', idle_s: 0.2, cast: true }] };
const FRAME = { page: 'p1', lane: 'crawl: keyboard copy', url: 'http://127.0.0.1/sites/x/home', t: 1, data: 'AAAA', dw: 1280, dh: 800 };

describe('live view model', () => {
  it('merges focus reads into their key press and draws them on the shown page', () => {
    const s = emptyLive();
    applyLive(s, 'hello', PAGES);
    applyLive(s, 'events', { items: [
      { seq: 1, t: 0.5, kind: 'pointer', action: 'click', x: 640, y: 400, page: 'p1', lane: 'l' },
      { seq: 2, t: 0.6, kind: 'key', key: 'Tab', action: 'press', page: 'p1', lane: 'l' },
      { seq: 3, t: 0.7, kind: 'focus', of: 2, tag: 'button', role: '', type: '', name: 'Save', box: [10, 20, 30, 40], page: 'p1' },
      { seq: 4, t: 0.8, kind: 'type', chars: 5, page: 'p1' },
      { seq: 5, t: 0.9, kind: 'llm', purpose: 'plan', model: 'm', input_tokens: 10, output_tokens: 2, cost_usd: 0.0001 },
    ], dropped: 0 });
    expect(s.items.map((i) => i.seq)).toEqual([1, 2, 4, 5]);
    expect(itemText(s.items[1])).toBe('Pressed Tab → focus on button “Save”');
    expect(itemText(s.items[2])).toBe('Typed 5 characters');
    expect(itemText(s.items[0])).toBe('Clicked at (640, 400)');
    expect(itemText(s.items[3])).toContain('AI call: plan · m · 10 in / 2 out');
    expect(s.overlay.p1.focus).toEqual({ box: [10, 20, 30, 40], label: 'button “Save”', key: 'Tab', seq: 2 });
    expect(s.overlay.p1.pointer).toMatchObject({ x: 640, y: 400, click: 1 });
    // a frame that is not base64 is refused
    applyLive(s, 'frame', { ...FRAME, data: '"><script>alert(1)</script>' });
    expect(s.frame).toBeNull();
    applyLive(s, 'frame', FRAME);
    expect(s.frame?.dw).toBe(1280);
  });
});

describe('live view panel', () => {
  it('opens the stream only while shown, renders page text as text, and closes on stop', async () => {
    (globalThis as any).EventSource = FakeES;
    const r = render(<LiveView id="20261215-000000-abcdef" />);
    const es = FakeES.last!;
    expect(es.url).toBe('/api/explorations/20261215-000000-abcdef/live');
    await act(async () => {
      es.emit('hello', PAGES);
      es.emit('frame', FRAME);
      es.emit('events', { items: [
        { seq: 1, t: 0.5, kind: 'key', key: 'Tab', action: 'press', page: 'p1', lane: 'crawl: keyboard copy' },
        { seq: 2, t: 0.6, kind: 'focus', of: 1, tag: 'a', name: '<img src=x onerror=alert(1)>', box: [10, 20, 30, 40], page: 'p1' },
        { seq: 3, t: 0.7, kind: 'sleep', s: 0.35, page: 'p1', lane: 'crawl: keyboard copy' },
        { seq: 4, t: 0.8, kind: 'key', key: 'Enter', action: 'press', page: 'p9', lane: 'crawl: pointer copy' },
      ], dropped: 0 });
      await new Promise((ok) => setTimeout(ok, 50));
    });
    const text = r.container.textContent || '';
    expect(text).toContain('Tab → link “<img src=x onerror=alert(1)>”');
    // The simple feed: only what happened in the browser on screen, no waits.
    const log0 = r.container.querySelector('[role="log"]')!.textContent || '';
    expect(log0).not.toContain('Fixed wait');
    expect(log0).not.toContain('Enter');
    // Details: everything, every browser.
    fireEvent.click(r.getByRole('checkbox', { name: /Details/ }));
    const log1 = r.container.querySelector('[role="log"]')!.textContent || '';
    expect(log1).toContain('Fixed wait 0.35 s');
    expect(log1).toContain('Pressed Enter');
    expect(r.container.querySelector('img[src^="x"]')).toBeNull(); // the name is text, never markup
    const img = r.container.querySelector('.live-frame img') as HTMLImageElement;
    expect(img.src.startsWith('data:image/jpeg;base64,AAAA')).toBe(true);
    expect(img.alt).toContain('Keyboard focus: link');
    expect(r.container.querySelector('.live-focus')).not.toBeNull();
    const log = r.container.querySelector('[role="log"]')!;
    expect(log.getAttribute('aria-live')).toBe('off'); // no announcement spam; "Announce" reads out a summary
    fireEvent.click(r.getByRole('button', { name: /Pause the live view/ }));
    expect(es.closed).toBe(true);
    r.unmount();
  });
});

describe('live feed', () => {
  it('folds a run of fixed waits on one page into one line', () => {
    const s = emptyLive();
    applyLive(s, 'events', { items: [
      { seq: 1, t: 1, kind: 'sleep', s: 0.05, page: 'p1' },
      { seq: 2, t: 1.1, kind: 'sleep', s: 0.05, page: 'p2' },
      { seq: 3, t: 1.2, kind: 'sleep', s: 0.35, page: 'p1' },
      { seq: 4, t: 1.3, kind: 'key', key: 'Tab', action: 'press', page: 'p1' },
      { seq: 5, t: 1.4, kind: 'sleep', s: 0.1, page: 'p1' },
    ], dropped: 0 });
    expect(s.items.map((i) => [i.seq, itemText(i)])).toEqual([
      [2, 'Fixed wait 0.05 s'], [3, 'Fixed waits ×2 · 0.40 s in all'], [4, 'Pressed Tab'], [5, 'Fixed wait 0.1 s'],
    ]);
  });
});
