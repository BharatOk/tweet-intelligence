import { describe, expect, it, vi } from 'vitest';
import { sendXCollectionMessageWithRecovery } from './worker';

describe('X content-script dispatch recovery', () => {
  it('reports when the receiver is still missing after content-script injection', async () => {
    const missingReceiver = new Error('Could not establish connection. Receiving end does not exist.');
    const api = {
      tabs: { sendMessage: vi.fn().mockRejectedValue(missingReceiver) },
      scripting: { executeScript: vi.fn().mockResolvedValue([]) },
    };

    await expect(sendXCollectionMessageWithRecovery(api, 42, { type: 'START_X_COLLECTION' }))
      .rejects.toThrow('X collection dispatch failed at retry_send: Could not establish connection. Receiving end does not exist.');
    expect(api.scripting.executeScript).toHaveBeenCalledWith({ target: { tabId: 42 }, files: ['content_x.js'] });
    expect(api.tabs.sendMessage).toHaveBeenCalledTimes(2);
  });

  it('reports an injection failure separately from retry delivery', async () => {
    const api = {
      tabs: { sendMessage: vi.fn().mockRejectedValue(new Error('Receiving end does not exist.')) },
      scripting: { executeScript: vi.fn().mockRejectedValue(new Error('Injection is forbidden in this document.')) },
    };

    await expect(sendXCollectionMessageWithRecovery(api, 42, { type: 'START_X_COLLECTION' }))
      .rejects.toThrow('X collection dispatch failed at inject_content_script: Injection is forbidden in this document.');
    expect(api.tabs.sendMessage).toHaveBeenCalledTimes(1);
  });
});
