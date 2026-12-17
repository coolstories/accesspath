// Test-only service worker (benchmark/sites/t7-live/sw): asked by the page, it sends a POST itself. Requests a
// service worker makes are not seen by Playwright's page routing, so this is the network guard's gap to close.
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('message', e => {
  e.waitUntil(fetch('/sites/api/submit', {method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({run: e.data.run, scenario: 't7-sw', variant: 'fixture', fields: {via: 'service worker'}})}));
});
