import { describe, it, expect } from 'vitest';

describe('Frontend smoke test', () => {
  it('verifies vitest runner operates', () => {
    expect(1 + 1).toBe(2);
  });
});
