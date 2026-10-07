import { afterEach, describe, expect, it, vi } from 'vitest';
import { handleMessage, sendXCollectionMessageWithRecovery } from './worker';
import { defaultApiClient } from './api';
import { defaultOutbox } from './outbox';

describe('X content-script dispatch recovery', () => {
  it('reports when the receiver is still missing after content-script injection', async () => {
    const missingReceiver = new Error('Could not establish connection to https://x.com/home?token=secret. Receiving end does not exist.');
    const api = {
      tabs: { sendMessage: vi.fn().mockRejectedValue(missingReceiver) },
      scripting: { executeScript: vi.fn().mockResolvedValue([]) },
    };

    let errorMessage = '';
    try {
      await sendXCollectionMessageWithRecovery(api, 42, { type: 'START_X_COLLECTION' });
    } catch (error: any) {
      errorMessage = error.message;
    }
    expect(errorMessage).toBe('X collection dispatch failed at retry_send (X_DISPATCH_RETRY_SEND_FAILED).');
    expect(errorMessage).not.toContain('secret');
    expect(api.scripting.executeScript).toHaveBeenCalledWith({ target: { tabId: 42 }, files: ['content_x.js'] });
    expect(api.tabs.sendMessage).toHaveBeenCalledTimes(2);
  });

  it('reports an injection failure separately from retry delivery', async () => {
    const api = {
      tabs: { sendMessage: vi.fn().mockRejectedValue(new Error('Receiving end does not exist.')) },
      scripting: { executeScript: vi.fn().mockRejectedValue(new Error('Injection failed at https://x.com/home?token=secret.')) },
    };

    let errorMessage = '';
    try {
      await sendXCollectionMessageWithRecovery(api, 42, { type: 'START_X_COLLECTION' });
    } catch (error: any) {
      errorMessage = error.message;
    }
    expect(errorMessage).toBe('X collection dispatch failed at inject_content_script (X_DISPATCH_INJECTION_FAILED).');
    expect(errorMessage).not.toContain('secret');
    expect(api.tabs.sendMessage).toHaveBeenCalledTimes(1);
  });

  it('does not retain query values from browser dispatch exceptions', async () => {
    const api = {
      tabs: { sendMessage: vi.fn().mockRejectedValue(new Error('Could not establish connection at https://x.com/home?token=secret.')) },
      scripting: { executeScript: vi.fn().mockResolvedValue([]) },
    };

    let errorMessage = '';
    try {
      await sendXCollectionMessageWithRecovery(api, 42, { type: 'START_X_COLLECTION' });
    } catch (error: any) {
      errorMessage = error.message;
    }
    expect(errorMessage).toBe('X collection dispatch failed at initial_send (X_DISPATCH_INITIAL_SEND_FAILED).');
    expect(errorMessage).not.toContain('secret');
  });
});

describe('X durable delivery acknowledgment', () => {
  afterEach(() => vi.restoreAllMocks());
  it('persists before sending and deletes only a Core-acknowledged batch', async () => {
    const add = vi.spyOn(defaultOutbox, 'add').mockResolvedValue('durable');
    const remove = vi.spyOn(defaultOutbox, 'remove').mockResolvedValue();
    const post = vi.spyOn(defaultApiClient, 'postBatches').mockImplementation(async () => {
      expect(add).toHaveBeenCalled();
      expect(remove).not.toHaveBeenCalled();
      return { ok: true, data: { accepted: 1, saved: 0, updated: 1 } };
    });
    const result = await handleMessage({ type: 'X_BATCH', payload: { run_id: 'run', records: [{ kind: 'tweet', tweet_id: '101' }] } });
    expect(result).toMatchObject({ ok: true, data: { saved: 0, updated: 1 } });
    expect(post).toHaveBeenCalledOnce();
    expect(remove).toHaveBeenCalledWith('durable');
  });
  it('retains an unacknowledged batch and never calls it saved', async () => {
    vi.spyOn(defaultOutbox, 'add').mockResolvedValue('pending');
    const remove = vi.spyOn(defaultOutbox, 'remove').mockResolvedValue();
    vi.spyOn(defaultApiClient, 'postBatches').mockResolvedValue({ ok: false, error: { code: 'TIMEOUT', message: 'Timed out', retryable: true } });
    const result = await handleMessage({ type: 'X_BATCH', payload: { run_id: 'run', records: [{ kind: 'tweet', tweet_id: '101' }] } });
    expect(result).toMatchObject({ ok: false, data: { queued: true, count: 1 }, error: { code: 'X_BATCH_QUEUED' } });
    expect(remove).not.toHaveBeenCalled();
  });
});
