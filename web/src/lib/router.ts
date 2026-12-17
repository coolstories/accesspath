import { useEffect, useState } from 'react';

/** Hash routes: #/path?query. The app is served from one HTML file by the API, so hash routing needs no server rules. */
export interface Route {
  path: string;
  parts: string[];
  query: URLSearchParams;
}

function parse(): Route {
  const raw = window.location.hash.replace(/^#/, '') || '/';
  const [path, qs] = raw.split('?');
  return { path, parts: path.split('/').filter(Boolean), query: new URLSearchParams(qs || '') };
}

export function useRoute(): Route {
  const [r, setR] = useState(parse);
  useEffect(() => {
    const on = () => setR(parse());
    window.addEventListener('hashchange', on);
    return () => window.removeEventListener('hashchange', on);
  }, []);
  return r;
}

export function navigate(path: string): void {
  window.location.hash = path;
}

export function setQuery(key: string, value: string | null): void {
  const r = parse();
  if (value === null) r.query.delete(key);
  else r.query.set(key, value);
  const qs = r.query.toString();
  window.history.replaceState(null, '', `#${r.path}${qs ? `?${qs}` : ''}`);
  // replaceState fires no event: tell useRoute (and anything else listening) that the query changed.
  window.dispatchEvent(new HashChangeEvent('hashchange'));
}

export const href = (path: string) => `#${path}`;
