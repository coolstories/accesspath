import { useEffect, useState } from 'react';
import { api } from './api';

/** The server's /api/config, fetched once per page load and shared by every component that needs it. */
export type ServerConfig = Record<string, any>;

let cached: ServerConfig | null = null;
let pending: Promise<ServerConfig> | null = null;

export function loadConfig(): Promise<ServerConfig> {
  if (cached) return Promise.resolve(cached);
  pending ??= api.config().then((c) => (cached = c)).catch(() => (cached = {}));
  return pending;
}

/** null while loading. */
export function useConfig(): ServerConfig | null {
  const [cfg, setCfg] = useState<ServerConfig | null>(cached);
  useEffect(() => {
    let alive = true;
    loadConfig().then((c) => alive && setCfg(c));
    return () => { alive = false; };
  }, []);
  return cfg;
}

/** The public deployment: audits run in Notte; no repositories, single-task runs, demo sites or lab. */
export const isCloud = (cfg: ServerConfig | null) => !!cfg?.cloud;
/** Where audits run, for wording: "this server" on the public deployment, "this computer" locally. */
export const hostWord = (cfg: ServerConfig | null) => (isCloud(cfg) ? 'this server' : 'this computer');
