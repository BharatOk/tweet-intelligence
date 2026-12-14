// @vitest-environment jsdom
import { existsSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { runInNewContext } from 'node:vm';
import { expect, it } from 'vitest';

it('relays the exact observed Viewer429 but ignores unrelated errors and other origins', () => {
  let listener: (event: {reason: unknown}) => void = () => {};
  const repoFile = (p: string) => {
    for (let dir = process.cwd(); ; dir = dirname(dir)) {
      const candidate = join(dir, p);
      if (existsSync(candidate)) return candidate;
      if (dirname(dir) === dir) throw new Error(`fixture not found walking up from cwd: ${p}`);
    }
  };
  const source = readFileSync(repoFile('extension/x_page_errors.js'), 'utf8');
  runInNewContext(source, { addEventListener: (_type: string, fn: typeof listener) => { listener = fn; }, document });
  try {
    for (const reason of ['HTTP-429', 'Error: ApiError: https://example.com/i/api/graphql/token/Viewer HTTP-429 codes:[1003]',
      'Error: ApiError: https://x.com/i/api/graphql/token/Viewer HTTP-401 codes:[32]']) {
      listener({reason});
      expect(document.documentElement.hasAttribute('data-ti-x-rate-limited')).toBe(false);
    }
    listener({reason: new Error('ApiError: https://x.com/i/api/graphql/TpQxQtWMTMnIAMPlMGMqNw/Viewer HTTP-429 codes:[1003]')});
    expect(document.documentElement.getAttribute('data-ti-x-rate-limited')).toBe('true');
    expect(document.documentElement.outerHTML).not.toContain('TpQxQtWMTMnIAMPlMGMqNw');
  } finally { document.documentElement.removeAttribute('data-ti-x-rate-limited'); }
});
