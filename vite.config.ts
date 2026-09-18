/// <reference types="vitest" />
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { resolve } from 'path';
import fs from 'fs';

export default defineConfig({
  plugins: [
    react(),
    {
      name: 'copy-extension-manifest',
      closeBundle() {
        if (!fs.existsSync('dist')) {
          fs.mkdirSync('dist', { recursive: true });
        }
        if (fs.existsSync('extension/manifest.json')) {
          fs.copyFileSync('extension/manifest.json', 'dist/manifest.json');
        }
        if (fs.existsSync('dist/extension/popup.html')) {
          fs.copyFileSync('dist/extension/popup.html', 'dist/popup.html');
        }
        if (fs.existsSync('dist/extension/app.html')) {
          fs.copyFileSync('dist/extension/app.html', 'dist/app.html');
        }
      },
    },
  ],
  build: {
    outDir: 'dist',
    emptyOutDir: true,
    rollupOptions: {
      input: {
        popup: resolve(__dirname, 'extension/popup.html'),
        app: resolve(__dirname, 'extension/app.html'),
        worker: resolve(__dirname, 'extension/src/worker.ts'),
        content_x: resolve(__dirname, 'extension/src/content/x.ts'),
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
    include: ['src/**/*.test.ts', 'src/**/*.test.tsx', 'tests/stress/**/*.test.ts', 'tests/stress/**/*.test.tsx'],
    exclude: ['temp_hud/**', 'node_modules/**', '.venv/**'],
  },
});
