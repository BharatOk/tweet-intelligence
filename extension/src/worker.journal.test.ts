import { afterEach, describe, expect, it, vi } from 'vitest';
import { handleMessage, reconcileLostXRuns, recordAcknowledgedXBatch, xRunJournal, LATEST_MANUAL_RUNS_STORAGE_KEY } from './worker';
import { defaultApiClient } from './api';
import { defaultOutbox } from './outbox';

// Pattern 1 (Area A.1): the run journal is the durable record of what a run did.
// These tests pin the wiring, not the journal's own rules (runJournal.test.ts).

const storageFor = (values: Record<string, any>) => ({
  get: vi.fn(async (keys: any) => {
    const list = typeof keys === 'string' ? [keys] : keys;
    return Object.fromEntries(list.map((key: string) => [key, values[key]]));
  }),
  set: vi.fn(async (value: Record<string, any>) => { Object.assign(values, value); }),
});

const checkpointFor = (runId: string) => ({
  run_id: runId, captured_root_ids: [], seen_tweet_ids: [], after_tweet_id: '', saved_count: 0, window_id: 900, tab_id: 42,
});

const types = async (runId: string) => (await xRunJournal.read(runId)).map(event => event.type);

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe('the run journal is wired to the capture path', () => {
  it('counts a delivery as saved only when it commits, and only once', async () => {
    const runId = 'journal-commit';
    const values: Record<string, any> = { [`x_resume_${runId}`]: checkpointFor(runId) };
    vi.stubGlobal('chrome', { storage: { local: storageFor(values) } });
    const batch = {
      id: 'batch-1', run_id: runId, root_ids: ['101'],
      items: [{ kind: 'tweet', tweet_id: '101', content_state: 'complete' }],
    };

    await recordAcknowledgedXBatch(batch, { saved: 1 });
    await recordAcknowledgedXBatch(batch, { saved: 1 });

    const state = await xRunJournal.replay(runId);
    expect(state).toMatchObject({ saved: 1, failed: 0, committed_ids: ['101'], unresolved_ids: [] });
    expect(await types(runId)).toEqual(['batch_committed']);
  });

  it('records a batch through reserve, retain, submit, acknowledge and commit', async () => {
    const runId = 'journal-batch-ok';
    const values: Record<string, any> = { [`x_resume_${runId}`]: checkpointFor(runId) };
    vi.stubGlobal('chrome', { storage: { local: storageFor(values) } });
    vi.spyOn(defaultOutbox, 'add').mockResolvedValue('durable-1');
    vi.spyOn(defaultOutbox, 'remove').mockResolvedValue();
    vi.spyOn(defaultApiClient, 'postBatches').mockResolvedValue({ ok: true, data: { saved: 1 } } as any);

    const result = await handleMessage({
      type: 'X_BATCH',
      payload: { run_id: runId, root_ids: ['101'], records: [{ kind: 'tweet', tweet_id: '101', content_state: 'complete' }] },
    });

    expect(result).toMatchObject({ ok: true });
    expect(await types(runId)).toEqual([
      'batch_reserved', 'batch_retained', 'batch_submitted', 'batch_acknowledged', 'batch_committed',
    ]);
    expect(await xRunJournal.replay(runId)).toMatchObject({ saved: 1, failed: 0 });
  });

  it('records a retained-but-unacknowledged batch as failed, never as saved', async () => {
    const runId = 'journal-batch-queued';
    vi.spyOn(defaultOutbox, 'add').mockResolvedValue('durable-2');
    vi.spyOn(defaultOutbox, 'remove').mockResolvedValue();
    vi.spyOn(defaultOutbox, 'markRejected').mockResolvedValue();
    vi.spyOn(defaultApiClient, 'postBatches').mockResolvedValue({
      ok: false, error: { code: 'TIMEOUT', message: 'Timed out', retryable: true },
    } as any);

    const result = await handleMessage({
      type: 'X_BATCH',
      payload: { run_id: runId, records: [{ kind: 'tweet', tweet_id: '202' }] },
    });

    expect(result).toMatchObject({ ok: false, error: { code: 'X_BATCH_QUEUED' } });
    const state = await xRunJournal.replay(runId);
    expect(state).toMatchObject({ saved: 0, failed: 1, unresolved_ids: [] });
    expect(state!.last_event).toMatchObject({
      type: 'batch_failed', detail: { cause_code: 'TIMEOUT', retryable: true },
    });
  });

  it('keeps a stop that nothing acknowledged as stop_unacknowledged across the answer', async () => {
    const runId = 'journal-stop-unacked';
    const values: Record<string, any> = {};
    vi.stubGlobal('chrome', {
      storage: { local: storageFor(values) },
      tabs: { query: vi.fn(async () => []), sendMessage: vi.fn(async () => ({ ok: true, data: { stopped: true } })) },
    });
    vi.spyOn(defaultApiClient, 'cancelRun').mockResolvedValue({
      ok: true, data: { source: 'x', status: 'interrupted', stop_reason: 'user_cancelled' },
    } as any);

    const result = await handleMessage({ type: 'CANCEL_RUN', payload: { run_id: runId } });

    expect((result as any).data).toMatchObject({
      collector_stop_acknowledged: false, collector_status: 'stop_unacknowledged',
    });
    expect(await types(runId)).toEqual(['stop_requested']);
    expect((await xRunJournal.replay(runId))!.status).toBe('stop_unacknowledged');
  });

  it('records an acknowledged stop and reports stopped from the journal', async () => {
    const runId = 'journal-stop-acked';
    const values: Record<string, any> = {};
    vi.stubGlobal('chrome', {
      storage: { local: storageFor(values) },
      tabs: {
        query: vi.fn(async () => [{ id: 7 }]),
        sendMessage: vi.fn(async () => ({ ok: true, data: { stopped: true } })),
      },
    });
    vi.spyOn(defaultApiClient, 'cancelRun').mockResolvedValue({
      ok: true, data: { source: 'x', status: 'interrupted', stop_reason: 'user_cancelled' },
    } as any);

    const result = await handleMessage({ type: 'CANCEL_RUN', payload: { run_id: runId } });

    expect((result as any).data).toMatchObject({
      collector_stop_acknowledged: true, collector_status: 'stop_acknowledged',
    });
    expect(await types(runId)).toEqual(['stop_requested', 'stop_acknowledged']);
    expect((await xRunJournal.replay(runId))!.status).toBe('stopped');
  });

  it('records the run frame and its terminal outcome when collection cannot start', async () => {
    const runId = 'journal-run-failed';
    const values: Record<string, any> = {};
    vi.stubGlobal('chrome', { storage: { local: storageFor(values) } });
    vi.spyOn(defaultApiClient, 'startRun').mockResolvedValue({ ok: true, data: { run_id: runId, status: 'running' } } as any);
    vi.spyOn(defaultApiClient, 'finishXRun').mockResolvedValue({ ok: true, data: { status: 'failed' } } as any);

    const result = await handleMessage({ type: 'RUN_NOW', payload: { source: 'x' } });

    expect(result).toMatchObject({ ok: false, error: { code: 'X_COLLECTION_FAILED' } });
    expect(await types(runId)).toEqual(['run_started', 'run_finished']);
    expect(await xRunJournal.replay(runId)).toMatchObject({ status: 'failed', saved: 0, failed: 0 });
  });

  it('does not call a run lost when its journal already recorded a terminal outcome', async () => {
    const runId = 'journal-terminal';
    const values: Record<string, any> = { [LATEST_MANUAL_RUNS_STORAGE_KEY]: { x: { run_id: runId, status: 'running' } } };
    const storage = storageFor(values);
    vi.stubGlobal('chrome', { storage: { local: storage } });
    await xRunJournal.append(runId, 'run_started');
    await xRunJournal.append(runId, 'run_finished', { detail: { status: 'completed', saved: 3, failed: 0 } });

    await reconcileLostXRuns();

    expect(storage.set).not.toHaveBeenCalled();
    expect(await types(runId)).toEqual(['run_started', 'run_finished']);
  });

  it('records a lost run when the journal has no terminal event', async () => {
    const runId = 'journal-lost';
    const values: Record<string, any> = { [LATEST_MANUAL_RUNS_STORAGE_KEY]: { x: { run_id: runId, status: 'running' } } };
    vi.stubGlobal('chrome', { storage: { local: storageFor(values) } });
    await xRunJournal.append(runId, 'run_started');
    await xRunJournal.append(runId, 'batch_committed', { ids: ['303'], detail: { saved: 1 } });

    await reconcileLostXRuns();

    expect(values[LATEST_MANUAL_RUNS_STORAGE_KEY].x.status).toBe('lost');
    expect(await types(runId)).toEqual(['run_started', 'batch_committed', 'run_lost']);
    expect(await xRunJournal.replay(runId)).toMatchObject({ status: 'lost', saved: 1 });
  });
});
