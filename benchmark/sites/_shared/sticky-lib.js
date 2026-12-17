/* Synthetic page library for t9-kfg/sticky (a stand-in for a page builder's framework, fetched when the page wakes). */
window.SyntheticLib = {
  // Menu ids as a menu plugin makes them at start: a number from the clock and a counter, different on every load.
  uid: (function () { let n = 0; const base = String(Date.now()) + String(Math.floor(Math.random() * 1e4)); return function () { n += 1; return 'sm-' + base + '-' + n; }; })(),
  ready: true,
};
