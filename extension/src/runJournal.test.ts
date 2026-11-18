import { beforeEach, describe, expect, it } from 'vitest';
import {
  MemoryJournalStore,
  nextSeq,
  replayJournal,
  type RunJournalEvent,
} from './runJournal';

const at = (minute: number) => new Date(Date.UTC(2026, 10, 18, 12, minute, 0)).toISOString();

function ev(seq: number, type: RunJournalEvent['type'], extra: Partial<RunJournalEvent> = {}): RunJournalEvent {
  return { run_id: 'r1', seq, at: at(seq), type, ...extra };
}

describe('run journal append and replay', () => {
  let store: MemoryJournalStore;

  beforeEach(() => { store = new MemoryJournalStore(); });

  it('counts only committed items as saved', async () => {
    await store.append(ev(1, 'run_started'));
    await store.append(ev(2, 'batch_reserved', { ids: ['a', 'b'] }));
    await store.append(ev(3, 'batch_retained', { ids: ['a', 'b'] }));
    await store.append(ev(4, 'batch_submitted', { ids: ['a', 'b'] }));
    const before = replayJournal(await store.read('r1'), { now: Date.parse(at(4)) });
    expect(before).toMatchObject({ saved: 0, status: 'running' });
    expect(before!.unresolved_ids).toEqual(['a', 'b']);

    await store.append(ev(5, 'batch_acknowledged', { ids: ['a', 'b'], detail: { saved: 2 } }));
    await store.append(ev(6, 'batch_committed', { ids: ['a', 'b'], detail: { saved: 2 } }));
    const after = replayJournal(await store.read('r1'), { now: Date.parse(at(6)) });
    expect(after).toMatchObject({ saved: 2, failed: 0, status: 'running' });
    expect(after!.committed_ids).toEqual(['a', 'b']);
    expect(after!.unresolved_ids).toEqual([]);
  });

  it('never reports a stop as stopped when the collector never acknowledged it', async () => {
    await store.append(ev(1, 'run_started'));
    await store.append(ev(2, 'stop_requested'));
    const unacked = replayJournal(await store.read('r1'), { now: Date.parse(at(2)) });
    expect(unacked!.status).toBe('stop_unacknowledged');

    await store.append(ev(3, 'stop_acknowledged'));
    const acked = replayJournal(await store.read('r1'), { now: Date.parse(at(3)) });
    expect(acked!.status).toBe('stopped');
  });

  it('reports a run with no terminal event and stale activity as lost, not running', async () => {
    await store.append(ev(1, 'run_started'));
    await store.append(ev(2, 'batch_committed', { ids: ['a'], detail: { saved: 1 } }));
    const stale = replayJournal(await store.read('r1'), {
      now: Date.parse(at(2)) + 16 * 60_000,
      staleAfterMs: 15 * 60_000,
    });
    expect(stale!.status).toBe('lost');
    expect(stale!.saved).toBe(1); // what was captured is still reported
  });

  it('keeps a terminal status even after the activity window passes', async () => {
    await store.append(ev(1, 'run_started'));
    await store.append(ev(2, 'batch_committed', { ids: ['a', 'b'], detail: { saved: 2 } }));
    await store.append(ev(3, 'run_finished', { detail: { status: 'partial', saved: 2, failed: 0 } }));
    const state = replayJournal(await store.read('r1'), { now: Date.parse(at(3)) + 86_400_000 });
    expect(state).toMatchObject({ status: 'partial', saved: 2, failed: 0 });
    expect(state!.divergence).toBeUndefined();
  });

  it('reports a terminal summary that disagrees with the events instead of trusting it', async () => {
    await store.append(ev(1, 'run_started'));
    await store.append(ev(2, 'batch_committed', { ids: ['a'], detail: { saved: 1 } }));
    await store.append(ev(3, 'run_finished', { detail: { status: 'partial', saved: 71, failed: 2 } }));
    const state = replayJournal(await store.read('r1'), { now: Date.parse(at(3)) });
    expect(state).toMatchObject({ status: 'partial', saved: 1, failed: 0 });
    expect(state!.divergence).toEqual({ saved: 1, failed: 0, claimed: { saved: 71, failed: 2 } });
  });

  it('is idempotent for a replayed append and refuses a conflicting one', async () => {
    const first = ev(1, 'batch_committed', { ids: ['a'], detail: { saved: 1 } });
    await store.append(first);
    await store.append({ ...first });
    const state = replayJournal(await store.read('r1'));
    expect(state!.saved).toBe(1);
    await expect(store.append(ev(1, 'batch_failed', { ids: ['a'] }))).rejects.toThrow(/different content/);
  });

  it('derives the next seq from the journal itself', async () => {
    await store.append(ev(1, 'run_started'));
    await store.append(ev(2, 'stop_requested'));
    expect(nextSeq(await store.read('r1'))).toBe(3);
  });

  it('separates committed from failed ids in one batch', async () => {
    await store.append(ev(1, 'run_started'));
    await store.append(ev(2, 'batch_committed', { ids: ['a'], detail: { saved: 1 } }));
    await store.append(ev(3, 'batch_failed', {
      ids: ['b'], detail: { failed: 1, cause_code: 'detail_navigation_unverified', retryable: true },
    }));
    const state = replayJournal(await store.read('r1'), { now: Date.parse(at(3)) });
    expect(state).toMatchObject({ saved: 1, failed: 1, unresolved_ids: [] });
    expect(state!.last_event!.detail).toMatchObject({ cause_code: 'detail_navigation_unverified' });
  });

  it('reports runs newest-activity first and can forget one', async () => {
    await store.append({ ...ev(1, 'run_started'), run_id: 'older', at: at(1) });
    await store.append({ ...ev(1, 'run_started'), run_id: 'newer', at: at(9) });
    expect(await store.runs()).toEqual(['newer', 'older']);
    await store.forget('newer');
    expect(await store.runs()).toEqual(['older']);
  });
});
