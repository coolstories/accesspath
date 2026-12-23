import { useEffect, useRef, useState } from 'react';
import { api, type RawEvent } from './api';
import { type AuditModel, applyEvent, applyRecord, emptyModel } from './audit';
import { announce } from './announce';

const KINDS = ['status', 'phase', 'crawl_state', 'crawl_edge', 'workflows', 'workflow_run', 'workflow_result', 'fix', 'repair',
  'source_repair', 'llm_call', 'handoff', 'note', 'frame', 'action', 'step_started', 'agent_started', 'agent_finished', 'run_started',
  'run_finished'];

/**
 * The audit as one model: the stored record, plus every event (live over SSE while running; the stored log once
 * finished). Events are batched into one render per animation frame.
 */
/** Controls of a recorded run played back: the stored events re-applied over time at a chosen speed. */
export interface ReplayPlayer {
  playing: boolean;
  done: boolean;
  speed: number;
  /** Where the playback is, in the audit's own time (ms since epoch), and the recording's first and last moments. */
  at: number;
  start: number;
  end: number;
  play: () => void;
  pause: () => void;
  setSpeed: (s: number) => void;
  /** Jump to a point of the recording, 0 (start) to 1 (end). */
  seek: (fraction: number) => void;
}

export function useAudit(id: string, opts: { replaySpeed?: number } = {}): { model: AuditModel; loading: boolean; error: string | null; refresh: () => void; player: ReplayPlayer | null } {
  const speed = opts.replaySpeed || 0;
  const replayMode = speed > 0;
  const speedRef = useRef(speed || 1);
  const playerRef = useRef<ReplayPlayer | null>(null);
  const ref = useRef<AuditModel>(emptyModel(id));
  const [version, setVersion] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [nonce, setNonce] = useState(0);

  useEffect(() => {
    let alive = true;
    let raf = 0;
    let es: EventSource | null = null;
    let poll: number | undefined;
    ref.current = emptyModel(id);
    const bump = () => {
      if (raf) return;
      raf = requestAnimationFrame(() => {
        raf = 0;
        ref.current.version += 1;
        setVersion((v) => v + 1);
      });
    };
    const reload = () => api.audit(id).then((r) => {
      if (!alive) return;
      applyRecord(ref.current, r);
      bump();
    }).catch(() => undefined);

    (async () => {
      try {
        const rec = await api.audit(id);
        if (!alive) return;
        applyRecord(ref.current, rec);
        const live = rec.status === 'running' || rec.status === 'queued';
        if (!live && replayMode) {
          // A recorded run played back: the stored events re-applied over time (long gaps capped), then the stored
          // result. Speed, pause and seeking act on the same log without reloading it.
          const log = await api.replay(id).catch(() => null); // null: no stored event log to play
          if (!alive) return;
          if (log) {
          speedRef.current = speed || 1;
          const begin = () => {
            const fresh = emptyModel(id);
            applyRecord(fresh, { ...rec, status: 'running', phase: 'queued', result: null, finished_at: null, error: null });
            fresh.recorded = true;
            fresh.replayAt = log.length ? log[0].t * 1000 : fresh.createdAt;
            return fresh;
          };
          ref.current = begin();
          setLoading(false);
          let i = 0;
          let playing = true;
          let done = false;
          const startT = log.length ? log[0].t * 1000 : ref.current.createdAt;
          const endT = log.length ? log[log.length - 1].t * 1000 : startT;
          const finish = () => {
            done = true; playing = false;
            const keepAt = endT;
            applyRecord(ref.current, rec);
            ref.current.replayAt = keepAt;
            sync();
          };
          const clear = () => { if (poll) { window.clearTimeout(poll); poll = undefined; } };
          const step = () => {
            if (!alive || !playing) return;
            if (i >= log.length) { finish(); return; }
            const ev = log[i++];
            applyEvent(ref.current, ev);
            ref.current.replayAt = ev.t * 1000;
            bump();
            const next = log[i];
            const gap = next ? Math.min(1500, Math.max(0, ((next.t - ev.t) * 1000) / speedRef.current)) : 0;
            poll = window.setTimeout(step, gap) as unknown as number;
          };
          const sync = () => {
            playerRef.current = {
              playing, done, speed: speedRef.current, at: ref.current.replayAt ?? startT, start: startT, end: endT,
              play: () => {
                if (playing) return;
                if (done) { ref.current = begin(); i = 0; done = false; }
                playing = true; sync(); step();
              },
              pause: () => { playing = false; clear(); sync(); },
              setSpeed: (v: number) => { speedRef.current = v; sync(); if (playing) { clear(); step(); } },
              seek: (f: number) => {
                clear();
                const target = startT + Math.max(0, Math.min(1, f)) * (endT - startT);
                if (target < (ref.current.replayAt ?? startT) || done) { ref.current = begin(); i = 0; done = false; }
                while (i < log.length && log[i].t * 1000 <= target) {
                  applyEvent(ref.current, log[i]);
                  ref.current.replayAt = log[i].t * 1000;
                  i++;
                }
                if (i >= log.length) { finish(); return; }
                sync();
                if (playing) step();
              },
            };
            bump();
          };
          sync();
          step();
          return;
          }
        }
        if (!live) {
          try {
            const log = await api.replay(id);
            if (!alive) return;
            // A fresh model: the record applied above already filled lists (model calls) that the events fill again.
            const fresh = emptyModel(id);
            fresh.recorded = true;
            for (const ev of log) applyEvent(fresh, ev);
            applyRecord(fresh, rec); // the stored result is authoritative
            ref.current = fresh;
          } catch {
            /* audits from before the event log was kept: the record alone */
          }
          setLoading(false);
          bump();
          return;
        }
        setLoading(false);
        bump();
        es = new EventSource(`/api/explorations/${encodeURIComponent(id)}/events`, { withCredentials: true });
        const onMsg = (e: MessageEvent) => {
          try {
            const ev = JSON.parse(e.data) as RawEvent;
            const before = ref.current.status;
            applyEvent(ref.current, ev);
            if (ev.kind === 'workflow_result' && ev.data?.confirmed) announce(`Barrier confirmed: ${ev.data.workflow?.name ?? ''}`);
            if (ev.kind === 'handoff' && ev.data?.status === 'waiting') announce('A bot check needs you. A browser window opened on this computer.', true);
            if (ev.kind === 'status' && ev.data?.status !== before && ['finished', 'error', 'cancelled'].includes(ev.data?.status)) {
              announce(`Audit ${ev.data.status === 'finished' ? 'finished' : ev.data.status === 'error' ? 'stopped by an error' : 'cancelled'}`, true);
              es?.close();
              window.setTimeout(reload, 400);
            }
            bump();
          } catch {
            /* ignore malformed events */
          }
        };
        for (const k of KINDS) es.addEventListener(k, onMsg as EventListener);
        es.onerror = () => {
          es?.close();
          poll = window.setInterval(() => {
            void api.audit(id).then((r) => {
              if (!alive) return;
              applyRecord(ref.current, r);
              bump();
              if (!['running', 'queued'].includes(r.status) && poll) window.clearInterval(poll);
            }).catch(() => undefined);
          }, 3000);
        };
      } catch (e: any) {
        if (alive) {
          setError(e?.status === 404 ? 'This audit does not exist.' : String(e?.message || e));
          setLoading(false);
        }
      }
    })();
    return () => {
      alive = false;
      es?.close();
      if (poll) { window.clearInterval(poll); window.clearTimeout(poll); }
      cancelAnimationFrame(raf);
    };
  }, [id, nonce, replayMode]); // eslint-disable-line react-hooks/exhaustive-deps

  void version;
  return { model: ref.current, loading, error, refresh: () => setNonce((n) => n + 1), player: replayMode ? playerRef.current : null };
}
