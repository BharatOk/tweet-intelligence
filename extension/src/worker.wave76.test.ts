import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { handleMessage, runScheduledXCheck } from './worker';
import { defaultApiClient } from './api';

type MockTab = {
  id: number;
  windowId: number;
  url: string;
  pendingUrl?: string;
  status: 'loading' | 'complete';
  active?: boolean;
};

describe('Mega-Wave 76 scheduled X tab-attach order & bounded target_closed recovery', () => {
  let api: any;
  let tabsState: Map<number, MockTab>;
  let storageState: Record<string, any>;
  let detachListeners: Set<(source: { tabId?: number }, reason?: string) => void>;
  let tabUpdatedListeners: Set<(tabId: number, changeInfo: any, tab?: any) => void>;
  let finishSpy: any;
  let nextTabId: number;

  function emitDetach(tabId: number, reason: string) {
    for (const listener of [...detachListeners]) {
      listener({ tabId }, reason);
    }
  }

  beforeEach(() => {
    tabsState = new Map<number, MockTab>();
    storageState = {};
    detachListeners = new Set();
    tabUpdatedListeners = new Set();
    nextTabId = 42;

    api = {
      windows: {
        getLastFocused: vi.fn().mockResolvedValue({ id: 900, type: 'normal' }),
        create: vi.fn().mockResolvedValue({
          id: 901,
          type: 'normal',
          focused: true,
          tabs: [{ id: 43, windowId: 901, url: 'chrome://newtab/' }],
        }),
        remove: vi.fn().mockResolvedValue(undefined),
      },
      tabs: {
        create: vi.fn(async (opts: { url?: string; windowId?: number; active?: boolean }) => {
          const id = nextTabId++;
          const tab: MockTab = {
            id,
            windowId: opts.windowId ?? 900,
            url: opts.url || 'https://x.com/notifications',
            status: 'complete',
            active: opts.active ?? false,
          };
          tabsState.set(id, tab);
          return tab;
        }),
        get: vi.fn(async (id: number) => {
          const tab = tabsState.get(id);
          if (!tab) throw new Error(`No tab with id: ${id}`);
          return { ...tab };
        }),
        update: vi.fn(async (id: number, props: { url?: string }) => {
          const existing = tabsState.get(id) || { id, windowId: 900, url: '', status: 'complete' as const };
          const updated: MockTab = {
            ...existing,
            url: props.url ?? existing.url,
            pendingUrl: props.url ?? existing.pendingUrl,
            status: 'complete',
          };
          tabsState.set(id, updated);
          for (const listener of [...tabUpdatedListeners]) {
            listener(id, { url: updated.url, status: 'complete' }, updated);
          }
          return updated;
        }),
        reload: vi.fn().mockResolvedValue(undefined),
        remove: vi.fn(async (id: number) => {
          tabsState.delete(id);
        }),
        sendMessage: vi.fn(async (_id: number, message: any) => (
          message.type === 'START_X_COLLECTION'
            ? { ok: true, totalSaved: 1, totalTimelineItems: 1 }
            : { ok: true, data: { stopped: true, paused: message?.payload?.paused } }
        )),
        onUpdated: {
          addListener: vi.fn((fn: any) => { tabUpdatedListeners.add(fn); }),
          removeListener: vi.fn((fn: any) => { tabUpdatedListeners.delete(fn); }),
        },
        onRemoved: {
          addListener: vi.fn(),
          removeListener: vi.fn(),
        },
      },
      debugger: {
        attach: vi.fn().mockResolvedValue(undefined),
        sendCommand: vi.fn().mockResolvedValue(undefined),
        detach: vi.fn().mockResolvedValue(undefined),
        onDetach: {
          addListener: vi.fn((fn: any) => { detachListeners.add(fn); }),
          removeListener: vi.fn((fn: any) => { detachListeners.delete(fn); }),
        },
      },
      storage: {
        local: {
          get: vi.fn(async (keys: any) => {
            if (typeof keys === 'string') return { [keys]: storageState[keys] };
            if (Array.isArray(keys)) return Object.fromEntries(keys.map((k: string) => [k, storageState[k]]));
            return { ...storageState };
          }),
          set: vi.fn(async (values: Record<string, any>) => {
            Object.assign(storageState, values);
          }),
          remove: vi.fn(async (keys: string | string[]) => {
            for (const k of Array.isArray(keys) ? keys : [keys]) delete storageState[k];
          }),
        },
      },
    };

    vi.stubGlobal('chrome', api);
    vi.spyOn(defaultApiClient, 'getHealth').mockResolvedValue({ ok: true, data: { ready: true } } as any);
    vi.spyOn(defaultApiClient, 'getStatus').mockResolvedValue({
      ok: true,
      data: {
        core_available: true,
        storage_state: 'ok',
        disk_space: { ingestion_paused: false, status: 'ok' },
        schedule: { next_due_time: new Date(Date.now() - 60_000).toISOString() },
        accounts: { is_matched: true, expected_x_handle: '@OverTimeBharat' },
      },
    } as any);
    vi.spyOn(defaultApiClient, 'getXCapturedIds').mockResolvedValue({ ok: true, data: { ids: [], total: 0 } } as any);
    vi.spyOn(defaultApiClient, 'getXCheckpoints').mockResolvedValue({ ok: true, data: { checkpoints: [], total: 0 } } as any);
    vi.spyOn(defaultApiClient, 'getSettings').mockResolvedValue({
      ok: true,
      data: { x: { expected_account: '@OverTimeBharat', max_posts_per_run: 220 } },
    } as any);
    vi.spyOn(defaultApiClient, 'reportXCaptureError').mockResolvedValue({ ok: true, data: {} } as any);
    vi.spyOn(defaultApiClient, 'pauseRun').mockResolvedValue({ ok: true, data: { status: 'paused' } } as any);
    finishSpy = vi.spyOn(defaultApiClient, 'finishXRun').mockResolvedValue({ ok: true, data: { status: 'success' } } as any);
  });

  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  it('P1-1: navigates a fresh blank scheduled window tab to https://x.com/notifications BEFORE focus.enable(tabId)', async () => {
    const callOrder: string[] = [];
    api.windows.getLastFocused.mockRejectedValue(new Error('No last-focused window'));
    api.windows.create.mockImplementation(async () => {
      const blankTab: MockTab = { id: 43, windowId: 901, url: 'chrome://newtab/', status: 'complete' };
      tabsState.set(43, blankTab);
      return { id: 901, type: 'normal', focused: true, tabs: [{ ...blankTab }] };
    });
    const origUpdate = api.tabs.update;
    api.tabs.update = vi.fn(async (id: number, props: { url?: string }) => {
      callOrder.push(`tabs.update:${id}:${props.url}`);
      return origUpdate(id, props);
    });
    api.debugger.attach = vi.fn(async (target: { tabId: number }) => {
      const current = tabsState.get(target.tabId);
      callOrder.push(`debugger.attach:${target.tabId}:${current?.url}`);
    });
    vi.spyOn(defaultApiClient, 'startRun').mockResolvedValue({
      ok: true,
      data: { run_id: 'sched-blank-tab-run', status: 'running' },
    } as any);

    await runScheduledXCheck();

    expect(api.tabs.update).toHaveBeenCalledWith(43, { url: 'https://x.com/notifications' });
    expect(api.debugger.attach).toHaveBeenCalledWith({ tabId: 43 }, '1.3');
    expect(callOrder).toEqual([
      'tabs.update:43:https://x.com/notifications',
      'debugger.attach:43:https://x.com/notifications',
    ]);
    expect(finishSpy).toHaveBeenCalledWith(
      'sched-blank-tab-run',
      expect.objectContaining({ status: 'completed' }),
    );
  });

  it('P1-2: recovers once on target_closed detach during a scheduled run by opening a fresh X tab and re-enabling focus', async () => {
    vi.spyOn(defaultApiClient, 'startRun').mockResolvedValue({
      ok: true,
      data: { run_id: 'sched-target-closed-recover', status: 'running' },
    } as any);
    let dispatchCount = 0;
    api.tabs.sendMessage.mockImplementation(async (tabId: number, message: any) => {
      if (message.type !== 'START_X_COLLECTION') return { ok: true, data: { stopped: true } };
      dispatchCount += 1;
      if (dispatchCount === 1) {
        queueMicrotask(() => {
          tabsState.delete(tabId);
          emitDetach(tabId, 'target_closed');
        });
        return new Promise(() => {});
      }
      return { ok: true, totalSaved: 2, totalTimelineItems: 2 };
    });

    await runScheduledXCheck();

    expect(api.debugger.attach.mock.calls.map(([t]: any) => t.tabId)).toEqual([42, 43]);
    expect(storageState['x_focus_cancelled_sched-target-closed-recover']).toBeUndefined();
    expect(finishSpy).toHaveBeenCalledWith(
      'sched-target-closed-recover',
      expect.objectContaining({ status: 'completed', counts: expect.objectContaining({ saved: 2 }) }),
    );
  });

  it('P1-2: fails cleanly when target_closed detaches a second time (bounded to max 1 recovery)', async () => {
    vi.spyOn(defaultApiClient, 'startRun').mockResolvedValue({
      ok: true,
      data: { run_id: 'sched-target-closed-twice', status: 'running' },
    } as any);
    api.tabs.sendMessage.mockImplementation(async (tabId: number, message: any) => {
      if (message.type !== 'START_X_COLLECTION') return { ok: true, data: { stopped: true } };
      queueMicrotask(() => {
        tabsState.delete(tabId);
        emitDetach(tabId, 'target_closed');
      });
      return new Promise(() => {});
    });

    await runScheduledXCheck();

    expect(api.debugger.attach.mock.calls.map(([t]: any) => t.tabId)).toEqual([42, 43]);
    expect(finishSpy).toHaveBeenCalledWith(
      'sched-target-closed-twice',
      expect.objectContaining({
        status: 'failed',
        error: expect.stringContaining('detach_reason=target_closed'),
      }),
    );
  });

  it('P1-2: never retries when detach_reason is canceled_by_user', async () => {
    vi.spyOn(defaultApiClient, 'startRun').mockResolvedValue({
      ok: true,
      data: { run_id: 'sched-user-cancel', status: 'running' },
    } as any);
    api.tabs.sendMessage.mockImplementation(async (tabId: number, message: any) => {
      if (message.type !== 'START_X_COLLECTION') return { ok: true, data: { stopped: true } };
      queueMicrotask(() => emitDetach(tabId, 'canceled_by_user'));
      return new Promise(() => {});
    });

    await runScheduledXCheck();

    expect(api.debugger.attach.mock.calls.map(([t]: any) => t.tabId)).toEqual([42]);
    expect(storageState['x_focus_cancelled_sched-user-cancel']).toBe(true);
    expect(finishSpy).toHaveBeenCalledWith(
      'sched-user-cancel',
      expect.objectContaining({
        status: 'failed',
        error: expect.stringContaining('detach_reason=canceled_by_user'),
      }),
    );
  });

  it('P1-2 (D-021): does not auto-recover on target_closed while the scheduled run is user-paused', async () => {
    vi.spyOn(defaultApiClient, 'startRun').mockResolvedValue({
      ok: true,
      data: { run_id: 'sched-paused-target-closed', status: 'running' },
    } as any);
    let startedOnTab: number | undefined;
    api.tabs.sendMessage.mockImplementation(async (tabId: number, message: any) => {
      if (message.type === 'START_X_COLLECTION') {
        startedOnTab = tabId;
        return new Promise(() => {});
      }
      if (message.type === 'SET_X_COLLECTION_PAUSED') {
        return { ok: true, data: { paused: message.payload.paused } };
      }
      return { ok: true, data: { stopped: true } };
    });

    const runPromise = runScheduledXCheck();
    await vi.waitFor(() => expect(startedOnTab).toBe(42));
    const pauseRes = await handleMessage({ type: 'PAUSE_RUN', payload: { run_id: 'sched-paused-target-closed' } } as any);
    expect(pauseRes.ok).toBe(true);

    tabsState.delete(42);
    emitDetach(42, 'target_closed');
    await runPromise;

    expect(api.debugger.attach.mock.calls.map(([t]: any) => t.tabId)).toEqual([42]);
    expect(finishSpy).toHaveBeenCalledWith(
      'sched-paused-target-closed',
      expect.objectContaining({
        status: 'failed',
        error: expect.stringContaining('detach_reason=target_closed'),
      }),
    );
  });
});
