import '@fontsource-variable/geist';
import '@fontsource-variable/geist-mono';
import './styles/tokens.css';
import './styles/app.css';
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { Shell, useShell } from './components/shell/Shell';
import { Empty } from './components/ui';
import { applyTheme, type ThemePref } from './lib/prefs';
import { useRoute } from './lib/router';
import { AuditPage } from './pages/audit/AuditPage';
import { HistoryPage, NewAudit, Overview } from './pages/Entry';
import { BenchmarksPage, DemoPage, FindingsPage, GraphPage, RepairsPage, RunPage, SettingsPage } from './pages/Global';

// Apply the saved theme before the first paint.
try {
  applyTheme((JSON.parse(localStorage.getItem('ap:theme') || '"system"') as ThemePref) || 'system');
} catch {
  applyTheme('system');
}

function NotFound() {
  useShell([{ label: 'Not found' }]);
  return <div className="page"><Empty level={1} title="This page does not exist" actions={<a className="btn" href="#/">Overview</a>}>Check the address, or use ⌘K to find what you need.</Empty></div>;
}

function App() {
  const route = useRoute();
  const [a, b] = route.parts;
  let page;
  if (!a) page = <Overview />;
  else if (a === 'new') page = <NewAudit key={route.query.toString()} route={route} />;
  else if (a === 'audits' && b) page = <AuditPage key={b} id={b} route={route} />;
  else if (a === 'audits') page = <HistoryPage />;
  else if (a === 'runs' && b) page = <RunPage key={b} id={b} />;
  else if (a === 'graph') page = <GraphPage route={route} />;
  else if (a === 'findings') page = <FindingsPage route={route} />;
  else if (a === 'repairs') page = <RepairsPage route={route} />;
  else if (a === 'benchmarks') page = <BenchmarksPage />;
  else if (a === 'demo') page = <DemoPage key={route.query.get('a') || ''} route={route} />;
  else if (a === 'settings') page = <SettingsPage />;
  else page = <NotFound />;
  return <Shell path={route.path}>{page}</Shell>;
}

createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>);
