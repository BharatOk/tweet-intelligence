import { describe, expect, it } from 'vitest';
import { getStatusSentence } from './state';
import { SystemStatusData } from '../api';

describe('status during storage contention', () => {
  it('labels last-verified counters rather than announcing ready or offline', () => {
    const snapshot = { storage_busy: true } as SystemStatusData;
    expect(getStatusSentence('idle', snapshot, false)).toBe('Storage is busy — displayed counters are from the last verified storage read.');
    expect(getStatusSentence('idle', snapshot, true)).toContain('Backend offline');
  });
  it('keeps known account and database blockers above a busy snapshot', () => {
    const account = {storage_busy:true, accounts:{is_matched:false, detected_x_handle:'@actual', expected_x_handle:'@expected'}} as SystemStatusData;
    expect(getStatusSentence('blocker', account, false)).toContain('Different X account detected');
    const database = {storage_busy:true, db:{status:'error'}} as SystemStatusData;
    expect(getStatusSentence('blocker', database, false)).toContain('Database error');
  });
});

it('does not equate unresolved issues with lost content', () => {
  const snapshot = { counters: { need_attention: 397 } } as SystemStatusData;
  expect(getStatusSentence('error', snapshot, false)).toBe('Attention needed — 397 issues need review.');
});
