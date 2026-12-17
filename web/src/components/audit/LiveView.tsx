import { Bot, Keyboard, MousePointer2, Navigation, Pause, Play, Radio, Volume2, VolumeX } from 'lucide-react';
import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { announce } from '../../lib/announce';
import { type LiveFrame, type LiveItem, type LiveState, isMoment, itemText, laneName, pathOf, pinPage, shortText, useLive } from '../../lib/live';

const pct = (v: number, of: number) => `${Math.max(0, Math.min(100, (v / of) * 100))}%`;

function icon(i: LiveItem): ReactNode {
  if (i.kind === 'key' || i.kind === 'type' || i.kind === 'form') return <Keyboard size={13} />;
  if (i.kind === 'pointer') return <MousePointer2 size={13} />;
  if (i.kind === 'llm') return <Bot size={13} />;
  if (i.kind === 'nav') return <Navigation size={13} />;
  return <Radio size={13} />;
}

const clock = (t: number) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`;

/**
 * Live view of a running audit: the browser the engine is driving (a screencast, not screenshots) with the pointer
 * and keyboard focus drawn over it, the latest action under it, and a short feed beside it. "Details" shows the full
 * feed (waits, page reads, every browser). Opening it is what turns the engine's observation on; pausing it (or
 * hiding the browser tab) turns it off.
 */
export function LiveView({ id }: { id: string }) {
  const [paused, setPaused] = useState(false);
  const s = useLive(id, !paused);
  return (
    <div className="live">
      <LiveHead id={id} s={s} paused={paused} setPaused={setPaused} />
      <div className="live-body">
        <LiveScreen s={s} paused={paused} />
        <LiveFeed s={s} />
      </div>
    </div>
  );
}

function LiveHead({ id, s, paused, setPaused }: { id: string; s: LiveState; paused: boolean; setPaused: (v: boolean) => void }) {
  const [busy, setBusy] = useState(false);
  const f = s.frame;
  return (
    <div className="live-head">
      <span className={`badge ${s.status === 'live' && !paused ? 'accent' : s.status === 'error' ? 'danger' : 'plain'}`} role="status">
        <span className={`dot${s.status === 'live' && !paused ? ' pulse' : ''}`} aria-hidden />
        {paused ? 'Paused' : s.status === 'live' ? 'Live' : s.status === 'connecting' ? 'Connecting…' : s.status === 'ended' ? 'Finished' : s.status === 'error' ? 'Disconnected' : 'Off'}
      </span>
      {f && <span className="live-where"><strong>{s.cast2 && s.frame2 ? 'Mouse and keyboard, side by side' : laneName(f.lane)}</strong><span className="faint ellipsis">{pathOf(f.url)}</span></span>}
      <span className="grow" />
      <label className="live-pick">
        <span className="sr-only">Browser to show</span>
        <select className="select" value={s.pinned || ''} disabled={busy || paused || s.status !== 'live'}
          onChange={async (e) => { setBusy(true); try { await pinPage(id, e.target.value || null); } finally { setBusy(false); } }}>
          <option value="">Follow the audit</option>
          {s.pages.map((p) => <option key={p.id} value={p.id}>{laneName(p.lane)} · {pathOf(p.url)}</option>)}
        </select>
      </label>
      <button type="button" className="btn sm ghost icon" aria-pressed={paused} onClick={() => setPaused(!paused)}
        aria-label={paused ? 'Watch again' : 'Pause the live view (the audit keeps running and spends nothing on it)'} title={paused ? 'Watch' : 'Pause'}>
        {paused ? <Play size={14} aria-hidden /> : <Pause size={14} aria-hidden />}
      </button>
    </div>
  );
}

/** One streamed browser: its screencast with the pointer and keyboard focus drawn over it. */
function Stage({ s, f, label }: { s: LiveState; f: LiveFrame; label?: ReactNode }) {
  const o = s.overlay[f.page] || {};
  // The click pulse: shown for a moment after each click (a still ring when motion is reduced, by the global rule).
  const [pulse, setPulse] = useState(0);
  useEffect(() => {
    if (!o.pointer?.click) return;
    setPulse(o.pointer.click);
    const t = window.setTimeout(() => setPulse(0), 700);
    return () => window.clearTimeout(t);
  }, [o.pointer?.click]);
  const alt = `Live view of the ${laneName(f.lane)} at ${pathOf(f.url)}.${o.focus ? ` Keyboard focus: ${o.focus.label}.` : ''}`;
  return (
    <figure className="live-cell">
      {label && <figcaption className="live-cell-label">{label}</figcaption>}
      <div className="live-stage">
        <div className="live-frame" style={{ aspectRatio: `${f.dw} / ${f.dh}`, width: `min(100cqw, calc(100cqh * ${f.dw / f.dh}))` }}>
          <img src={`data:image/jpeg;base64,${f.data}`} alt={alt} draggable={false} />
          {o.under && o.under.box[2] * o.under.box[3] < 0.4 * f.dw * f.dh && <span className="live-under" aria-hidden style={{ left: pct(o.under.box[0], f.dw), top: pct(o.under.box[1], f.dh), width: pct(o.under.box[2], f.dw), height: pct(o.under.box[3], f.dh) }} />}
          {o.focus && <span className="live-focus" aria-hidden style={{ left: pct(o.focus.box[0], f.dw), top: pct(o.focus.box[1], f.dh), width: pct(o.focus.box[2], f.dw), height: pct(o.focus.box[3], f.dh) }} />}
          {o.pointer && (
            <span className="live-cursor" aria-hidden style={{ left: pct(o.pointer.x, f.dw), top: pct(o.pointer.y, f.dh) }}>
              {pulse > 0 && <span className="live-pulse" key={pulse} />}
              <MousePointer2 size={22} />
            </span>
          )}
        </div>
      </div>
      {label && <LastAction s={s} page={f.page} />}
    </figure>
  );
}

/** The latest thing done in one browser, as a line. */
function LastAction({ s, page }: { s: LiveState; page: string }) {
  const last = useMemo(() => {
    for (let k = s.items.length - 1; k >= 0; k--) {
      const it = s.items[k];
      if (it.page === page && isMoment(it)) return it;
    }
    return null;
  }, [s.version, page]); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <div className="live-caption" aria-hidden={!last}>
      {last ? <><span className="ic">{icon(last)}</span><span className="ellipsis">{shortText(last)}</span></> : <span className="faint">Watching…</span>}
    </div>
  );
}

const isKb = (f: LiveFrame) => (f.lane || '').toLowerCase().includes('keyboard');

function LiveScreen({ s, paused }: { s: LiveState; paused: boolean }) {
  const f = s.frame;
  const f2 = s.frame2 && s.cast2 && s.frame2.page === s.cast2 ? s.frame2 : null;
  if (f && f2) {
    // A task run: its mouse and keyboard browsers side by side, mouse first.
    const [a, b] = isKb(f) && !isKb(f2) ? [f2, f] : [f, f2];
    const tag = (x: LiveFrame) => isKb(x)
      ? <><Keyboard size={15} aria-hidden />Keyboard only</>
      : <><MousePointer2 size={15} aria-hidden />Mouse</>;
    return (
      <section className="live-screen" aria-label="Live browser views: the mouse and keyboard agents side by side">
        <div className="live-pair">
          <Stage s={s} f={a} label={tag(a)} />
          <Stage s={s} f={b} label={tag(b)} />
        </div>
      </section>
    );
  }
  return (
    <section className="live-screen" aria-label="Live browser view">
      {f ? <Stage s={s} f={f} /> : (
        <div className="live-stage">
          <div className="noshot">{paused ? 'Paused. The audit keeps running.'
            : s.status === 'ended' ? 'The audit has finished.'
            : s.status === 'live' ? (s.pages.length ? 'Waiting for the page to draw…' : 'Between steps: no browser open right now.')
            : s.status === 'error' ? 'Connection lost. It reconnects by itself.' : 'Connecting…'}</div>
        </div>
      )}
      {f && <LastAction s={s} page={f.page} />}
    </section>
  );
}

function LiveFeed({ s }: { s: LiveState }) {
  const [details, setDetails] = useState(false);
  const [speak, setSpeak] = useState(false);
  // Simple: what happened in the browser you were watching, plus steps and AI calls. Details: everything, every browser.
  const items = details ? s.items : s.items.filter((i) => isMoment(i) && (i.onScreen || !i.page));
  // Screen readers: the feed is a log that does not announce by itself (it changes many times a second). With
  // "Announce" on, the latest key press, click or navigation is read out at most every 4 seconds.
  const lastSaid = useRef(0);
  useEffect(() => {
    if (!speak) return;
    const t = window.setInterval(() => {
      for (let k = s.items.length - 1; k >= 0; k--) {
        const it: LiveItem = s.items[k];
        if (it.seq <= lastSaid.current) break;
        if (isMoment(it) && it.kind !== 'phase') {
          lastSaid.current = it.seq;
          announce(shortText(it));
          break;
        }
      }
    }, 4000);
    return () => window.clearInterval(t);
  }, [speak, s]);
  return (
    <section className="live-feed" aria-label="Live activity">
      <div className="live-feed-head">
        <span>Activity</span>
        <span className="grow" />
        <label className="live-toggle"><input type="checkbox" checked={details} onChange={(e) => setDetails(e.target.checked)} />Details</label>
        <button type="button" className="btn sm ghost icon" aria-pressed={speak} onClick={() => setSpeak(!speak)}
          aria-label={speak ? 'Stop announcing activity' : 'Announce activity to screen readers (at most every 4 seconds)'} title={speak ? 'Announcing' : 'Announce'}>
          {speak ? <Volume2 size={14} aria-hidden /> : <VolumeX size={14} aria-hidden />}
        </button>
      </div>
      <div className="ws-scroll" tabIndex={0} role="region" aria-label="Activity entries, newest first">
        {items.length === 0 ? <p className="muted" style={{ padding: 12, fontSize: 12.5 }}>{s.status === 'live' ? 'Key presses, clicks and AI calls appear here.' : 'Nothing yet.'}</p> : (
          <ol className={`timeline live-log${details ? " detailed" : ""}`} role="log" aria-live="off" aria-relevant="additions">
            {items.slice(details ? -250 : -80).reverse().map((i) => (
              <li key={i.seq} className={i.error ? 'bad' : i.kind === 'llm' ? 'ai' : i.kind === 'phase' ? 'step' : ''}>
                <time>{clock(i.t)}</time>
                <span className="ic" aria-hidden>{icon(i)}</span>
                <span className="tx">{details ? itemText(i) : shortText(i)}
                  {details && i.lane && <span className="sub"> · {laneName(i.lane)}</span>}</span>
              </li>
            ))}
          </ol>
        )}
        {details && s.dropped > 0 && <p className="faint" style={{ padding: '4px 12px', fontSize: 12 }}>{s.dropped} entries skipped while this view was busy.</p>}
      </div>
    </section>
  );
}
