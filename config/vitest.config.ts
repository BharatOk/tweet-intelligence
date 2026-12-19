import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';
import { resolve } from 'path';

// Area H P2: pin the Vitest root to the repo root so BOTH `npm test` and a
// plain `npx vitest run` resolve the same extension/src globs from config/.
// Includes are absolute so file discovery never depends on the process cwd.
const root = resolve(__dirname, '..');
const abs = (p: string) => resolve(root, p).replace(/\\/g, '/');

export default defineConfig({
  root,
  plugins: [react()],
  server: { fs: { allow: [root] } },
  test: {
    include: [abs('config/src/**/*.test.ts'), abs('config/src/**/*.test.tsx'), abs('extension/src/**/*.test.ts'), abs('extension/src/**/*.test.tsx'), abs('tests/stress/**/*.test.ts'), abs('tests/stress/**/*.test.tsx')],
    exclude: [abs('temp_hud/**'), abs('node_modules/**'), abs('.venv/**')],
    testTimeout: 30000,
    hookTimeout: 30000,
  },
});
