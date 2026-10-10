// @vitest-environment jsdom
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';
import { expect, it } from 'vitest';

it('relays the exact observed Viewer429 but ignores unrelated errors and other origins', () => {
  let listener: (event: {reason: unknown}) => void = () => {};
  const source = readFileSync('extension/x_page_errors.js', 'utf8');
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
