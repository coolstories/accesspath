/// <reference types="vitest/config" />
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// The backend requires a local API token (created in the data directory on first start). In development
// the Vite proxy adds it to proxied /api requests, so it never appears in frontend code or the bundle.
function apiToken(): string {
  const dir = process.env.ACCESSPATH_DATA_DIR ?? resolve(__dirname, '..', 'data');
  try {
    return readFileSync(resolve(dir, 'api_token'), 'utf8').trim();
  } catch {
    return '';
  }
}

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8765',
        configure: (proxy) => {
          proxy.on('proxyReq', (req) => {
            const token = apiToken();
            if (token) req.setHeader('X-AccessPath-Token', token);
          });
        },
      },
    },
  },
  // Served by the API at /lab/ (the scan app in web/ is at /).
  base: process.env.VITE_BASE ?? '/lab/',
  build: { outDir: 'dist', sourcemap: false },
  test: { environment: 'jsdom', globals: true, setupFiles: ['./src/test-setup.ts'] },
});
