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
}

export const DB_NAME = 'tweet_intelligence';
export const STORE_NAME = 'tweet_intelligence_outbox';
export const DB_VERSION = 1;

export class OutboxQueue {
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
        resolve(req.result);
      };

      req.onerror = () => {
        this.dbPromise = null;
        reject(req.error);
      };
    });

    return this.dbPromise;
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
    };

    if (!this.isIndexedDBAvailable()) {
      this.memoryStore.set(id, batch);
      return id;
    }

    const db = await this.getDB();
    return new Promise<string>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readwrite');
      const store = tx.objectStore(STORE_NAME);
      const req = store.add(batch);

      tx.oncomplete = () => resolve(id);
      tx.onabort = () => reject(tx.error || new Error('Outbox write aborted'));
      req.onerror = () => reject(req.error);
    });
  }

  async getAll(): Promise<OutboxBatch[]> {
    if (!this.isIndexedDBAvailable()) {
      return Array.from(this.memoryStore.values());
    }

    const db = await this.getDB();
    return new Promise<OutboxBatch[]>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readonly');
      const store = tx.objectStore(STORE_NAME);
      const req = store.getAll();

      req.onsuccess = () => resolve(req.result || []);
      req.onerror = () => reject(req.error);
    });
  }

  async remove(batchId: string): Promise<void> {
    if (!this.isIndexedDBAvailable()) {
      this.memoryStore.delete(batchId);
      return;
    }

    const db = await this.getDB();
    return new Promise<void>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readwrite');
      const store = tx.objectStore(STORE_NAME);
      const req = store.delete(batchId);

      tx.oncomplete = () => resolve();
      tx.onabort = () => reject(tx.error || new Error('Outbox removal aborted'));
      req.onerror = () => reject(req.error);
    });
  }

  async count(): Promise<number> {
    if (!this.isIndexedDBAvailable()) {
      return this.memoryStore.size;
    }

    const db = await this.getDB();
    return new Promise<number>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readonly');
      const store = tx.objectStore(STORE_NAME);
      const req = store.count();

      req.onsuccess = () => resolve(req.result || 0);
      req.onerror = () => reject(req.error);
    });
  }

  async replayBatch(
    batchId: string,
    client: ApiClient
  ): Promise<{ success: boolean; error?: string }> {
    let batch: OutboxBatch | undefined;

    if (!this.isIndexedDBAvailable()) {
      batch = this.memoryStore.get(batchId);
    } else {
      const db = await this.getDB();
      batch = await new Promise<OutboxBatch | undefined>((resolve, reject) => {
        const tx = db.transaction(STORE_NAME, 'readonly');
        const store = tx.objectStore(STORE_NAME);
        const req = store.get(batchId);
        req.onsuccess = () => resolve(req.result);
        req.onerror = () => reject(req.error);
      });
    }

    if (!batch) {
      return { success: false, error: `Batch ${batchId} not found in outbox` };
    }

    batch.attempts += 1;

    try {
      const res = await client.postBatches({
        run_id: batch.run_id,
        source: batch.source,
        items: batch.items,
      });

      if (res.ok) {
        await this.remove(batchId);
        return { success: true };
      } else {
        const errMsg = res.error?.message || 'Server rejected batch commit';
        batch.last_error = errMsg;
        if (!this.isIndexedDBAvailable()) {
          this.memoryStore.set(batchId, batch);
        } else {
          const db = await this.getDB();
          await new Promise<void>((resolve, reject) => {
            const tx = db.transaction(STORE_NAME, 'readwrite');
            const store = tx.objectStore(STORE_NAME);
            const req = store.put(batch!);
            tx.oncomplete = () => resolve();
      tx.onabort = () => reject(tx.error || new Error('Outbox removal aborted'));
            req.onerror = () => reject(req.error);
          });
        }
        return { success: false, error: errMsg };
      }
    } catch (err: any) {
      const errMsg = err?.message || 'Network exception replaying batch';
      batch.last_error = errMsg;
      return { success: false, error: errMsg };
    }
  }

  async replayAll(client: ApiClient): Promise<{ replayed: number; failed: number }> {
    const batches = await this.getAll();
    let replayed = 0;
    let failed = 0;

    for (const b of batches) {
      const result = await this.replayBatch(b.id, client);
      if (result.success) {
        replayed++;
      } else {
        failed++;
      }
    }

    return { replayed, failed };
  }
}

export const defaultOutbox = new OutboxQueue();
