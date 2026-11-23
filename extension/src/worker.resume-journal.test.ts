/**
 * OF-106/OF-121 - journal-resume MERGE (Area B, high-risk open loop).
 *
 * ADVERSARIAL SELF-REVIEW (counsel substitute; quota unavailable).
 * Challenge - re-scrape risk: a straight journal swap drops the navigation seed
 *   and re-scrapes the prefix (D-020/D-022). MERGE keeps captured_root_ids /
 *   after_tweet_id from storage and unions journal committed_ids into the skip
 *   set (seen_tweet_ids); content also seeds knownCheckpointIds from Core, so
 *   there is a second guard. Journal-only builds a fresh cursor with committed
 *   ids in seen. Residual: JournalWriter swallows write failures, so an
 *   incomplete journal could still miss a committed id - low, double-guarded.
 * Challenge - stale merge: if the journal is BEHIND the checkpoint (lost commit
 *   events, since JournalWriter swallows write failures), blindly taking the
 *   journal count would UNDERCOUNT committed progress. We take the higher of
 *   journal / Core-checkpoint saved_count, so the dangerous direction (losing
 *   saved work) can never happen; when the journal is AHEAD - the stale-checkpoint
 *   case this fix targets - its higher count wins. The gap is surfaced to D-104
 *   rather than silently resolved (tests d/e).
 * Challenge - error-channel flooding: cacheEmergencyError overwrites one key,
 *   fires only on a real fact divergence, at most once per resume; no
 *   accumulation. Residue: it can clobber an unrelated emergency error -
 *   accepted, a resume divergence is high severity.
 * Challenge - interaction with the recent X source-selection fix (8ebe7c1):
 *   that changed content seeding (content/x.ts), not worker resume. No overlap.
 * Challenge - D-097 liveness: replay is wrapped in withTimeout(8s); a hung
 *   IndexedDB read falls back to storage, so resume cannot wedge.
 * Challenge - D-103 no-missed-items: failed ids go to retry_item_ids (removed
 *   from knownCheckpointIds -> re-scraped); committed ids go to seen (skipped,
 *   already saved). No item is silently dropped.
 *
 * SELF-REVIEW CONFIDENCE: 9/10. Held from 10 by the stale-journal undercount
 * trade-off above and the absence of a live browser run (main owns that).
 */

import { afterEach, describe, expect, it, vi } from 'vitest';
import {
  getCachedEmergencyError,
  loadResumeWithJournal,
  mergeResumeFacts,
  xRunJournal,
} from './worker';
import type { RunJournalState } from './runJournal';

const state = (runId: string, overrides: Partial<RunJournalState> = {}): RunJournalState => ({
  run_id: runId,
  status: 'running',
  saved: 0,
  failed: 0,
  committed_ids: [],
  failed_ids: [],
  unresolved_ids: [],
  events: 0,
  ...overrides,
});

const checkpoint = (runId: string) => ({
  run_id: runId,
  captured_root_ids: ['101', '102'],
  seen_tweet_ids: ['101', '102'],
  after_tweet_id: '102',
  saved_count: 3,
  window_id: 900,
  tab_id: 42,
  detail_tab_id: 91,
  scroll_y: 1730,
  last_item_id: '102',
  browser_session_id: 'live-session',
  continued_from_run_id: 'previous-run',
  build_mode: true,
});

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe('journal-resume merge (OF-106/OF-121)', () => {
  it('(a) journal + storage keeps the navigation seed AND the journal committed/saved/failed facts', () => {
    const runId = 'resume-merge-a';
    const base = checkpoint(runId);
    const merged = mergeResumeFacts(runId, base, state(runId, {
      saved: 3,
      failed: 1,
      committed_ids: ['101', '102', '103'],
      failed_ids: ['104'],
      events: 4,
    }));

    expect(merged.source).toBe('journal+storage');
    expect(merged.checkpoint).toMatchObject({
      run_id: runId,
      window_id: 900, tab_id: 42, detail_tab_id: 91, scroll_y: 1730,
      last_item_id: '102', browser_session_id: 'live-session',
      continued_from_run_id: 'previous-run', build_mode: true,
      // cursor is NEVER advanced by the journal - that is the navigation seed.
      captured_root_ids: ['101', '102'], after_tweet_id: '102',
      saved_count: 3,
    });
    // committed ids become the skip set; failed ids become retry ids.
    expect(merged.checkpoint!.seen_tweet_ids).toEqual(['101', '102', '103']);
    expect(merged.checkpoint!.retry_item_ids).toEqual(['104']);
    expect(merged.divergence).toBeUndefined();
    // the storage object is never mutated in place.
    expect(base.seen_tweet_ids).toEqual(['101', '102']);
    expect((base as any).retry_item_ids).toBeUndefined();
  });

  it('(b) journal only resumes from the journal committed cursor, count and retry ids', () => {
    const runId = 'resume-merge-b';
    const merged = mergeResumeFacts(runId, undefined, state(runId, {
      saved: 4, failed: 2,
      committed_ids: ['201', '202', '203', '204'],
      failed_ids: ['205', '206'],
      events: 6,
    }));

    expect(merged.source).toBe('journal');
    expect(merged.checkpoint).toMatchObject({
      run_id: runId,
      saved_count: 4,
      seen_tweet_ids: ['201', '202', '203', '204'],
      retry_item_ids: ['205', '206'],
    });
    // a journal-only seed must still be a valid checkpoint (fresh navigation).
    expect(merged.checkpoint!.captured_root_ids).toEqual([]);
    expect(merged.checkpoint!.after_tweet_id).toBe('');
    expect(merged.divergence).toBeUndefined();
  });

  it('(c) storage only - and an empty journal - fall back unchanged (no regression)', () => {
    const runId = 'resume-merge-c';
    const base = checkpoint(runId);

    const absent = mergeResumeFacts(runId, base, undefined);
    expect(absent.source).toBe('storage');
    expect(absent.checkpoint).toBe(base);
    expect(absent.divergence).toBeUndefined();

    // A journal holding only run_started has no committed/saved/failed facts.
    const noFacts = mergeResumeFacts(runId, base, state(runId, { events: 1 }));
    expect(noFacts.source).toBe('storage');
    expect(noFacts.checkpoint).toBe(base);
    expect(noFacts.divergence).toBeUndefined();

    expect(mergeResumeFacts(runId, undefined, undefined).source).toBe('none');
  });

  it('(d) a saved/committed disagreement is surfaced to the D-104 error channel', async () => {
    const runId = 'resume-merge-d';
    const stored: Record<string, any> = {};
    vi.stubGlobal('chrome', {
      storage: { local: {
        get: vi.fn(async (keys: any) => {
          const list = typeof keys === 'string' ? [keys] : keys;
          return Object.fromEntries(list.map((key: string) => [key, stored[key]]));
        }),
        set: vi.fn(async (value: Record<string, any>) => { Object.assign(stored, value); }),
        remove: vi.fn(async (keys: any) => { for (const k of (Array.isArray(keys) ? keys : [keys])) delete stored[k]; }),
      } },
    });

    const base = { ...checkpoint(runId), saved_count: 2 }; // Core said 2
    const divergent = state(runId, {
      saved: 9,                 // journal says 9
      committed_ids: ['101'],   // '102' is a checkpoint-only committed root
      events: 3,
    });

    const merged = await loadResumeWithJournal(runId, base, async () => divergent);
    expect(merged.divergence).toEqual({
      saved: { journal: 9, checkpoint: 2 },
      committed: { checkpoint_only: ['102'] },
    });
    const reported = await getCachedEmergencyError();
    expect(reported).toMatchObject({
      source: 'worker',
      message: expect.stringContaining(runId),
    });
    expect(reported!.message).toContain('"saved"');
    expect(reported!.message).toContain('"committed"');
  });

  it('(e) an incomplete journal never undercuts the higher committed count', () => {
    const runId = 'resume-merge-e';
    const base = { ...checkpoint(runId), saved_count: 9 };
    const behind = state(runId, { saved: 7, committed_ids: ['101'], events: 3 });

    const merged = mergeResumeFacts(runId, base, behind);
    expect(merged.checkpoint!.saved_count).toBe(9); // no lost progress
    expect(merged.divergence).toMatchObject({ saved: { journal: 7, checkpoint: 9 } });
  });

  it('integration: replay from the durable journal merges into a storage checkpoint', async () => {
    const runId = 'resume-merge-integration';
    vi.stubGlobal('chrome', {
      storage: { local: { get: vi.fn(async () => ({})), set: vi.fn(async () => {}), remove: vi.fn(async () => {}) } },
    });
    await xRunJournal.append(runId, 'run_started');
    await xRunJournal.append(runId, 'batch_committed', { ids: ['401', '402'], detail: { saved: 2 } });
    await xRunJournal.append(runId, 'batch_failed', { ids: ['403'], detail: { failed: 1, cause_code: 'X', retryable: true } });

    const base = {
      run_id: runId, captured_root_ids: ['401'], seen_tweet_ids: ['401'],
      after_tweet_id: '401', saved_count: 2, window_id: 900, tab_id: 42, scroll_y: 55,
    };
    const merged = await loadResumeWithJournal(runId, base);

    expect(merged.source).toBe('journal+storage');
    expect(merged.checkpoint).toMatchObject({
      saved_count: 2, window_id: 900, tab_id: 42, scroll_y: 55, after_tweet_id: '401',
    });
    expect(merged.checkpoint!.seen_tweet_ids).toEqual(['401', '402']);
    expect(merged.checkpoint!.retry_item_ids).toEqual(['403']);
    expect(merged.divergence).toBeUndefined();
  });
});
