import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { runScheduledXCheck } from './worker';
import { ALARM_PREFLIGHT_RETRY, ALARM_SCHEDULE_CHECK } from './alarms';
import { defaultApiClient } from './api';

describe('Retired local scheduled X runs (formerly Mega-Wave 76 scheduled X tab-attach)', () => {
  let api: any;
  let startRunSpy: any;
  let finishSpy: any;

  beforeEach(() => {
    api = {
      alarms: {
        clear: vi.fn().mockResolvedValue(true),
        create: vi.fn().mockResolvedValue(undefined),
      },
      windows: {
        getLastFocused: vi.fn().mockResolvedValue({ id: 900, type: 'normal' }),
        create: vi.fn().mockResolvedValue({ id: 901, type: 'normal', focused: true, tabs: [] }),
      },
      tabs: {
        create: vi.fn(),
        update: vi.fn(),
        sendMessage: vi.fn(),
      },
      debugger: {
        attach: vi.fn(),
      },
      storage: {
        local: {
          get: vi.fn().mockResolvedValue({}),
          set: vi.fn().mockResolvedValue(undefined),
          remove: vi.fn().mockResolvedValue(undefined),
        },
      },
    };

    vi.stubGlobal('chrome', api);
    startRunSpy = vi.spyOn(defaultApiClient, 'startRun').mockResolvedValue({
      ok: true,
      data: { run_id: 'should-not-start', status: 'running' },
    } as any);
    finishSpy = vi.spyOn(defaultApiClient, 'finishXRun').mockResolvedValue({
      ok: true,
      data: { status: 'success' },
    } as any);
  });

  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  it('retires runScheduledXCheck: clears legacy local-X alarms and never starts a local X run or opens browser tabs/windows', async () => {
    await runScheduledXCheck();

    expect(api.alarms.clear).toHaveBeenCalledWith(ALARM_SCHEDULE_CHECK);
    expect(api.alarms.clear).toHaveBeenCalledWith(ALARM_PREFLIGHT_RETRY);
    expect(api.alarms.create).not.toHaveBeenCalled();
    expect(startRunSpy).not.toHaveBeenCalled();
    expect(finishSpy).not.toHaveBeenCalled();
    expect(api.windows.create).not.toHaveBeenCalled();
    expect(api.tabs.create).not.toHaveBeenCalled();
    expect(api.tabs.update).not.toHaveBeenCalled();
    expect(api.debugger.attach).not.toHaveBeenCalled();
  });
});
