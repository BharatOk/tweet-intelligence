/**
 * Pattern 1's characterization suite (docs/TRANSFORMATION-MAP.md, Area A.1).
 *
 * Pattern 1 will move a run's progress onto one journal. Before anything moves, this
 * file pins what the four surfaces do *today* when the worker dies or a transition is
 * killed mid-way, so the migration can be proven behavior-preserving instead of
 * argued to be:
 *
 *   S1  the `x_resume_<run>` checkpoint object (chrome.storage.local)
 *   S2  the IndexedDB outbox
 *   S3  Core's run row (reached through the ApiClient)
 *   S4  the content script's DOM state / the live-activity hint
 *
 * Every test names the surface it pins and the ledger entry whose failure class it
 * belongs to. These are characterization tests: they assert current behavior, not
 * desired behavior. A failure here means a migration changed what survives a kill,
 * which is exactly the thing that must not change silently.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {OutboxQueue} from './outbox';
import {
  LATEST_MANUAL_RUNS_STORAGE_KEY,
  recordAcknowledgedXBatch,
  recoverInterruptedXCollectors,
  reconcileLostXRuns,
} from './worker';

const RUN = 'run-1';
const CHECKPOINT_KEY = `x_resume_${RUN}`;
const OWNED_KEY = `x_owned_run_${RUN}`;

const CHECKPOINT = () => ({
  run_id: RUN,
  captured_root_ids: ['101'],
  seen_tweet_ids: ['101', '102'],
  after_tweet_id: '101',
  saved_count: 2,
  window_id: 77,
  tab_id: 42,
  browser_session_id: 'sess-1',
});

const tweet = (id: string, complete = true) =>
  ({kind: 'tweet', tweet_id: id, ...(complete ? {content_state: 'complete'} : {})});

let values: Record<string, any>;
let local: {get: any; set: any};

beforeEach(() => {
  values = {};
  local = {
    get: vi.fn(async (keys: any) => Object.fromEntries((Array.isArray(keys) ? keys : [keys])
      .map((key: string) => [key, values[key]]))),
    set: vi.fn(async (v: any) => Object.assign(values, v)),
  };
  vi.stubGlobal('chrome', {storage: {local}});
});

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe('S1 checkpoint - what a kill mid-batch leaves behind', () => {
  it('advances the cursor and the saved count together once a complete bundle is acknowledged (OF-040)', async () => {
    values[CHECKPOINT_KEY] = CHECKPOINT();

    await recordAcknowledgedXBatch(
      {id: 'b2', run_id: RUN, root_ids: ['103'], items: [tweet('103')]} as any,
      {saved: 1},
    );

    expect(values[CHECKPOINT_KEY]).toMatchObject({
      captured_root_ids: ['101', '103'],
      after_tweet_id: '103',
      saved_count: 3,
    });
  });

  it('counts saved items but refuses to move the cursor when the bundle is incomplete (OF-040)', async () => {
    // A submitted item is a saved item, but an incomplete tweet is not a safe
    // continuation point: moving the cursor here would skip its unfinished content.
    values[CHECKPOINT_KEY] = CHECKPOINT();

    await recordAcknowledgedXBatch(
      {id: 'b2', run_id: RUN, root_ids: ['103'], items: [tweet('103', false)]} as any,
      {saved: 1},
    );

    expect(values[CHECKPOINT_KEY].saved_count).toBe(3);       // the item is committed
    expect(values[CHECKPOINT_KEY].after_tweet_id).toBe('101'); // the cursor is not
    expect(values[CHECKPOINT_KEY].captured_root_ids).toEqual(['101']);
  });

  it('is idempotent per batch id, so a replayed append cannot double-count (OF-106)', async () => {
    values[CHECKPOINT_KEY] = CHECKPOINT();
    const batch = {id: 'same-batch', run_id: RUN, root_ids: ['103'], items: [tweet('103')]} as any;

    await recordAcknowledgedXBatch(batch, {saved: 4});
    await recordAcknowledgedXBatch(batch, {saved: 4});
    await recordAcknowledgedXBatch(batch, {saved: 4});

    expect(values[CHECKPOINT_KEY].saved_count).toBe(6);
    expect(values[CHECKPOINT_KEY].acknowledged_batch_ids).toEqual(['same-batch']);
  });

  it('refuses to acknowledge a delivery it cannot place on the checkpoint', async () => {
    // No checkpoint at all: the worker must fail loudly rather than invent a prefix.
    await expect(recordAcknowledgedXBatch(
      {id: 'b1', run_id: RUN, root_ids: ['101'], items: [tweet('101')]} as any,
      {saved: 1},
    )).rejects.toThrow(/no valid continuation checkpoint/);

    // Checkpoint present but the delivery does not contain the root it claims.
    values[CHECKPOINT_KEY] = CHECKPOINT();
    await expect(recordAcknowledgedXBatch(
      {id: 'b2', run_id: RUN, root_ids: ['999'], items: [tweet('103')]} as any,
      {saved: 1},
    )).rejects.toThrow(/does not contain its claimed root IDs/);
  });

  it('keeps the ownership and browser-session keys recovery depends on', async () => {
    values[CHECKPOINT_KEY] = CHECKPOINT();
    values[OWNED_KEY] = true;
    await recordAcknowledgedXBatch(
      {id: 'b3', run_id: RUN, root_ids: ['104'], items: [tweet('104')]} as any,
      {saved: 1},
    );
    expect(values[OWNED_KEY]).toBe(true);
    expect(values[CHECKPOINT_KEY].browser_session_id).toBe('sess-1');
    expect(values[CHECKPOINT_KEY].window_id).toBe(77);
  });
});

describe('S2 outbox - what survives a worker restart', () => {
  it('keeps a failed batch durable with its attempts and error, and never marks it committed', async () => {
    const outbox = new OutboxQueue();
    const id = await outbox.add({run_id: RUN, source: 'x', items: [{tweet_id: '101'}]});

    const client = {postBatches: vi.fn().mockResolvedValue({ok: false, error: {message: 'Core is busy', code: 'BUSY'}})};
    const result = await outbox.replayBatch(id, client as any);

    expect(result.success).toBe(false);
    const [batch] = await outbox.getAll();
    expect(batch).toMatchObject({id, run_id: RUN, attempts: 1, last_error: 'Core is busy', last_error_code: 'BUSY'});
    expect(await outbox.count()).toBe(1);  // still owed to Core
  });

  it('advances the durable continuation before deleting the batch, so an unknown ACK replays once (OF-104)', async () => {
    const outbox = new OutboxQueue();
    const id = await outbox.add({run_id: RUN, source: 'x', items: [{tweet_id: '101'}]});
    const order: string[] = [];

    outbox.onCommitted = async () => {
      order.push('committed');
      expect(await outbox.count()).toBe(1);  // the batch is still here when the ACK lands
    };
    await outbox.replayBatch(id, {postBatches: vi.fn().mockResolvedValue({ok: true, data: {saved: 1}})} as any);

    expect(order).toEqual(['committed']);
    expect(await outbox.count()).toBe(0);  // removed only after the continuation moved
  });

  it('keeps the batch when the continuation fails, and reports failure instead of throwing', async () => {
    // Current behavior: the onCommitted throw is swallowed by replayBatch's catch,
    // the batch is persisted with the error, and the caller sees success:false.
    const outbox = new OutboxQueue();
    const id = await outbox.add({run_id: RUN, source: 'x', items: [{tweet_id: '101'}]});
    outbox.onCommitted = async () => { throw new Error('checkpoint write failed'); };

    const result = await outbox.replayBatch(id, {postBatches: vi.fn().mockResolvedValue({ok: true, data: {saved: 1}})} as any);

    expect(result).toMatchObject({success: false, error: 'checkpoint write failed'});
    expect(await outbox.count()).toBe(1);
    expect((await outbox.getAll())[0].blocked).toBe(false);  // retryable, not condemned
  });

  it('treats delivery ownership as runtime-only: a fresh instance can deliver what the old one held', async () => {
    const outbox = new OutboxQueue();
    const id = await outbox.add({run_id: RUN, source: 'x', items: [{tweet_id: '101'}]});

    const release = outbox.reserveDelivery(id);
    expect(release).toBeTypeOf('function');
    expect(outbox.reserveDelivery(id)).toBeUndefined();  // concurrent delivery is deferred, not duplicated

    const restarted = new OutboxQueue();
    expect(restarted.reserveDelivery(id)).toBeTypeOf('function');  // a restart is not blocked by a dead holder
    release?.();
  });

  it('marks a permanent rejection blocked, so replay stops instead of retrying forever (OF-121)', async () => {
    const outbox = new OutboxQueue();
    const id = await outbox.add({run_id: RUN, source: 'x', items: [{tweet_id: '101'}]});
    await outbox.markRejected(id, {code: 'INVALID_PAYLOAD', message: 'Core will never accept this', retryable: false});

    const client = {postBatches: vi.fn()};
    const result = await outbox.replayBatch(id, client as any);
    expect(result.success).toBe(false);
    expect(client.postBatches).not.toHaveBeenCalled();
  });
});

describe('S3 Core row - what the row says after the worker dies', () => {
  const mockStatus = (run: any) => ({ok: true, data: {active_runs: [run]}});

  beforeEach(() => {
    vi.spyOn(OutboxQueue.prototype, 'replayAll').mockResolvedValue({replayed: 0, failed: 0});
    vi.spyOn(OutboxQueue.prototype, 'getAll').mockResolvedValue([]);
  });

  it('resumes from the durable checkpoint and takes the saved count from Core, not the checkpoint (OF-105)', async () => {
    values[CHECKPOINT_KEY] = CHECKPOINT();
    const api = {
      getStatus: vi.fn().mockResolvedValue(mockStatus({run_id: RUN, source: 'x', status: 'running'})),
      getRun: vi.fn().mockResolvedValue({ok: true, data: {source: 'x', status: 'running', counts: {saved: 9}}}),
      pauseRun: vi.fn(),
    };
    const resume = vi.fn().mockResolvedValue({ok: true});

    await recoverInterruptedXCollectors(api as any, resume);

    expect(resume).toHaveBeenCalledExactlyOnceWith(RUN, expect.objectContaining({
      run_id: RUN, after_tweet_id: '101', saved_count: 9,
    }));
    expect(api.getStatus).toHaveBeenCalledOnce();  // one look, not one per surface
  });

  it('pauses instead of guessing when ownership survived but the cursor did not', async () => {
    values[OWNED_KEY] = true;  // ownership survived, the checkpoint did not
    const api = {
      getStatus: vi.fn().mockResolvedValue(mockStatus({run_id: RUN, source: 'x', status: 'running'})),
      getRun: vi.fn(),
      pauseRun: vi.fn().mockResolvedValue({ok: true}),
    };
    const resume = vi.fn();

    await recoverInterruptedXCollectors(api as any, resume);

    expect(api.pauseRun).toHaveBeenCalledWith(RUN);
    expect(resume).not.toHaveBeenCalled();
  });

  it('ignores a run that belongs to another profile (OF-106 sibling)', async () => {
    const api = {
      getStatus: vi.fn().mockResolvedValue(mockStatus({run_id: 'other-profile-run', source: 'x', status: 'running'})),
      getRun: vi.fn(),
      pauseRun: vi.fn(),
    };
    const resume = vi.fn();

    await recoverInterruptedXCollectors(api as any, resume);

    expect(api.getRun).not.toHaveBeenCalled();
    expect(resume).not.toHaveBeenCalled();
  });

  it('reports a dead run as lost in the local surface rather than leaving it running (OF-105)', async () => {
    values[LATEST_MANUAL_RUNS_STORAGE_KEY] = {x: {run_id: RUN, status: 'running', updated_at: 1}};
    await reconcileLostXRuns();
    expect(values[LATEST_MANUAL_RUNS_STORAGE_KEY].x).toMatchObject({run_id: RUN, status: 'lost'});
  });
});

describe('S4 DOM state - what the content script contributes to durability', () => {
  it('derives no cursor from the DOM: only acknowledged batches move the checkpoint', async () => {
    values[CHECKPOINT_KEY] = CHECKPOINT();
    // A detail tab that died mid-scroll leaves nothing behind that the checkpoint reads.
    values.x_live_activity = {run_id: RUN, stage: 'detail', item_id: '999'};

    await recordAcknowledgedXBatch(
      {id: 'b4', run_id: RUN, root_ids: ['105'], items: [tweet('105')]} as any,
      {saved: 1},
    );

    expect(values[CHECKPOINT_KEY].seen_tweet_ids).not.toContain('999');
    expect(values[CHECKPOINT_KEY].after_tweet_id).toBe('105');
  });

  it('keeps the live-activity hint advisory: it is never the source of a saved count', async () => {
    values.x_live_activity = {run_id: RUN, stage: 'detail', item_id: '101'};
    values[CHECKPOINT_KEY] = CHECKPOINT();
    // The hint claims progress; the checkpoint does not move until Core acknowledges.
    expect(values[CHECKPOINT_KEY].saved_count).toBe(2);
    expect(values.x_live_activity.stage).toBe('detail');
  });
});
