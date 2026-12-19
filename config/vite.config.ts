/// <reference types="vitest" />
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { resolve } from 'path';

const projectRoot = resolve(__dirname, '..');
const distDir = resolve(projectRoot, 'dist');

// Mega-Wave 98A: dist/ is the standalone dashboard only (dist/app.html + dist/assets/).
// Retired extension/native-host artifacts (popup, worker, manifest, content_x,
// x_page_errors) are intentionally not emitted.
export default defineConfig(({ command }) => ({
  // Building from extension/ so app.html lands at dist/app.html; tests keep the
  // repo root so their extension/src globs resolve.
  root: command === 'build' ? resolve(projectRoot, 'extension') : projectRoot,
  base: '/',
  plugins: [react()],
  build: {
    outDir: distDir,
    emptyOutDir: true,
    rollupOptions: {
      input: {
        app: resolve(projectRoot, 'extension/app.html'),
      },
    },
  },
  test: {
    include: ['src/**/*.test.ts', 'src/**/*.test.tsx', 'extension/src/**/*.test.ts', 'extension/src/**/*.test.tsx', 'tests/stress/**/*.test.ts', 'tests/stress/**/*.test.tsx'],
    exclude: ['temp_hud/**', 'node_modules/**', '.venv/**'],
    testTimeout: 30000,
    hookTimeout: 30000,
  },
}));
