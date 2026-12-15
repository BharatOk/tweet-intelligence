import { afterEach, describe, expect, it, vi } from 'vitest';
import { webcrypto } from 'node:crypto';
import { ApiClient } from './api';

function respond(body: unknown, status = 200) {
  const fetcher = vi.fn().mockImplementation(async () => new Response(JSON.stringify(body), { status }));
  vi.stubGlobal('fetch', fetcher);
  return fetcher;
}
afterEach(() => vi.unstubAllGlobals());

describe('API response contract', () => {
  it.each([null, [], 'connected', true, {detail: 'validation failed'}, {ok: 'true', data: {}},
    {ok: 1, data: {}}, {ok: true}, {ok: false}, {ok: false, error: null},
    {ok: false, error: {code: 'BAD'}}, {ok: false, error: {code: 1, message: 'bad'}},
    {ok: false, error: {code: '', message: 'bad'}}])('rejects a malformed envelope: %j', async body => {
    respond(body);
    expect(await new ApiClient().getHealth()).toMatchObject({ok: false, error: {code: 'INVALID_RESPONSE'}});
  });
  it.each([400, 409, 429, 500, 503])('never acknowledges a success envelope on HTTP %s', async status => {
    respond({ok: true, data: {saved: 1}}, status);
    expect(await new ApiClient().postBatches({run_id: 'kept', records: [{}]}))
      .toMatchObject({ok: false, error: {code: 'HTTP_ERROR', details: {http_status: status}}});
  });
  it.each([null, false, 0, '', [], {saved: 0, receipt: 'unchanged'}])('preserves valid success data exactly: %j', async data => {
    const envelope = {ok: true, data}; respond(envelope);
    expect(await new ApiClient().getHealth()).toEqual(envelope);
  });
  it.each([200, 409, 503])('preserves structured backend failure on HTTP %s', async status => {
    const envelope = {ok: false, error: {code: 'STORAGE_BUSY', message: 'Wait', retryable: true,
      action: 'Retry later', details: {run_id: 'retained'}}}; respond(envelope, status);
    expect(await new ApiClient().getHealth()).toEqual(envelope);
  });
  it('keeps an explicit permanent rejection unchanged', async () => {
    const envelope = {ok: false, error: {code: 'RUN_CANCELLED', message: 'Held for consent', retryable: false}};
    respond(envelope, 409); expect(await new ApiClient().getHealth()).toEqual(envelope);
  });
  it('reports invalid JSON separately from network unavailability', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('not JSON', {status: 502})));
    expect(await new ApiClient().getHealth()).toMatchObject({ok: false, error: {code: 'INVALID_JSON'}});
  });
  it('wave32: retries transient offline failures twice then succeeds (cold-open wake)', async () => {
    const fetcher = vi.fn()
      .mockRejectedValueOnce(new TypeError('Disconnected'))
      .mockRejectedValueOnce(new TypeError('Disconnected'))
      .mockResolvedValueOnce(new Response(JSON.stringify({ok: true, data: {status: 'ok'}}), {status: 200}));
    vi.stubGlobal('fetch', fetcher);
    expect(await new ApiClient().getHealth()).toMatchObject({ok: true, data: {status: 'ok'}});
    expect(fetcher).toHaveBeenCalledTimes(3);
  });
  it('wave32: gives up after 2 retries on persistent offline', async () => {
    const fetcher = vi.fn().mockRejectedValue(new TypeError('Disconnected'));
    vi.stubGlobal('fetch', fetcher);
    expect(await new ApiClient().getHealth()).toMatchObject({ok: false, error: {code: 'OFFLINE'}});
    expect(fetcher).toHaveBeenCalledTimes(3);
  });
  it('keeps network failures distinct', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Disconnected')));
    expect(await new ApiClient().getHealth()).toMatchObject({ok: false, error: {code: 'OFFLINE'}});
  });
  it('can recover on the next request without replaying a mutation automatically', async () => {
    const fetcher = respond({ok: 'true', data: {saved: 1}});
    fetcher.mockImplementationOnce(async () => new Response(JSON.stringify({ok: 'true', data: {saved: 1}})))
      .mockImplementationOnce(async () => new Response(JSON.stringify({ok: true, data: {saved: 1}})));
    const client = new ApiClient();
    expect((await client.postBatches({run_id: 'same', records: [{}]})).ok).toBe(false);
    expect(fetcher).toHaveBeenCalledTimes(1);
    expect(await client.postBatches({run_id: 'same', records: [{}]})).toEqual({ok: true, data: {saved: 1}});
    expect(fetcher).toHaveBeenCalledTimes(2);
  });
  it('stops staged upload on a malformed intermediate acknowledgement', async () => {
    vi.stubGlobal('crypto', webcrypto);
    const fetcher = respond({ok: 'true', data: {staged: true}});
    expect(await new ApiClient().postBatches({run_id: 'held', records: [{text: 'x'.repeat(200000)}]}))
      .toMatchObject({ok: false, error: {code: 'INVALID_RESPONSE'}});
    expect(fetcher).toHaveBeenCalledTimes(1);
  });
});
