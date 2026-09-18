/**
 * Unit tests for extension preflight and 15-minute retry logic.
 * Verifies Gate 17 requirements:
 * - Generic unavailable condition retries every 15 minutes for at most 5 checks within attempt.
 * - Wrong account and challenge have distinct user-visible handling and halt immediately without retry.
 * - Successful preflight clears retry state and enables automatic run.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { runPreflightCheck, PreflightResult } from '../extension/src/worker';
import { MAX_PREFLIGHT_RETRIES, PREFLIGHT_RETRY_INTERVAL_MINUTES } from '../extension/src/alarms';

describe('Extension Preflight and 15-Minute Retry Engine', () => {
  let mockStorageData: Record<string, any>;
  let mockStorage: {
    get: (keys: string[]) => Promise<Record<string, any>>;
    set: (data: Record<string, any>) => Promise<void>;
    remove: (key: string) => Promise<void>;
  };
  let mockApiClient: {
    getHealth: () => Promise<{ ok: boolean }>;
  };

  beforeEach(() => {
    mockStorageData = {};
    mockStorage = {
      get: vi.fn(async (keys: string[]) => {
        const result: Record<string, any> = {};
        for (const k of keys) {
          if (mockStorageData[k] !== undefined) {
            result[k] = mockStorageData[k];
          }
        }
        return result;
      }),
      set: vi.fn(async (data: Record<string, any>) => {
        Object.assign(mockStorageData, data);
      }),
      remove: vi.fn(async (key: string) => {
        delete mockStorageData[key];
      }),
    };

    mockApiClient = {
      getHealth: vi.fn(async () => ({ ok: true })),
    };

    // Ensure navigator.onLine is true by default
    Object.defineProperty(navigator, 'onLine', {
      value: true,
      configurable: true,
    });
  });

  it('passes preflight when network and core are available and accounts match', async () => {
    const res: PreflightResult = await runPreflightCheck(mockApiClient, mockStorage);
    expect(res.allowed).toBe(true);
    expect(res.status).toBe('eligible');
    expect(mockStorageData.preflight_retry_state?.count).toBe(0);
  });

  it('halts immediately without retrying when X challenge is required', async () => {
    mockStorageData.x_challenge_state = { active: true, type: 'arkose_captcha' };

    const res: PreflightResult = await runPreflightCheck(mockApiClient, mockStorage);
    expect(res.allowed).toBe(false);
    expect(res.status).toBe('halt_challenge');
    expect(res.condition).toBe('challenge_required');
    expect(res.action).toContain('solve challenge');
    expect(mockStorageData.preflight_retry_state?.halted).toBe(true);
    expect(mockStorageData.preflight_retry_state?.haltReason).toBe('halt_challenge');
  });

  it('halts immediately without retrying when wrong account is detected', async () => {
    mockStorageData.x_account_state = { mismatched: true };

    const res: PreflightResult = await runPreflightCheck(mockApiClient, mockStorage);
    expect(res.allowed).toBe(false);
    expect(res.status).toBe('halt_wrong_account');
    expect(res.condition).toBe('wrong_account');
    expect(res.action).toContain('switch to expected account');
    expect(mockStorageData.preflight_retry_state?.halted).toBe(true);
    expect(mockStorageData.preflight_retry_state?.haltReason).toBe('halt_wrong_account');
  });

  it('schedules 15-minute retry on core unavailable up to 5 checks', async () => {
    mockApiClient.getHealth = vi.fn(async () => ({ ok: false }));

    // Check 1
    const res1 = await runPreflightCheck(mockApiClient, mockStorage);
    expect(res1.allowed).toBe(false);
    expect(res1.status).toBe('retrying');
    expect(res1.checkNumber).toBe(1);
    expect(res1.nextRetryInMinutes).toBe(15);
    expect(mockStorageData.preflight_retry_state?.count).toBe(1);

    // Check 2
    const res2 = await runPreflightCheck(mockApiClient, mockStorage);
    expect(res2.checkNumber).toBe(2);
    expect(mockStorageData.preflight_retry_state?.count).toBe(2);

    // Check 3
    const res3 = await runPreflightCheck(mockApiClient, mockStorage);
    expect(res3.checkNumber).toBe(3);

    // Check 4
    const res4 = await runPreflightCheck(mockApiClient, mockStorage);
    expect(res4.checkNumber).toBe(4);

    // Check 5 (final allowed check)
    const res5 = await runPreflightCheck(mockApiClient, mockStorage);
    expect(res5.status).toBe('retrying');
    expect(res5.checkNumber).toBe(5);
    expect(mockStorageData.preflight_retry_state?.count).toBe(5);

    // Check 6: Exceeds 5 checks -> halts
    const res6 = await runPreflightCheck(mockApiClient, mockStorage);
    expect(res6.allowed).toBe(false);
    expect(res6.status).toBe('max_retries_exceeded');
    expect(res6.checkNumber).toBe(5);
    expect(res6.nextRetryInMinutes).toBeNull();
    expect(mockStorageData.preflight_retry_state?.halted).toBe(true);
    expect(mockStorageData.emergency_error).toBeDefined();
  });

  it('handles offline network as unavailable condition with 15-minute retry', async () => {
    Object.defineProperty(navigator, 'onLine', {
      value: false,
      configurable: true,
    });

    const res = await runPreflightCheck(mockApiClient, mockStorage);
    expect(res.allowed).toBe(false);
    expect(res.status).toBe('retrying');
    expect(res.condition).toBe('network_unavailable');
    expect(res.nextRetryInMinutes).toBe(PREFLIGHT_RETRY_INTERVAL_MINUTES);
  });
});
