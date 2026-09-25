import { defineConfig } from 'vite';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const projectRoot = resolve(fileURLToPath(new URL('..', import.meta.url)));

export default defineConfig({
  root: projectRoot,
  build: {
    outDir: resolve(projectRoot, 'dist'),
    emptyOutDir: false,
    lib: {
      entry: resolve(projectRoot, 'extension/src/content/x.ts'),
      name: 'TweetIntelligenceContent',
      formats: ['iife'],
      fileName: () => 'content_x.js',
    },
  },
});
