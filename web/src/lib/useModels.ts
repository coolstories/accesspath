import { useEffect, useState } from 'react';
import { api, type AuditRecord } from './api';
import { type AuditModel, applyRecord, emptyModel } from './audit';

/** The most recent audits as full models (record only, no event log): for the cross-audit pages. */
export function useModels(limit = 12): { list: AuditRecord[] | null; models: AuditModel[]; loading: boolean; error: string | null } {
  const [list, setList] = useState<AuditRecord[] | null>(null);
  const [models, setModels] = useState<AuditModel[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    let alive = true;
    (async () => {
      try {
        const rows = await api.audits(100);
        if (!alive) return;
        setList(rows);
        const recent = rows.filter((r) => r.result !== null).slice(0, limit);
        const recs = await Promise.all(recent.map((r) => api.audit(r.id).catch(() => null)));
        if (!alive) return;
        setModels(recs.filter(Boolean).map((r) => {
          const m = emptyModel(r!.id);
          applyRecord(m, r!);
          m.version = 1;
          return m;
        }));
      } catch (e) {
        if (alive) setError((e as Error).message);
      } finally {
        if (alive) setLoading(false);
      }
    })();
    return () => { alive = false; };
  }, [limit]);
  return { list, models, loading, error };
}
