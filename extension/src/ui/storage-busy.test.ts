import { describe, expect, it } from 'vitest';
import { getStatusSentence } from './state';
import { SystemStatusData } from '../api';

describe('status during storage writes', () => {
  it('labels last-verified counters rather than announcing ready or offline', () => {
    const snapshot = { storage_busy: true } as SystemStatusData;
    expect(getStatusSentence('idle', snapshot, false)).toBe('Saving content — displayed counters are from the last verified storage read.');
    expect(getStatusSentence('idle', snapshot, true)).toContain('Backend offline');
  });
});

it('does not equate unresolved issues with lost content', () => {
  const snapshot = { counters: { need_attention: 397 } } as SystemStatusData;
  expect(getStatusSentence('error', snapshot, false)).toBe('Attention needed — 397 issues need review.');
});
