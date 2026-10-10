import { defineConfig } from 'vite';
import { copyFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const projectRoot = resolve(fileURLToPath(new URL('..', import.meta.url)));

export default defineConfig({
  root: projectRoot,
  plugins: [{ name: 'copy-x-page-errors', closeBundle() {
    copyFileSync(resolve(projectRoot, 'extension/x_page_errors.js'), resolve(projectRoot, 'dist/x_page_errors.js'));
    copyFileSync(resolve(projectRoot, 'extension/manifest.json'), resolve(projectRoot, 'dist/manifest.json'));
  } }],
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
