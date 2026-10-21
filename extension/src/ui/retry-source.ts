import { ApiClient } from '../api';

export async function retrySource(api: ApiClient, source: string, itemUrl?: string, errorCode?: string) {
  if (errorCode === 'EMBEDDING_FAILED') return api.retryMissingEmbeddings();
  if (errorCode === 'DB_COMMIT_FAILED' || errorCode === 'X_BATCH_QUEUED') {
    if (typeof chrome === 'undefined' || !chrome.runtime?.sendMessage) throw new Error('Extension worker is unavailable; queued source is preserved.');
    const result = await chrome.runtime.sendMessage({ type: 'REPLAY_OUTBOX' });
    if (result?.data?.failed) throw new Error(`${result.data.failed} queued batches remain unacknowledged. Saved source is retained for retry.`);
    if (result?.data?.deferred) throw new Error(`${result.data.deferred} queued batches are already being delivered. Wait for their acknowledgement before retrying.`);
    return result;
  }
  if (source === 'x') {
    if (typeof chrome === 'undefined' || !chrome.runtime?.sendMessage) throw new Error('Extension worker is unavailable; X retry was not started.');
    const response = await chrome.runtime.sendMessage({ type: 'RUN_NOW', payload: { source: 'x', retry: true } });
    if (!response || typeof response.ok !== 'boolean') throw new Error('Extension worker did not acknowledge X retry.');
    return response;
  }
  return api.retryError(source, itemUrl);
}
