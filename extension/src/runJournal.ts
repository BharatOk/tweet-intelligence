/**
 * One durable, append-only journal per collection run.
 *
 * Pattern 1's prerequisite (docs/TRANSFORMATION-MAP.md, Area A.1): a run's progress
 * currently lives in four places - the `x_resume_<run>` checkpoint object, the
 * IndexedDB outbox, Core's run row and the content script's DOM state - and the
 * worker keeps them agreeing by hand. Every ledger entry in that cluster is a
 * divergence between two of them (OF-040, OF-106, OF-121, OF-104, OF-105, OF-066).
 *
 * This file adds the journal and nothing else: no caller is wired to it yet, so the
 * live capture write path is untouched. The point is to have the event vocabulary
 * and the replay rules in place before anything depends on them, so the later
 * migration moves the worker onto a surface that already behaves correctly.
 *
 * Rules this module enforces, each traceable to a failure:
 * - `saved` means committed (OF-040): queued or submitted items are never counted.
 * - A stop is `stopped` only when the collector acknowledged it; a request without
 *   an acknowledgement is `stop_unacknowledged`, never `stopped` (Pattern 3).
 * - A run with no terminal event and no recent activity is `lost`, not `running`
 *   (OF-105: a dead worker cannot continue, so it must not look alive).
 * - Appending the same `seq` twice is idempotent only when the payload matches, so a
 *   worker restart that replays an append cannot double-count (OF-106).
 */

export type JournalEventType =
  | 'run_started'
  | 'batch_reserved'
  | 'batch_retained'
  | 'batch_submitted'
  | 'batch_acknowledged'
  | 'batch_committed'
  | 'batch_failed'
  | 'stop_requested'
  | 'stop_acknowledged'
  | 'run_finished'
  | 'run_lost';

export type RunJournalEvent = {
  run_id: string;
  /** Monotonic per run. Unique per (run_id, seq). */
  seq: number;
  /** ISO timestamp. */
  at: string;
  type: JournalEventType;
  /** The items this event covers. Present on every batch event. */
  ids?: string[];
  /** Typed outcome detail: cause_code, retryable, saved/failed counts, terminal status. */
  detail?: Record<string, unknown>;
};

export type RunStatus =
  | 'running'
  | 'stopping'
  | 'stopped'
  | 'stop_unacknowledged'
  | 'completed'
  | 'partial'
  | 'failed'
  | 'lost';

export type RunJournalState = {
  run_id: string;
  status: RunStatus;
  /** Committed items only. Never queued, retained or submitted ones. */
  saved: number;
  failed: number;
  committed_ids: string[];
  failed_ids: string[];
  /** Ids the journal has seen but not resolved, in first-seen order. */
  unresolved_ids: string[];
  /**
   * Set when a terminal event's summary counts disagree with the events themselves.
   * The journal never prefers the summary: it reports the difference instead, because
   * "Core's row says X, the record says Y" is the failure class this file exists for.
   */
  divergence?: { saved: number; failed: number; claimed: { saved?: number; failed?: number } };
  last_event?: RunJournalEvent;
  events: number;
};

/** Storage the journal needs. The IndexedDB implementation and a memory one below. */
export interface JournalStore {
  /** Appends, rejecting a duplicate seq whose payload differs. Returns the stored event. */
  append(event: RunJournalEvent): Promise<RunJournalEvent>;
  /** All events for a run, ascending by seq. */
  read(run_id: string): Promise<RunJournalEvent[]>;
  /** Runs the store knows about, newest activity first. */
  runs(): Promise<string[]>;
  /** Drops one run's journal. Only for a run the operator has explicitly retired. */
  forget(run_id: string): Promise<void>;
}

export const JOURNAL_DB_NAME = 'tweet_intelligence_journal';
export const JOURNAL_STORE_NAME = 'run_events';
export const JOURNAL_DB_VERSION = 1;

const SAME_EVENT = (a: RunJournalEvent, b: RunJournalEvent) =>
  JSON.stringify(a) === JSON.stringify(b);

export class MemoryJournalStore implements JournalStore {
  private byRun = new Map<string, RunJournalEvent[]>();

  async append(event: RunJournalEvent): Promise<RunJournalEvent> {
    const list = this.byRun.get(event.run_id) || [];
    const existing = list.find(e => e.seq === event.seq);
    if (existing) {
      if (!SAME_EVENT(existing, event)) {
        throw new Error(`Journal seq ${event.seq} for run ${event.run_id} already exists with different content.`);
      }
      return existing;
    }
    list.push({ ...event, ids: event.ids ? [...event.ids] : undefined });
    list.sort((a, b) => a.seq - b.seq);
    this.byRun.set(event.run_id, list);
    return event;
  }

  async read(run_id: string): Promise<RunJournalEvent[]> {
    return (this.byRun.get(run_id) || []).map(e => ({ ...e }));
  }

  async runs(): Promise<string[]> {
    const out: string[] = [];
    for (const [runId, list] of this.byRun) {
      if (list.length) out.push(runId);
    }
    return out.sort((a, b) => lastAt(this.byRun.get(b)!) - lastAt(this.byRun.get(a)!));
  }

  async forget(run_id: string): Promise<void> {
    this.byRun.delete(run_id);
  }
}

function lastAt(events: RunJournalEvent[]): number {
  const last = events[events.length - 1];
  return last ? Date.parse(last.at) || 0 : 0;
}

/** Thin IndexedDB store: its own database, so the outbox schema is untouched. */
export class IndexedDbJournalStore implements JournalStore {
  private dbPromise: Promise<IDBDatabase> | null = null;

  private getDB(): Promise<IDBDatabase> {
    if (this.dbPromise) return this.dbPromise;
    this.dbPromise = new Promise<IDBDatabase>((resolve, reject) => {
      const req = indexedDB.open(JOURNAL_DB_NAME, JOURNAL_DB_VERSION);
      req.onupgradeneeded = (evt) => {
        const db = (evt.target as IDBOpenDBRequest).result;
        if (!db.objectStoreNames.contains(JOURNAL_STORE_NAME)) {
          const store = db.createObjectStore(JOURNAL_STORE_NAME, { keyPath: 'key' });
          store.createIndex('run_id', 'run_id', { unique: false });
        }
      };
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => { this.dbPromise = null; reject(req.error); };
    });
    return this.dbPromise;
  }

  private static key(event: RunJournalEvent): string {
    return `${event.run_id}:${String(event.seq).padStart(12, '0')}`;
  }

  async append(event: RunJournalEvent): Promise<RunJournalEvent> {
    const db = await this.getDB();
    return new Promise<RunJournalEvent>((resolve, reject) => {
      const tx = db.transaction(JOURNAL_STORE_NAME, 'readwrite');
      const store = tx.objectStore(JOURNAL_STORE_NAME);
      const key = IndexedDbJournalStore.key(event);
      const get = store.get(key);
      let outcome: RunJournalEvent = event;
      get.onsuccess = () => {
        const existing = get.result?.event as RunJournalEvent | undefined;
        if (existing) {
          if (!SAME_EVENT(existing, event)) {
            tx.abort();
            reject(new Error(`Journal seq ${event.seq} for run ${event.run_id} already exists with different content.`));
            return;
          }
          outcome = existing;
          return;
        }
        store.put({ key, run_id: event.run_id, seq: event.seq, at: event.at, type: event.type, ids: event.ids, detail: event.detail, event });
      };
      tx.oncomplete = () => resolve(outcome);
      tx.onabort = () => reject(tx.error || new Error('Journal append aborted.'));
      tx.onerror = () => reject(tx.error || new Error('Journal append failed.'));
    });
  }

  async read(run_id: string): Promise<RunJournalEvent[]> {
    const db = await this.getDB();
    return new Promise<RunJournalEvent[]>((resolve, reject) => {
      const tx = db.transaction(JOURNAL_STORE_NAME, 'readonly');
      const index = tx.objectStore(JOURNAL_STORE_NAME).index('run_id');
      const req = index.getAll(IDBKeyRange.only(run_id));
      req.onsuccess = () => {
        const events = (req.result || []).map((r: any) => r.event as RunJournalEvent);
        resolve(events.sort((a, b) => a.seq - b.seq));
      };
      req.onerror = () => reject(req.error);
    });
  }

  async runs(): Promise<string[]> {
    const db = await this.getDB();
    return new Promise<string[]>((resolve, reject) => {
      const tx = db.transaction(JOURNAL_STORE_NAME, 'readonly');
      const req = tx.objectStore(JOURNAL_STORE_NAME).getAll();
      req.onsuccess = () => {
        const rows = (req.result || []) as any[];
        const newest = new Map<string, number>();
        for (const row of rows) {
          const at = Date.parse(row.at) || 0;
          if (!newest.has(row.run_id) || newest.get(row.run_id)! < at) newest.set(row.run_id, at);
        }
        resolve(Array.from(newest.entries()).sort((a, b) => b[1] - a[1]).map(([id]) => id));
      };
      req.onerror = () => reject(req.error);
    });
  }

  async forget(run_id: string): Promise<void> {
    const db = await this.getDB();
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction(JOURNAL_STORE_NAME, 'readwrite');
      const index = tx.objectStore(JOURNAL_STORE_NAME).index('run_id');
      const req = index.openKeyCursor(IDBKeyRange.only(run_id));
      req.onsuccess = () => {
        const cursor = req.result;
        if (!cursor) return;
        tx.objectStore(JOURNAL_STORE_NAME).delete(cursor.primaryKey);
        cursor.continue();
      };
      tx.oncomplete = () => resolve();
      tx.onabort = tx.onerror = () => reject(tx.error || new Error('Journal forget failed.'));
    });
  }
}

/** IndexedDB when the browser offers it, memory otherwise (tests, first boot). */
export function openJournalStore(): JournalStore {
  return typeof indexedDB !== 'undefined' ? new IndexedDbJournalStore() : new MemoryJournalStore();
}

export type ReplayOptions = {
  /** A running run with no event newer than this is reported lost, never running. */
  staleAfterMs?: number;
  /** Injectable clock for tests. */
  now?: number;
};

/**
 * Derives a run's state from its journal alone. This is the whole point of the
 * journal: nothing here reads a checkpoint object, the outbox or Core's row.
 */
export function replayJournal(events: RunJournalEvent[], options: ReplayOptions = {}): RunJournalState | undefined {
  if (!events.length) return undefined;
  const ordered = [...events].sort((a, b) => a.seq - b.seq);
  const run_id = ordered[0].run_id;
  let saved = 0;
  let failed = 0;
  const committed = new Set<string>();
  const failedIds = new Set<string>();
  const seen: string[] = [];
  const note = (ids?: string[]) => {
    for (const id of ids || []) if (!seen.includes(id)) seen.push(id);
  };
  let stopRequested = false;
  let stopAcknowledged = false;
  let terminal: { status: RunStatus } | undefined;
  let summary: { saved?: number; failed?: number } | undefined;

  for (const event of ordered) {
    note(event.ids);
    switch (event.type) {
      case 'batch_committed': {
        const count = Number(event.detail?.saved);
        saved += Number.isFinite(count) ? count : (event.ids?.length || 0);
        for (const id of event.ids || []) committed.add(id);
        break;
      }
      case 'batch_failed': {
        const count = Number(event.detail?.failed);
        failed += Number.isFinite(count) ? count : (event.ids?.length || 0);
        for (const id of event.ids || []) failedIds.add(id);
        break;
      }
      case 'stop_requested': stopRequested = true; break;
      case 'stop_acknowledged': stopAcknowledged = true; break;
      case 'run_lost': terminal = { status: 'lost' }; break;
      case 'run_finished': {
        const status = String(event.detail?.status || 'completed') as RunStatus;
        terminal = { status: ['completed', 'partial', 'failed'].includes(status) ? status : 'partial' };
        const claimedSaved = event.detail?.saved;
        const claimedFailed = event.detail?.failed;
        summary = {
          saved: typeof claimedSaved === 'number' ? claimedSaved : undefined,
          failed: typeof claimedFailed === 'number' ? claimedFailed : undefined,
        };
        break;
      }
      default: break;
    }
  }

  let status: RunStatus;
  if (terminal) status = terminal.status;
  else if (stopAcknowledged) status = 'stopped';
  else if (stopRequested) status = 'stop_unacknowledged';
  else status = 'running';

  if (status === 'running' || status === 'stopping') {
    const lastAtMs = Date.parse(ordered[ordered.length - 1].at) || 0;
    const now = options.now ?? Date.now();
    const staleAfter = options.staleAfterMs ?? 15 * 60_000;
    if (lastAtMs && now - lastAtMs > staleAfter) status = 'lost';
  }

  const unresolved = seen.filter(id => !committed.has(id) && !failedIds.has(id));
  const divergence = summary && (
    (summary.saved !== undefined && summary.saved !== saved) ||
    (summary.failed !== undefined && summary.failed !== failed)
  ) ? { saved, failed, claimed: summary } : undefined;
  return {
    run_id,
    status,
    saved,
    failed,
    committed_ids: Array.from(committed),
    failed_ids: Array.from(failedIds),
    unresolved_ids: unresolved,
    divergence,
    last_event: ordered[ordered.length - 1],
    events: ordered.length,
  };
}

/** Next seq for a run: the journal, not a counter in another surface, owns it. */
export function nextSeq(events: RunJournalEvent[]): number {
  return events.reduce((max, event) => Math.max(max, event.seq), 0) + 1;
}

/**
 * The only writer a caller should use. It owns the seq (nothing outside the
 * journal keeps a counter), serialises appends per run so two concurrent
 * callers cannot pick the same seq, and never throws: the journal is a record
 * of the capture, so a journal failure must never fail the capture itself.
 */
export class JournalWriter {
  private queues = new Map<string, Promise<unknown>>();
  private seqs = new Map<string, number>();

  constructor(private store: JournalStore) {}

  async append(
    run_id: string,
    type: JournalEventType,
    extra: { ids?: string[]; detail?: Record<string, unknown> } = {},
  ): Promise<RunJournalEvent | undefined> {
    const prior = this.queues.get(run_id) || Promise.resolve();
    const run = prior.then(async () => {
      try {
        let seq = this.seqs.get(run_id);
        if (seq == null) {
          seq = nextSeq(await this.store.read(run_id));
          this.seqs.set(run_id, seq);
        }
        const event: RunJournalEvent = {
          run_id,
          seq,
          at: new Date().toISOString(),
          type,
          ...(extra.ids ? { ids: [...extra.ids] } : {}),
          ...(extra.detail ? { detail: { ...extra.detail } } : {}),
        };
        // Advance even when the write is refused, so one conflicting seq cannot
        // wedge the run's journal; a gap is harmless because replay sorts by seq.
        this.seqs.set(run_id, seq + 1);
        await this.store.append(event);
        return event;
      } catch {
        return undefined;
      }
    });
    this.queues.set(run_id, run.then(() => undefined, () => undefined));
    return run;
  }

  read(run_id: string): Promise<RunJournalEvent[]> {
    return this.store.read(run_id);
  }

  runs(): Promise<string[]> {
    return this.store.runs();
  }

  replay(run_id: string, options: ReplayOptions = {}): Promise<RunJournalState | undefined> {
    return this.read(run_id).then(events => replayJournal(events, options));
  }

  forget(run_id: string): Promise<void> {
    this.seqs.delete(run_id);
    return this.store.forget(run_id);
  }
}
