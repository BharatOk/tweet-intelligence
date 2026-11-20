import { afterEach, describe, expect, it, vi } from 'vitest';
import { ApiClient } from './api';

function respondPages(pages: Array<{ items: any[]; total: number; has_more: boolean }>) {
  let i = 0;
  const fetcher = vi.fn().mockImplementation(async () => {
    const page = pages[Math.min(i, pages.length - 1)];
    i += 1;
    return new Response(JSON.stringify({ ok: true, data: page }), { status: 200 });
  });
  vi.stubGlobal('fetch', fetcher);
  return fetcher;
}
afterEach(() => vi.unstubAllGlobals());

describe('getErrorLog - bounded source-filtered error surface', () => {
  it('filters by source, pages forward, and counts only matched items', async () => {
    const fetcher = respondPages([
      { items: [
        { code: 'X_CAPTURE_FAILED', source: 'x', message: 'x1' },
        { code: 'CAPTIONS_DISABLED', source: 'youtube', message: 'y1' },
      ], total: 1971, has_more: true },
      { items: [
        { code: 'FAILED', source: 'youtube', message: 'y2' },
      ], total: 1971, has_more: false },
    ]);
    const res = await new ApiClient().getErrorLog('youtube', 100);
    expect(res.ok).toBe(true);
    expect(res.data!.items.map(e => e.message)).toEqual(['y1', 'y2']);
    expect(res.data!.total).toBe(2);          // NOT the all-sources envelope total of 1971
    expect(res.data!.has_more).toBe(false);
    expect(res.data!.source).toBe('youtube');
    expect(fetcher).toHaveBeenCalledTimes(2);
    expect(fetcher.mock.calls[0][0]).toContain('offset=0');
    expect(fetcher.mock.calls[1][0]).toContain('offset=100');
  });

  it('stops at the cap and reports has_more without trusting the envelope total', async () => {
    respondPages([
      { items: Array.from({ length: 100 }, () => ({ source: 'youtube', message: 'y' })), total: 1971, has_more: true },
    ]);
    const res = await new ApiClient().getYoutubeErrors(3);
    expect(res.ok).toBe(true);
    expect(res.data!.items).toHaveLength(3);
    expect(res.data!.total).toBe(3);
    expect(res.data!.has_more).toBe(true);
  });

  it('with no source returns all items (All filter)', async () => {
    respondPages([{ items: [
      { source: 'x', message: 'x' }, { source: 'youtube', message: 'y' },
    ], total: 2, has_more: false }]);
    const res = await new ApiClient().getErrorLog(undefined, 10);
    expect(res.data!.items).toHaveLength(2);
    expect(res.data!.total).toBe(2);
  });

  it('returns a backend failure unchanged', async () => {
    const fetcher = vi.fn().mockImplementation(async () => new Response(JSON.stringify({
      ok: false, error: { code: 'STORAGE_BUSY', message: 'Wait' },
    }), { status: 503 }));
    vi.stubGlobal('fetch', fetcher);
    const res = await new ApiClient().getYoutubeErrors();
    expect(res.ok).toBe(false);
    expect(res.error?.code).toBe('STORAGE_BUSY');
  });
});

describe('getChannelVideos', () => {
  it('passes limit/offset and URL-encodes the channel id', async () => {
    const fetcher = respondPages([{ items: [], total: 0, has_more: false }]);
    const res = await new ApiClient().getChannelVideos('UC a/b', 100, 50);
    expect(res.ok).toBe(true);
    const url = fetcher.mock.calls[0][0] as string;
    expect(url).toContain('/v1/channels/UC%20a%2Fb/videos');
    expect(url).toContain('limit=100');
    expect(url).toContain('offset=50');
  });
});
