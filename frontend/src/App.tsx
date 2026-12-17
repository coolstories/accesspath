import { useEffect, useRef, useState } from 'react';
import { ConfigurePage } from './pages/Configure';
import { RunPage } from './pages/Run';
import { RunsPage } from './pages/Runs';
import { BenchmarkPage } from './pages/Benchmark';
import { ExplorePage } from './pages/Explore';
import { ExplorationPage } from './pages/Exploration';
import { ErrorBoundary } from './components/ErrorBoundary';

export type Route =
  | { name: 'explore' }
  | { name: 'exploration'; id: string }
  | { name: 'configure' }
  | { name: 'runs' }
  | { name: 'run'; id: string }
  | { name: 'benchmark' };

export function parseHash(hash: string): Route {
  const h = hash.replace(/^#\/?/, '');
  const parts = h.split('/').filter(Boolean);
  if (parts[0] === 'runs' && parts[1]) return { name: 'run', id: decodeURIComponent(parts[1]) };
  if (parts[0] === 'runs') return { name: 'runs' };
  if (parts[0] === 'benchmark') return { name: 'benchmark' };
  if (parts[0] === 'explorations' && parts[1]) return { name: 'exploration', id: decodeURIComponent(parts[1]) };
  if (parts[0] === 'test') return { name: 'configure' };
  return { name: 'explore' };
}

export function navigate(path: string) {
  window.location.hash = path;
}

const TITLES: Record<Route['name'], string> = {
  explore: 'Explore a site',
  exploration: 'Exploration',
  configure: 'Single test',
  runs: 'Runs',
  run: 'Run',
  benchmark: 'Benchmark results',
};

export function App() {
  const [route, setRoute] = useState<Route>(() => parseHash(window.location.hash));
  const mainRef = useRef<HTMLElement>(null);
  const first = useRef(true);

  useEffect(() => {
    // Ignore hash changes that do not change the route, so focus is not moved needlessly.
    const onHash = () => {
      const next = parseHash(window.location.hash);
      setRoute((cur) => (JSON.stringify(cur) === JSON.stringify(next) ? cur : next));
    };
    window.addEventListener('hashchange', onHash);
    return () => window.removeEventListener('hashchange', onHash);
  }, []);

  useEffect(() => {
    document.title = `${TITLES[route.name]} - AccessPath`;
    // Move focus to the main region on route changes so keyboard and screen reader users land on the new content.
    if (first.current) {
      first.current = false;
      return;
    }
    mainRef.current?.focus();
  }, [route]);

  const current = (name: Route['name']) =>
    route.name === name || (name === 'runs' && route.name === 'run') || (name === 'explore' && route.name === 'exploration') ? 'page' : undefined;

  return (
    <>
      <a className="skip" href="#main" onClick={(e) => { e.preventDefault(); mainRef.current?.focus(); }}>
        Skip to content
      </a>
      <header className="topbar">
        <span className="brand">AccessPath</span>
        <span className="tagline">Differential accessibility testing</span>
        <nav aria-label="Primary">
          <a href="#/" aria-current={current('explore')}>Explore</a>
          <a href="#/test" aria-current={current('configure')}>Single test</a>
          <a href="#/runs" aria-current={current('runs')}>Runs</a>
          <a href="#/benchmark" aria-current={current('benchmark')}>Benchmark</a>
        </nav>
      </header>
      <main id="main" ref={mainRef} tabIndex={-1}>
        <ErrorBoundary key={window.location.hash}>
          {route.name === 'explore' && <ExplorePage />}
          {route.name === 'exploration' && <ExplorationPage key={route.id} id={route.id} />}
          {route.name === 'configure' && <ConfigurePage />}
          {route.name === 'runs' && <RunsPage />}
          {route.name === 'run' && <RunPage key={route.id} runId={route.id} />}
          {route.name === 'benchmark' && <BenchmarkPage />}
        </ErrorBoundary>
      </main>
    </>
  );
}
