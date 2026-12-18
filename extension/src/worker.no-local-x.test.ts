import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import {
  ALARM_OUTBOX_REPLAY,
  ALARM_PREFLIGHT_RETRY,
  ALARM_SCHEDULE_CHECK,
  ALARM_STATUS_POLL,
  ALARM_WATCHLIST_SYNC,
  clearLegacyLocalXAlarms,
  schedulePreflightRetry,
  setupAlarms,
} from './alarms';
import {
  X_LIVE_ACTIVITY_STORAGE_KEY,
  X_PENDING_CAPTURE_MISSES_KEY,
  X_PENDING_FINAL_RESULTS_KEY,
} from './messages';

describe('Local X auto-run retirement (cloud X collection owns X ingestion)', () => {
  let alarmsMap: Map<string, any>;
  let storageState: Record<string, any>;
  let onInstalledListeners: Array<(details: any) => Promise<void> | void>;
  let onStartupListeners: Array<() => Promise<void> | void>;
  let onAlarmListeners: Array<(alarm: any) => Promise<void> | void>;
  let chromeMock: any;

  function buildChromeMock() {
    alarmsMap = new Map<string, any>();
    storageState = {};
    onInstalledListeners = [];
    onStartupListeners = [];
    onAlarmListeners = [];

    chromeMock = {
      runtime: {
        id: 'test-ext-id',
        getURL: vi.fn((path: string) => `chrome-extension://test-ext-id/${path}`),
        onInstalled: {
          addListener: vi.fn((fn: any) => { onInstalledListeners.push(fn); }),
        },
        onStartup: {
          addListener: vi.fn((fn: any) => { onStartupListeners.push(fn); }),
        },
        onMessage: {
          addListener: vi.fn(),
        },
      },
      alarms: {
        create: vi.fn(async (name: string, info: any) => {
          alarmsMap.set(name, { name, ...info });
        }),
        clear: vi.fn(async (name: string) => alarmsMap.delete(name)),
        clearAll: vi.fn(async () => { alarmsMap.clear(); }),
        getAll: vi.fn(async () => Array.from(alarmsMap.values())),
        onAlarm: {
          addListener: vi.fn((fn: any) => { onAlarmListeners.push(fn); }),
        },
      },
      storage: {
        local: {
          get: vi.fn(async (keys: any) => {
            if (keys == null) return { ...storageState };
            if (typeof keys === 'string') return { [keys]: storageState[keys] };
            if (Array.isArray(keys)) {
              return Object.fromEntries(keys.map((k: string) => [k, storageState[k]]));
            }
            return { ...storageState };
          }),
          set: vi.fn(async (values: Record<string, any>) => {
            Object.assign(storageState, values);
          }),
          remove: vi.fn(async (keys: string | string[]) => {
            for (const k of Array.isArray(keys) ? keys : [keys]) {
              delete storageState[k];
            }
          }),
        },
      },
      tabs: {
        create: vi.fn(),
        update: vi.fn(),
        query: vi.fn().mockResolvedValue([]),
        sendMessage: vi.fn(),
      },
      windows: {
        create: vi.fn(),
        getLastFocused: vi.fn(),
      },
      debugger: {
        attach: vi.fn(),
        detach: vi.fn(),
        sendCommand: vi.fn(),
        onDetach: { addListener: vi.fn(), removeListener: vi.fn() },
      },
      cookies: {
        get: vi.fn().mockResolvedValue(null),
      },
    };
    vi.stubGlobal('chrome', chromeMock);
  }

  beforeEach(() => {
    buildChromeMock();
  });

  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  it('setupAlarms clears persisted legacy local-X alarms and only schedules non-retired alarms', async () => {
    alarmsMap.set(ALARM_SCHEDULE_CHECK, { name: ALARM_SCHEDULE_CHECK, periodInMinutes: 5 });
    alarmsMap.set(ALARM_PREFLIGHT_RETRY, { name: ALARM_PREFLIGHT_RETRY, delayInMinutes: 15 });

    await setupAlarms();

    expect(chromeMock.alarms.clear).toHaveBeenCalledWith(ALARM_SCHEDULE_CHECK);
    expect(chromeMock.alarms.clear).toHaveBeenCalledWith(ALARM_PREFLIGHT_RETRY);
    expect(alarmsMap.has(ALARM_SCHEDULE_CHECK)).toBe(false);
    expect(alarmsMap.has(ALARM_PREFLIGHT_RETRY)).toBe(false);
    expect(alarmsMap.has(ALARM_OUTBOX_REPLAY)).toBe(true);
    expect(alarmsMap.has(ALARM_STATUS_POLL)).toBe(true);
    expect(alarmsMap.has(ALARM_WATCHLIST_SYNC)).toBe(true);
  });

  it('schedulePreflightRetry never creates ti_preflight_retry and clears legacy alarms instead', async () => {
    alarmsMap.set(ALARM_PREFLIGHT_RETRY, { name: ALARM_PREFLIGHT_RETRY, delayInMinutes: 15 });
    alarmsMap.set(ALARM_SCHEDULE_CHECK, { name: ALARM_SCHEDULE_CHECK, periodInMinutes: 5 });

    await schedulePreflightRetry(15);

    expect(chromeMock.alarms.create).not.toHaveBeenCalled();
    expect(alarmsMap.has(ALARM_PREFLIGHT_RETRY)).toBe(false);
    expect(alarmsMap.has(ALARM_SCHEDULE_CHECK)).toBe(false);
  });

  it('clearLegacyLocalXAlarms removes both ti_schedule_check and ti_preflight_retry', async () => {
    alarmsMap.set(ALARM_SCHEDULE_CHECK, { name: ALARM_SCHEDULE_CHECK });
    alarmsMap.set(ALARM_PREFLIGHT_RETRY, { name: ALARM_PREFLIGHT_RETRY });
    alarmsMap.set(ALARM_STATUS_POLL, { name: ALARM_STATUS_POLL });

    const cleared = await clearLegacyLocalXAlarms();

    expect(cleared).toEqual([ALARM_SCHEDULE_CHECK, ALARM_PREFLIGHT_RETRY]);
    expect(alarmsMap.has(ALARM_SCHEDULE_CHECK)).toBe(false);
    expect(alarmsMap.has(ALARM_PREFLIGHT_RETRY)).toBe(false);
    expect(alarmsMap.has(ALARM_STATUS_POLL)).toBe(true);
  });

  it('onInstalled and onStartup clear legacy alarms, discard stale local-X checkpoints/journals, and never start local X runs', async () => {
    vi.resetModules();
    // Pre-populate legacy alarms and stale local-X state before worker loads.
    alarmsMap.set(ALARM_SCHEDULE_CHECK, { name: ALARM_SCHEDULE_CHECK, periodInMinutes: 5 });
    alarmsMap.set(ALARM_PREFLIGHT_RETRY, { name: ALARM_PREFLIGHT_RETRY, delayInMinutes: 15 });

    const worker = await import('./worker');
    const { defaultApiClient } = await import('./api');

    const startRunSpy = vi.spyOn(defaultApiClient, 'startRun').mockResolvedValue({
      ok: true,
      data: { run_id: 'should-never-start', status: 'running' },
    } as any);
    vi.spyOn(defaultApiClient, 'getSettings').mockResolvedValue({
      ok: true,
      data: { x: { expected_account: '@OverTimeBharat' } },
    } as any);

    // Seed stale storage + stale journal entry, then fire onInstalled and onStartup.
    const seedLegacyState = async (suffix: string) => {
      alarmsMap.set(ALARM_SCHEDULE_CHECK, { name: ALARM_SCHEDULE_CHECK, periodInMinutes: 5 });
      alarmsMap.set(ALARM_PREFLIGHT_RETRY, { name: ALARM_PREFLIGHT_RETRY, delayInMinutes: 15 });
      storageState[`x_resume_legacy_${suffix}`] = {
        run_id: `legacy_${suffix}`,
        captured_root_ids: ['101'],
        seen_tweet_ids: ['101'],
        after_tweet_id: '101',
        saved_count: 1,
      };
      storageState[`x_owned_run_legacy_${suffix}`] = true;
      storageState[`x_resuming_legacy_${suffix}`] = true;
      storageState[`x_focus_cancelled_legacy_${suffix}`] = true;
      storageState['preflight_retry_state'] = { count: 2, halted: false };
      storageState[worker.LAST_FAILED_X_RUN_STORAGE_KEY] = { run_id: `legacy_${suffix}`, failed_at: 1 };
      storageState[X_LIVE_ACTIVITY_STORAGE_KEY] = { run_id: `legacy_${suffix}`, stage: 'scrolling' };
      storageState[X_PENDING_FINAL_RESULTS_KEY] = [{ run_id: `legacy_${suffix}`, result: { ok: false } }];
      storageState[worker.X_PENDING_CAPTURE_ERRORS_KEY] = [{ payload: { run_id: `legacy_${suffix}` } }];
      storageState[X_PENDING_CAPTURE_MISSES_KEY] = [{ payload: { run_id: `legacy_${suffix}` } }];
      storageState[worker.LATEST_MANUAL_RUNS_STORAGE_KEY] = {
        x: { run_id: `legacy_${suffix}`, status: 'running', updated_at: 1 },
        youtube: { run_id: 'yt_keep', status: 'completed', updated_at: 2 },
      };
      storageState['unrelated_user_pref'] = 'keep-me';
      await worker.xRunJournal.append(`legacy_${suffix}`, 'run_started');
    };

    // 1. onInstalled (update/reload)
    await seedLegacyState('install');
    expect(onInstalledListeners.length).toBeGreaterThan(0);
    await onInstalledListeners[0]({ reason: 'update' });

    expect(alarmsMap.has(ALARM_SCHEDULE_CHECK)).toBe(false);
    expect(alarmsMap.has(ALARM_PREFLIGHT_RETRY)).toBe(false);
    expect(alarmsMap.has(ALARM_STATUS_POLL)).toBe(true);
    expect(alarmsMap.has(ALARM_OUTBOX_REPLAY)).toBe(true);
    expect(alarmsMap.has(ALARM_WATCHLIST_SYNC)).toBe(true);
    expect(storageState['x_resume_legacy_install']).toBeUndefined();
    expect(storageState['x_owned_run_legacy_install']).toBeUndefined();
    expect(storageState['x_resuming_legacy_install']).toBeUndefined();
    expect(storageState['x_focus_cancelled_legacy_install']).toBeUndefined();
    expect(storageState['preflight_retry_state']).toBeUndefined();
    expect(storageState[worker.LAST_FAILED_X_RUN_STORAGE_KEY]).toBeUndefined();
    expect(storageState[X_LIVE_ACTIVITY_STORAGE_KEY]).toBeUndefined();
    expect(storageState[X_PENDING_FINAL_RESULTS_KEY]).toBeUndefined();
    expect(storageState[worker.X_PENDING_CAPTURE_ERRORS_KEY]).toBeUndefined();
    expect(storageState[X_PENDING_CAPTURE_MISSES_KEY]).toBeUndefined();
    expect(storageState[worker.LATEST_MANUAL_RUNS_STORAGE_KEY].x.status).toBe('lost');
    expect(storageState[worker.LATEST_MANUAL_RUNS_STORAGE_KEY].youtube).toEqual({
      run_id: 'yt_keep',
      status: 'completed',
      updated_at: 2,
    });
    expect(storageState['unrelated_user_pref']).toBe('keep-me');
    expect(await worker.xRunJournal.runs()).toEqual([]);

    // 2. onStartup
    await seedLegacyState('startup');
    expect(onStartupListeners.length).toBeGreaterThan(0);
    await onStartupListeners[0]();

    expect(alarmsMap.has(ALARM_SCHEDULE_CHECK)).toBe(false);
    expect(alarmsMap.has(ALARM_PREFLIGHT_RETRY)).toBe(false);
    expect(alarmsMap.has(ALARM_STATUS_POLL)).toBe(true);
    expect(storageState['x_resume_legacy_startup']).toBeUndefined();
    expect(await worker.xRunJournal.runs()).toEqual([]);
    expect(startRunSpy).not.toHaveBeenCalled();
    expect(chromeMock.windows.create).not.toHaveBeenCalled();
    expect(chromeMock.tabs.create).not.toHaveBeenCalled();
    expect(chromeMock.debugger.attach).not.toHaveBeenCalled();
  });

  it('onAlarm ignores/clears legacy ti_schedule_check & ti_preflight_retry, and ti_status_poll refreshes status without resuming local X', async () => {
    vi.resetModules();
    const worker = await import('./worker');
    const { defaultApiClient } = await import('./api');

    const startRunSpy = vi.spyOn(defaultApiClient, 'startRun').mockResolvedValue({
      ok: true,
      data: { run_id: 'should-not-start', status: 'running' },
    } as any);
    const getStatusSpy = vi.spyOn(defaultApiClient, 'getStatus').mockResolvedValue({
      ok: true,
      data: {
        core_available: true,
        active_runs: [{ run_id: 'stale-x-run', source: 'x', status: 'running' }],
      },
    } as any);
    const resumeRunSpy = vi.spyOn(defaultApiClient, 'resumeRun').mockResolvedValue({ ok: true } as any);

    alarmsMap.set(ALARM_SCHEDULE_CHECK, { name: ALARM_SCHEDULE_CHECK });
    alarmsMap.set(ALARM_PREFLIGHT_RETRY, { name: ALARM_PREFLIGHT_RETRY });
    storageState['x_resume_stale-x-run'] = {
      run_id: 'stale-x-run',
      captured_root_ids: ['101'],
      seen_tweet_ids: ['101'],
      after_tweet_id: '101',
      saved_count: 1,
    };
    storageState['x_owned_run_stale-x-run'] = true;

    expect(onAlarmListeners.length).toBeGreaterThan(0);
    await onAlarmListeners[0]({ name: ALARM_SCHEDULE_CHECK });
    await onAlarmListeners[0]({ name: ALARM_PREFLIGHT_RETRY });
    await onAlarmListeners[0]({ name: ALARM_STATUS_POLL });

    expect(alarmsMap.has(ALARM_SCHEDULE_CHECK)).toBe(false);
    expect(alarmsMap.has(ALARM_PREFLIGHT_RETRY)).toBe(false);
    expect(startRunSpy).not.toHaveBeenCalled();
    expect(resumeRunSpy).not.toHaveBeenCalled();
    expect(chromeMock.windows.create).not.toHaveBeenCalled();
    expect(chromeMock.tabs.create).not.toHaveBeenCalled();
    expect(chromeMock.debugger.attach).not.toHaveBeenCalled();
    // Cloud status polling still works cleanly.
    expect(getStatusSpy).toHaveBeenCalled();
    expect(storageState.last_system_status).toMatchObject({ core_available: true });

    // Direct call to retireLegacyLocalXState cleans up the stale checkpoint.
    const cleanup = await worker.retireLegacyLocalXState();
    expect(cleanup.clearedStorageKeys).toContain('x_resume_stale-x-run');
    expect(cleanup.clearedStorageKeys).toContain('x_owned_run_stale-x-run');
  });

  it('RUN_NOW with source="all" starts YouTube only and does not start a retired local X run', async () => {
    vi.resetModules();
    const { handleMessage } = await import('./worker');
    const { defaultApiClient } = await import('./api');

    const startRunSpy = vi.spyOn(defaultApiClient, 'startRun').mockResolvedValue({
      ok: true,
      data: { run_id: 'yt-manual-1', status: 'running' },
    } as any);

    const res = await handleMessage({ type: 'RUN_NOW', payload: { source: 'all' } });

    expect(res.ok).toBe(true);
    expect(startRunSpy).toHaveBeenCalledTimes(1);
    expect(startRunSpy).toHaveBeenCalledWith('youtube', 'manual');
    expect(res.data).toEqual({
      sources: {
        youtube: { run_id: 'yt-manual-1', status: 'running' },
        x: { status: 'cloud_managed', retired_local: true },
      },
    });
    expect(chromeMock.tabs.create).not.toHaveBeenCalled();
    expect(chromeMock.windows.create).not.toHaveBeenCalled();
    expect(chromeMock.debugger.attach).not.toHaveBeenCalled();
  });
});
