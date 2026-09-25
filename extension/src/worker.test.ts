import { describe, expect, it, vi } from 'vitest';
import { sendXCollectionMessageWithRecovery } from './worker';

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
