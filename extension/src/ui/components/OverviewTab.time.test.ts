import { describe, expect, it } from 'vitest';
import { latestSourceTime } from './OverviewTab';

describe('Overview source timestamps', () => {
  it('reports the later attempt regardless of source order or time-zone offset', () => {
    const x = '2026-10-11T21:48:03-04:00';
    const youtube = '2026-10-12T00:25:51-04:00';
    expect(latestSourceTime(x, youtube)).toBe(youtube);
    expect(latestSourceTime(youtube, x)).toBe(youtube);
    expect(latestSourceTime('2026-10-12T03:00:00Z', youtube)).toBe(youtube);
  });
  it('keeps absent and malformed dates out of the displayed timestamp', () => {
    expect(latestSourceTime(null, undefined, 'invalid')).toBeUndefined();
    expect(latestSourceTime('invalid', '2026-10-12T03:00:00Z')).toBe('2026-10-12T03:00:00Z');
  });
});
