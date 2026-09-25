import { afterEach, describe, expect, it, vi } from 'vitest';
import { ApiClient } from '../extension/src/api';

describe('ApiClient.getErrors', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('preserves the items array returned by GET /v1/errors', async () => {
    const items = [
      { code: 'NAVIGATION_FAILED', message: 'Could not load the post', resolved: false },
      { code: 'TEMP_TIMEOUT', message: 'Temporary connection timeout', resolved: true },
    ];
    const fetchMock = vi.fn().mockResolvedValue({
      json: async () => ({ ok: true, data: { items, total: 2, has_more: false } }),
    });
    vi.stubGlobal('fetch', fetchMock);

    const response = await new ApiClient('http://127.0.0.1:3010').getErrors(5);

    expect(fetchMock.mock.calls[0][0]).toBe('http://127.0.0.1:3010/v1/errors?limit=5&offset=0');
    expect(response.data?.items).toEqual(items);
    expect(response.data?.total).toBe(2);
  });
});
