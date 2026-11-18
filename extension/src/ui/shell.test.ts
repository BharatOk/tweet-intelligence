import { describe, expect, it } from 'vitest';
import { toAppError } from './shell';
import { reconcileBusySnapshot, RunControlAck } from './state';
import { SystemStatusData } from '../api';

/**
 * The shell's two contracts, pinned.
 *
 * 1. The API's structured failure - `{code, message, retryable, action}` - must
 *    survive the component boundary. Every shell `catch` used to keep only
 *    `message`, so the backend computed an action and the UI threw it away.
 * 2. A busy snapshot must not undo a control the user just acknowledged, and
 *    the acknowledgement must be consumed as soon as Core agrees.
 */

describe('toAppError', () => {
  it('keeps the code, retryability and the action the backend computed', () => {
    const error = toAppError(
      { code: 'CORE_OFFLINE', message: 'Core is not reachable', retryable: true, action: 'Start the core service.' },
      'FALLBACK',
      'fallback message'
    );
    expect(error).toEqual({
      code: 'CORE_OFFLINE',
      message: 'Core is not reachable',
      retryable: true,
      action: 'Start the core service.',
    });
  });

  it('never invents retryability it was not told', () => {
    expect(toAppError(new Error('boom'), 'X', 'fallback')).toEqual({
      code: 'X', message: 'boom', retryable: false,
    });
    expect(toAppError(undefined, 'X', 'fallback')).toEqual({
      code: 'X', message: 'fallback', retryable: false,
    });
  });

  it('falls back on an empty message rather than rendering nothing', () => {
    expect(toAppError({ code: 'X', message: '   ' }, 'X', 'fallback').message).toBe('fallback');
  });
});

describe('reconcileBusySnapshot', () => {
  const ack: RunControlAck = { runId: 'run-1', status: 'running' };

  it('returns the same object when there is nothing to reconcile', () => {
    const plain = { active_run: { run_id: 'run-1', status: 'paused' } } as SystemStatusData;
    expect(reconcileBusySnapshot(plain, null)).toBe(plain);
    const busyOther = { storage_busy: true, active_run: { run_id: 'run-2', status: 'paused' } } as SystemStatusData;
    expect(reconcileBusySnapshot(busyOther, ack)).toBe(busyOther);
    const busyNoRun = { storage_busy: true } as SystemStatusData;
    expect(reconcileBusySnapshot(busyNoRun, ack)).toBe(busyNoRun);
  });

  it('applies the acknowledged status over a busy snapshot for the same run', () => {
    const busy = { storage_busy: true, active_run: { run_id: 'run-1', status: 'paused' } } as SystemStatusData;
    const reconciled = reconcileBusySnapshot(busy, ack);
    expect(reconciled.active_run?.status).toBe('running');
    expect(reconciled.storage_busy).toBe(true);
  });

  it('does not apply an acknowledgement to a fresh snapshot', () => {
    const fresh = { storage_busy: false, active_run: { run_id: 'run-1', status: 'paused' } } as SystemStatusData;
    expect(reconcileBusySnapshot(fresh, ack)).toBe(fresh);
  });
});
