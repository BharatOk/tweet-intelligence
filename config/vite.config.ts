/// <reference types="vitest" />
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { resolve } from 'path';
import fs from 'fs';

const projectRoot = resolve(__dirname, '..');
const distDir = resolve(projectRoot, 'dist');

export default defineConfig({
  root: projectRoot,
  base: '/',
  plugins: [
    react(),
    {
      name: 'copy-extension-manifest',
      closeBundle() {
        if (!fs.existsSync(distDir)) {
          fs.mkdirSync(distDir, { recursive: true });
        }
        fs.copyFileSync(resolve(projectRoot, 'extension/x_page_errors.js'), resolve(distDir, 'x_page_errors.js'));
        if (fs.existsSync(resolve(projectRoot, 'extension/manifest.json'))) {
          fs.copyFileSync(resolve(projectRoot, 'extension/manifest.json'), resolve(distDir, 'manifest.json'));
        }
        if (fs.existsSync(resolve(distDir, 'extension/popup.html'))) {
          fs.copyFileSync(resolve(distDir, 'extension/popup.html'), resolve(distDir, 'popup.html'));
        }
        if (fs.existsSync(resolve(distDir, 'extension/app.html'))) {
          fs.copyFileSync(resolve(distDir, 'extension/app.html'), resolve(distDir, 'app.html'));
        }
        const distExtensionDir = resolve(distDir, 'extension');
        if (fs.existsSync(distExtensionDir)) {
          fs.rmSync(distExtensionDir, { recursive: true, force: true });
        }
      },
    },
  ],
  build: {
    outDir: distDir,
    emptyOutDir: true,
    rollupOptions: {
      input: {
        popup: resolve(projectRoot, 'extension/popup.html'),
        app: resolve(projectRoot, 'extension/app.html'),
        worker: resolve(projectRoot, 'extension/src/worker.ts'),
      },
      output: {
        entryFileNames: (chunkInfo) => {
          if (chunkInfo.name === 'worker') {
            return 'worker.js';
          }
          return 'assets/[name]-[hash].js';
        },
      },
    },
  },
  test: {
    include: ['src/**/*.test.ts', 'src/**/*.test.tsx', 'extension/src/**/*.test.ts', 'extension/src/**/*.test.tsx', 'tests/stress/**/*.test.ts', 'tests/stress/**/*.test.tsx'],
    exclude: ['temp_hud/**', 'node_modules/**', '.venv/**'],
    testTimeout: 30000,
    hookTimeout: 30000,
  },
});
