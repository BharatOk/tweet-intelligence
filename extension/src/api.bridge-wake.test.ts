// Wave 73 Area A P1-1: verify ApiClient auto-wakes Core via loopback-only
// unauthenticated POST http://127.0.0.1:3011/v1/wake on network rejection
// (e.g. POST /v1/x/batches after 60s Core idle exit) without retrying HTTP
// error responses on mutations.
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ApiClient } from './api';

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe('ApiClient bridge auto-wake fallback (:3011)', () => {
  it('wakes Core via POST :3011/v1/wake without auth and retries POST /v1/x/batches once', async () => {
    vi.useFakeTimers();

    const fetcher = vi.fn()
      .mockRejectedValueOnce(new TypeError('Failed to fetch'))
      .mockResolvedValueOnce(new Response(JSON.stringify({ ok: true, status: 'awake' }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ ok: true, data: { accepted: 3, saved: 3 } }), { status: 200 }));
    vi.stubGlobal('fetch', fetcher);

    const pending = new ApiClient().postBatches({ run_id: 'run_w73', records: [{ id: '1' }] });
    await vi.advanceTimersByTimeAsync(300);
    const res = await pending;

    expect(res).toEqual({ ok: true, data: { accepted: 3, saved: 3 } });
    expect(fetcher).toHaveBeenCalledTimes(3);
    expect(fetcher.mock.calls[0][0]).toBe('http://127.0.0.1:3010/v1/x/batches');
    expect(fetcher.mock.calls[1][0]).toBe('http://127.0.0.1:3011/v1/wake');
    expect((fetcher.mock.calls[1][1] as RequestInit).method).toBe('POST');
    expect((fetcher.mock.calls[1][1] as RequestInit).headers).toBeUndefined();
    expect(fetcher.mock.calls[2][0]).toBe('http://127.0.0.1:3010/v1/x/batches');
  });

  it('retries :3010 once after backoff when POST :3011/v1/wake is unreachable', async () => {
    vi.useFakeTimers();
    const fetcher = vi.fn()
      .mockRejectedValueOnce(new TypeError('Failed to fetch'))
      .mockRejectedValueOnce(new TypeError('Bridge down'))
      .mockResolvedValueOnce(new Response(JSON.stringify({ ok: true, data: { accepted: 1 } }), { status: 200 }));
    vi.stubGlobal('fetch', fetcher);

    const pending = new ApiClient().postBatches({ run_id: 'run_w73_retry', records: [{}] });
    await vi.advanceTimersByTimeAsync(900);
    const res = await pending;

    expect(res).toEqual({ ok: true, data: { accepted: 1 } });
    expect(fetcher).toHaveBeenCalledTimes(3);
    expect(fetcher.mock.calls[1][0]).toBe('http://127.0.0.1:3011/v1/wake');
    expect((fetcher.mock.calls[1][1] as RequestInit).method).toBe('POST');
    expect(fetcher.mock.calls[2][0]).toBe('http://127.0.0.1:3010/v1/x/batches');
  });

  it('never triggers bridge wake or mutation replay on HTTP 500/503 responses', async () => {
    const fetcher = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ ok: false, error: { code: 'DB_ERROR', message: 'locked' } }), { status: 503 })
    );
    vi.stubGlobal('fetch', fetcher);

    const res = await new ApiClient().postBatches({ run_id: 'run_http_err', records: [{}] });
    expect(res).toEqual({ ok: false, error: { code: 'DB_ERROR', message: 'locked' } });
    expect(fetcher).toHaveBeenCalledTimes(1);
  });
});
