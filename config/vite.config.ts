/// <reference types="vitest" />
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { resolve } from 'path';
import fs from 'fs';

const projectRoot = resolve(__dirname, '..');
const distDir = resolve(projectRoot, 'dist');

export default defineConfig({
  plugins: [
    react(),
    {
      name: 'copy-extension-manifest',
      closeBundle() {
        if (!fs.existsSync(distDir)) {
          fs.mkdirSync(distDir, { recursive: true });
        }
        if (fs.existsSync(resolve(projectRoot, 'extension/manifest.json'))) {
          fs.copyFileSync(resolve(projectRoot, 'extension/manifest.json'), resolve(distDir, 'manifest.json'));
        }
        if (fs.existsSync(resolve(distDir, 'extension/popup.html'))) {
          fs.copyFileSync(resolve(distDir, 'extension/popup.html'), resolve(distDir, 'popup.html'));
        }
        if (fs.existsSync(resolve(distDir, 'extension/app.html'))) {
          fs.copyFileSync(resolve(distDir, 'extension/app.html'), resolve(distDir, 'app.html'));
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
        content_x: resolve(projectRoot, 'extension/src/content/x.ts'),
      },
      output: {
        entryFileNames: (chunkInfo) => {
          if (chunkInfo.name === 'worker') {
            return 'worker.js';
          }
          if (chunkInfo.name === 'content_x') {
            return 'content_x.js';
          }
          return 'assets/[name]-[hash].js';
        },
      },
    },
  },
  test: {
    include: ['../src/**/*.test.ts', '../src/**/*.test.tsx', '../extension/src/**/*.test.ts', '../extension/src/**/*.test.tsx', '../tests/stress/**/*.test.ts', '../tests/stress/**/*.test.tsx'],
    exclude: ['../temp_hud/**', '../node_modules/**', '../.venv/**'],
  },
});
