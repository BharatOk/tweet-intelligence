/**
 * IndexedDB outbox implementation for Tweet Intelligence.
 * Database: tweet_intelligence
 * Store: tweet_intelligence_outbox
 */

import { ApiClient } from './api';

export interface OutboxBatch {
  id: string;
  run_id: string;
  source: string;
  items: any[];
  created_at: string;
  attempts: number;
  last_error?: string;
  last_error_code?: string;
  blocked?: boolean;
  root_ids?: string[];
}

export const isPermanentRejection = (error?: {code?:string;retryable?:boolean}) =>
  error?.retryable === false && error.code !== 'HTTP_ERROR';

export const DB_NAME = 'tweet_intelligence';
export const STORE_NAME = 'tweet_intelligence_outbox';
export const DB_VERSION = 1;

export class OutboxQueue {
  onCommitted?: (batch: OutboxBatch, receipt: any) => Promise<void>;
  // Runtime-only ownership: a worker restart leaves the durable batch retryable.
  private delivering = new Set<string>();

  reserveDelivery(batchId: string): (() => void) | undefined {
    if (this.delivering.has(batchId)) return undefined;
    this.delivering.add(batchId);
    return () => { this.delivering.delete(batchId); };
  }

  private dbPromise: Promise<IDBDatabase> | null = null;
  private memoryStore: Map<string, OutboxBatch> = new Map();

  private isIndexedDBAvailable(): boolean {
    return typeof indexedDB !== 'undefined';
  }

  private async getDB(): Promise<IDBDatabase> {
    if (!this.isIndexedDBAvailable()) {
      throw new Error('IndexedDB is not available in current environment');
    }

    if (this.dbPromise) {
      return this.dbPromise;
    }

    this.dbPromise = new Promise<IDBDatabase>((resolve, reject) => {
      const req = indexedDB.open(DB_NAME, DB_VERSION);

      req.onupgradeneeded = (evt) => {
        const db = (evt.target as IDBOpenDBRequest).result;
        if (!db.objectStoreNames.contains(STORE_NAME)) {
          db.createObjectStore(STORE_NAME, { keyPath: 'id' });
        }
      };

      req.onsuccess = () => {
        const db = req.result;
        // A stale connection handle causes "The database connection is closing"
        // (InvalidStateError) on the next transaction (e.g. the ti_outbox_replay
        // alarm or X recovery's replayAll). Drop the cached handle so getDB()
        // transparently reopens on the next call.
        db.onclose = () => { this.dbPromise = null; };
        db.onversionchange = () => { db.close(); this.dbPromise = null; };
        resolve(db);
      };

      req.onerror = () => {
        this.dbPromise = null;
        reject(req.error);
      };
    });

    return this.dbPromise;
  }

  /** Discard a stale/closing connection handle so the next call reopens cleanly. */
  resetConnection(): void {
    this.dbPromise = null;
  }

  private async withDBRetry<T>(op: (db: IDBDatabase) => Promise<T>): Promise<T> {
    try {
      const db = await this.getDB();
      return await op(db);
    } catch (err: any) {
      if (err?.name === 'InvalidStateError' || /closing/i.test(String(err?.message || ''))) {
        this.resetConnection();
        const db = await this.getDB();
        return await op(db);
      }
      throw err;
    }
  }

  async add(
    payload: Omit<OutboxBatch, 'id' | 'created_at' | 'attempts'> & { id?: string }
  ): Promise<string> {
    const id = payload.id || `batch_${Date.now()}_${Math.random().toString(36).slice(2, 9)}`;
    const batch: OutboxBatch = {
      id,
      run_id: payload.run_id,
      source: payload.source,
      items: payload.items,
      created_at: new Date().toISOString(),
      attempts: 0,
      root_ids: payload.root_ids,
    };

    if (!this.isIndexedDBAvailable()) {
      this.memoryStore.set(id, batch);
      return id;
    }

    // Estimates are advisory: avoid a write that clearly cannot fit, while
    // the actual transaction remains authoritative for overhead/racing writes.
    const storage = typeof navigator !== 'undefined' ? navigator.storage : undefined;
    const estimate = await storage?.estimate?.().catch(() => undefined);
    if (Number.isFinite(estimate?.quota) && Number.isFinite(estimate?.usage) &&
        estimate!.quota! - estimate!.usage! < new TextEncoder().encode(JSON.stringify(batch)).byteLength) {
      throw new DOMException('Browser storage quota cannot fit this complete capture.', 'QuotaExceededError');
    }
    return this.withDBRetry((db) => new Promise<string>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readwrite');
      const store = tx.objectStore(STORE_NAME);
      const req = store.add(batch);

      tx.oncomplete = () => resolve(id);
      tx.onabort = () => reject(tx.error || new Error('Outbox write aborted'));
      req.onerror = () => reject(req.error);
    }));
  }

  async getAll(): Promise<OutboxBatch[]> {
    if (!this.isIndexedDBAvailable()) {
      return Array.from(this.memoryStore.values());
    }

    return this.withDBRetry((db) => new Promise<OutboxBatch[]>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readonly');
      const store = tx.objectStore(STORE_NAME);
      const req = store.getAll();

      req.onsuccess = () => resolve(req.result || []);
      req.onerror = () => reject(req.error);
    }));
  }

  async remove(batchId: string): Promise<void> {
    if (!this.isIndexedDBAvailable()) {
      this.memoryStore.delete(batchId);
      return;
    }

    return this.withDBRetry((db) => new Promise<void>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readwrite');
      const store = tx.objectStore(STORE_NAME);
      const req = store.delete(batchId);

      tx.oncomplete = () => resolve();
      tx.onabort = () => reject(tx.error || new Error('Outbox removal aborted'));
      req.onerror = () => reject(req.error);
    }));
  }

  async count(): Promise<number> {
    if (!this.isIndexedDBAvailable()) {
      return this.memoryStore.size;
    }

    return this.withDBRetry((db) => new Promise<number>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readonly');
      const store = tx.objectStore(STORE_NAME);
      const req = store.count();

      req.onsuccess = () => resolve(req.result || 0);
      req.onerror = () => reject(req.error);
    }));
  }

  private async persist(batch: OutboxBatch): Promise<void> {
    if (!this.isIndexedDBAvailable()) { this.memoryStore.set(batch.id, batch); return; }
    await this.withDBRetry((db) => new Promise<void>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readwrite');
      tx.objectStore(STORE_NAME).put(batch);
      tx.oncomplete = () => resolve();
      tx.onabort = tx.onerror = () => reject(tx.error || new Error('Outbox error state was not persisted'));
    }));
  }

  async markRejected(batchId: string, error?: {code?: string; message?: string; retryable?: boolean}): Promise<void> {
    const batch = (await this.getAll()).find(b => b.id === batchId);
    if (!batch) throw new Error('Rejected batch is absent from durable outbox');
    batch.last_error = error?.message || 'Core rejected this batch.';
    batch.last_error_code = error?.code;
    batch.blocked = isPermanentRejection(error);
    await this.persist(batch);
  }

  async replayBatch(
    batchId: string,
    client: ApiClient,
    force: boolean = false
  ): Promise<{ success: boolean; error?: string; deferred?: boolean }> {
    const release = this.reserveDelivery(batchId);
    if (!release) return {success:false,deferred:true};
    try {
      let batch: OutboxBatch | undefined;

      if (!this.isIndexedDBAvailable()) {
        batch = this.memoryStore.get(batchId);
      } else {
        batch = await this.withDBRetry((db) => new Promise<OutboxBatch | undefined>((resolve, reject) => {
          const tx = db.transaction(STORE_NAME, 'readonly');
          const store = tx.objectStore(STORE_NAME);
          const req = store.get(batchId);
          req.onsuccess = () => resolve(req.result);
          req.onerror = () => reject(req.error);
        }));
      }

      if (!batch) {
        return { success: false, error: `Batch ${batchId} not found in outbox` };
      }

      if (batch.blocked && !force) return {success:false,error:batch.last_error || 'Batch requires manual repair/retry.'};

      batch.attempts += 1;

      try {
        const res = await client.postBatches({
          run_id: batch.run_id,
          source: batch.source,
          items: batch.items,
          ...(force ? {manual_retry: true} : {}),
        });

        if (res.ok) {
          // Advance durable continuation before deleting an unknown-ACK delivery.
          await this.onCommitted?.(batch, res.data);
          await this.remove(batchId);
          return { success: true };
        } else {
          const errMsg = res.error?.message || 'Server rejected batch commit';
          batch.last_error = errMsg;
          batch.last_error_code = res.error?.code;
          batch.blocked = isPermanentRejection(res.error);
          await this.persist(batch);
          return { success: false, error: errMsg };
        }
      } catch (err: any) {
        const errMsg = err?.message || 'Network exception replaying batch';
        batch.last_error = errMsg;
        batch.blocked = false;
        await this.persist(batch);
        return { success: false, error: errMsg };
      }
    } finally { release(); }
  }

  async replayAll(client: ApiClient, force: boolean = false): Promise<{ replayed: number; failed: number; deferred?: number }> {
    const batches = await this.getAll();
    let replayed = 0;
    let failed = 0;
    let deferred = 0;

    for (const b of batches) {
      const result = await this.replayBatch(b.id, client, force);
      if (result.deferred) {
        deferred++;
      } else if (result.success) {
        replayed++;
      } else {
        failed++;
      }
    }

    return { replayed, failed, ...(deferred ? {deferred} : {}) };
  }
}

export const defaultOutbox = new OutboxQueue();
