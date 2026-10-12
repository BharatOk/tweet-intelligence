import { afterEach, expect, it, vi } from 'vitest';
import { observeSetupAccount, handleMessage } from './worker';
import { defaultApiClient } from './api';
afterEach(() => { vi.restoreAllMocks(); vi.unstubAllGlobals(); });
it('does not inject into unloaded documents and does not guess an account', async () => {
  const send = vi.fn(); const inject = vi.fn();
  vi.stubGlobal('chrome', { tabs: { query: async () => [{ id: 1, status: 'unloaded' }], sendMessage: send }, scripting: { executeScript: inject } });
  await expect(observeSetupAccount()).rejects.toThrow('Open a signed-in X tab');
  expect(send).not.toHaveBeenCalled(); expect(inject).not.toHaveBeenCalled();
});
it('rejects conflicting accounts and verifies only a matching fresh identity', async () => {
  const send = vi.fn(async (id: number) => ({ ok: true, data: { loggedIn: true, handle: id === 1 ? '@One' : '@Two' } }));
  const query = vi.fn(async () => [{ id: 1, status: 'complete' }, { id: 2, status: 'complete' }]);
  vi.stubGlobal('chrome', { tabs: { query, sendMessage: send } });
  await expect(observeSetupAccount()).rejects.toThrow('Conflicting X accounts');
  query.mockResolvedValue([{ id: 1, status: 'complete' }]);
  const health = vi.spyOn(defaultApiClient, 'getHealth').mockResolvedValue({ ok: true, data: { ready: true } } as any);
  const storage = vi.spyOn(defaultApiClient, 'verifySetup').mockResolvedValue({ ok: false, error: { code: 'STORAGE', message: 'Write failed' } });
  expect((await handleMessage({ type: 'VERIFY_SETUP', payload: { expected_handle: '@Wrong' } })).error?.code).toBe('WRONG_ACCOUNT');
  expect(health).not.toHaveBeenCalled();
  expect((await handleMessage({ type: 'VERIFY_SETUP', payload: { expected_handle: '@One' } })).ok).toBe(false);
  storage.mockResolvedValue({ ok: true, data: { database_write_read: true, test_row_removed: true } });
  expect((await handleMessage({ type: 'VERIFY_SETUP', payload: { expected_handle: '@one' } })).data).toMatchObject({ worker_loopback: true, handle: '@One' });
});
