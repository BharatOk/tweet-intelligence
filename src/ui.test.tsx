/**
 * Comprehensive Unit Tests for Tweet Intelligence Extension & UI.
 * Verifies Gate 18 (Popup, full app, accessibility, and state contracts):
 * 1. State priority logic (blocker > error > partial > paused > running > idle)
 * 2. Popup offline and stale status (>15s) pill
 * 3. Channel input validation (reject video URLs, validate handles, 2048 chars)
 * 4. ErrorBoundary crash fallback
 * 5. Overview counters and "Never All synced on error" rule
 * 6. Transcript timestamp link generation
 * 7. Outbox storage & replay protocol
 */

import React from 'react';
import { describe, it, expect, vi } from 'vitest';
import {
  computeMainSystemState,
  computeConnectionState,
  getStatusSentence,
  validateChannelInput,
  buildTranscriptTimestampUrl,
  truncateSnippet,
  formatSeconds,
} from '../extension/src/ui/state';
import { ErrorBoundary } from '../extension/src/ui/ErrorBoundary';
import { SystemStatusData, ChannelItem, ApiClient } from '../extension/src/api';
import { OutboxQueue } from '../extension/src/outbox';
import { mergeDiagnosticRunRows } from '../extension/src/ui/components/DiagnosticsView';

describe('Diagnostics active run identity', () => {
  it('keeps the scheduled run actionable and stale manual run historical by exact ID', () => {
    const rows = mergeDiagnosticRunRows([
      {
        run_id: 'scheduled-x-current',
        source: 'x',
        relevant_date: '2026-09-24',
        status: 'running',
        started_at: '2026-09-24T23:43:02+05:30',
        finished_at: null,
      },
    ], {
      x: { run_id: 'manual-x-old', status: 'paused' },
    });

    expect(rows).toEqual([
      { run_id: 'scheduled-x-current', source: 'x', active: true },
      { run_id: 'manual-x-old', source: 'x', active: false, trackedStatus: 'paused' },
    ]);
  });
});

// Mock status generator
function createMockStatus(overrides?: Partial<SystemStatusData>): SystemStatusData {
  return {
    service: 'tweet-intelligence-core',
    version: '0.1.0',
    timestamp: new Date().toISOString(),
    db: {
      status: 'connected',
      path: 'data/tweet_intelligence.duckdb',
    },
    active_run: null,
    sources: {
      x: {
        status: 'idle',
        last_attempted_at: '2026-09-17T12:00:00Z',
        last_completed_at: '2026-09-17T12:00:00Z',
        items_count: 50,
        coverage_until: '2026-09-17T12:00:00Z',
        errors: [],
      },
      youtube: {
        status: 'idle',
        last_attempted_at: '2026-09-17T12:00:00Z',
        last_completed_at: '2026-09-17T12:00:00Z',
        items_count: 20,
        coverage_until: '2026-09-17T12:00:00Z',
        errors: [],
      },
    },
    accounts: {
      expected_x_handle: '@OverTimeBharat',
      detected_x_handle: '@OverTimeBharat',
      is_matched: true,
    },
    counters: {
      new_saved: 15,
      need_attention: 0,
      pending: 0,
    },
    schedule: {
      next_due_time: '2026-09-18T10:00:00Z',
      time_zone: 'America/New_York',
    },
    storage: {
      data_folder: 'data/',
      free_disk_bytes: 107374182400,
      last_backup_at: '2026-09-17T00:00:00Z',
    },
    ...overrides,
  };
}

describe('1. State Priority Logic (blocker > error > partial > paused > running > idle)', () => {
  it('returns blocker when account is mismatched even if running or errors exist', () => {
    const status = createMockStatus({
      accounts: {
        expected_x_handle: '@OverTimeBharat',
        detected_x_handle: '@AnotherAccount',
        is_matched: false,
      },
      active_run: {
        run_id: 'run_123',
        source: 'all',
        status: 'running',
        created_at: new Date().toISOString(),
        items_total: 10,
        items_saved: 0,
        items_updated: 0,
        items_failed: 0,
      },
      counters: { new_saved: 0, need_attention: 5, pending: 0 },
    });

    expect(computeMainSystemState(status)).toBe('blocker');
  });

  it('returns blocker when database status is error', () => {
    const status = createMockStatus({
      db: { status: 'error', path: 'data/test.db' },
    });
    expect(computeMainSystemState(status)).toBe('blocker');
  });

  it('returns error when sources have errors or need_attention > 0, overriding partial and running', () => {
    const status = createMockStatus({
      active_run: {
        run_id: 'run_123',
        source: 'all',
        status: 'running',
        created_at: new Date().toISOString(),
        items_total: 10,
        items_saved: 2,
        items_updated: 0,
        items_failed: 3,
      },
      sources: {
        x: {
          status: 'error',
          last_attempted_at: null,
          last_completed_at: null,
          items_count: 0,
          coverage_until: null,
          errors: [{ code: 'PARSE_FAILED', message: 'Failed to parse tweet' }],
        },
        youtube: {
          status: 'partial',
          last_attempted_at: null,
          last_completed_at: null,
          items_count: 0,
          coverage_until: null,
          errors: [],
        },
      },
      counters: { new_saved: 2, need_attention: 3, pending: 0 },
    });

    expect(computeMainSystemState(status)).toBe('error');
  });

  it('returns partial over paused, running, and idle when partial content exists', () => {
    const status = createMockStatus({
      sources: {
        x: {
          status: 'partial',
          last_attempted_at: null,
          last_completed_at: null,
          items_count: 10,
          coverage_until: null,
          errors: [],
        },
        youtube: {
          status: 'idle',
          last_attempted_at: null,
          last_completed_at: null,
          items_count: 5,
          coverage_until: null,
          errors: [],
        },
      },
    });

    expect(computeMainSystemState(status)).toBe('partial');
  });

  it('returns paused over running and idle when active run or source is paused', () => {
    const status = createMockStatus({
      active_run: {
        run_id: 'run_456',
        source: 'x',
        status: 'paused',
        created_at: new Date().toISOString(),
        items_total: 10,
        items_saved: 4,
        items_updated: 0,
        items_failed: 0,
      },
    });

    expect(computeMainSystemState(status)).toBe('paused');
  });

  it('returns running over idle when collection is active', () => {
    const status = createMockStatus({
      active_run: {
        run_id: 'run_789',
        source: 'all',
        status: 'running',
        created_at: new Date().toISOString(),
        items_total: 20,
        items_saved: 5,
        items_updated: 0,
        items_failed: 0,
      },
    });

    expect(computeMainSystemState(status)).toBe('running');
  });

  it('returns idle only when no blockers, errors, partials, paused, or running states exist', () => {
    const status = createMockStatus();
    expect(computeMainSystemState(status)).toBe('idle');
  });

  it('returns error when backend is offline or status is null', () => {
    expect(computeMainSystemState(null, true)).toBe('error');
    expect(computeMainSystemState(null, false)).toBe('error');
    expect(computeMainSystemState(createMockStatus(), true)).toBe('error');
  });
});

describe('2. Connection Pill & Staleness (>15s)', () => {
  const baseTime = 1000000;

  it('returns offline when isOffline is true or lastSnapshot is null', () => {
    expect(computeConnectionState(true, baseTime, baseTime)).toBe('offline');
    expect(computeConnectionState(false, null, baseTime)).toBe('offline');
  });

  it('returns connected when snapshot is fresh (<= 15 seconds old)', () => {
    // 0 ms age
    expect(computeConnectionState(false, baseTime, baseTime)).toBe('connected');
    // 5 seconds age
    expect(computeConnectionState(false, baseTime - 5000, baseTime)).toBe('connected');
    // Exactly 15 seconds age
    expect(computeConnectionState(false, baseTime - 15000, baseTime)).toBe('connected');
  });

  it('returns stale when snapshot is strictly greater than 15 seconds old', () => {
    // 15.001 seconds age
    expect(computeConnectionState(false, baseTime - 15001, baseTime)).toBe('stale');
    // 30 seconds age
    expect(computeConnectionState(false, baseTime - 30000, baseTime)).toBe('stale');
  });
});

describe('3. Channel Input Validation', () => {
  const existingChannels: ChannelItem[] = [
    {
      channel_id: 'UC_x5XG1OV2P6uZZ5FSM9Ttw',
      channel_url: 'https://www.youtube.com/@googledevelopers',
      title: 'Google Developers',
      handle: '@googledevelopers',
      rss_url: 'https://www.youtube.com/feeds/videos.xml?channel_id=UC_x5XG1OV2P6uZZ5FSM9Ttw',
      enabled: true,
      preferred_languages: ['en'],
      last_checked_at: null,
      status: 'active',
    },
  ];

  it('rejects empty or whitespace-only inputs', () => {
    expect(validateChannelInput('').isValid).toBe(false);
    expect(validateChannelInput('   ').isValid).toBe(false);
  });

  it('rejects inputs longer than 2048 characters', () => {
    const longInput = '@' + 'a'.repeat(2050);
    const res = validateChannelInput(longInput);
    expect(res.isValid).toBe(false);
    expect(res.error).toContain('2048');
  });

  it('rejects YouTube watch video links with exact required error message', () => {
    const videoUrl = 'https://www.youtube.com/watch?v=dQw4w9WgXcQ';
    const res = validateChannelInput(videoUrl);
    expect(res.isValid).toBe(false);
    expect(res.error).toBe('Paste a channel link, not a video link');
  });

  it('rejects youtu.be short links with exact required error message', () => {
    const shortVideoUrl = 'https://youtu.be/dQw4w9WgXcQ';
    const res = validateChannelInput(shortVideoUrl);
    expect(res.isValid).toBe(false);
    expect(res.error).toBe('Paste a channel link, not a video link');
  });

  it('rejects YouTube Shorts links with exact required error message', () => {
    const shortsUrl = 'https://www.youtube.com/shorts/dQw4w9WgXcQ';
    const res = validateChannelInput(shortsUrl);
    expect(res.isValid).toBe(false);
    expect(res.error).toBe('Paste a channel link, not a video link');
  });

  it('rejects URLs with credentials', () => {
    const credUrl = 'https://user:pass@youtube.com/@mkbhd';
    const res = validateChannelInput(credUrl);
    expect(res.isValid).toBe(false);
    expect(res.error).toBe('URL credentials are not permitted.');
  });

  it('rejects non-YouTube domains', () => {
    const vimeoUrl = 'https://vimeo.com/@channelsomething';
    const res = validateChannelInput(vimeoUrl);
    expect(res.isValid).toBe(false);
    expect(res.error).toBe('Only YouTube channel URLs are supported.');
  });

  it('accepts valid bare @handle and normalizes input', () => {
    const res = validateChannelInput('  @mkbhd  ');
    expect(res.isValid).toBe(true);
    expect(res.normalizedInput).toBe('@mkbhd');
  });

  it('accepts bare handle without leading @', () => {
    const res = validateChannelInput('mkbhd');
    expect(res.isValid).toBe(true);
    expect(res.normalizedInput).toBe('mkbhd');
  });

  it('accepts valid canonical YouTube channel URLs', () => {
    const res1 = validateChannelInput('https://www.youtube.com/@mkbhd');
    expect(res1.isValid).toBe(true);

    const res2 = validateChannelInput('https://youtube.com/channel/UCBJycsmduvYEL83R_U4JriQ');
    expect(res2.isValid).toBe(true);
  });

  it('flags duplicate channel with "Already added"', () => {
    // Duplicate by handle
    const res1 = validateChannelInput('@googledevelopers', existingChannels);
    expect(res1.isValid).toBe(false);
    expect(res1.error).toBe('Already added');

    // Duplicate by URL
    const res2 = validateChannelInput('https://www.youtube.com/@googledevelopers', existingChannels);
    expect(res2.isValid).toBe(false);
    expect(res2.error).toBe('Already added');

    // Duplicate by channel ID
    const res3 = validateChannelInput('UC_x5XG1OV2P6uZZ5FSM9Ttw', existingChannels);
    expect(res3.isValid).toBe(false);
    expect(res3.error).toBe('Already added');
  });
});

describe('4. Status Sentence & "Never All Synced on Error" Rule', () => {
  it('returns plain error sentence when need_attention > 0 and NEVER says "All synced"', () => {
    const status = createMockStatus({
      counters: { new_saved: 10, need_attention: 3, pending: 0 },
    });
    const mainState = computeMainSystemState(status);
    const sentence = getStatusSentence(mainState, status, false);

    expect(sentence).toBe('Attention needed — 3 items were not saved.');
    expect(sentence.toLowerCase()).not.toContain('all synced');
  });

  it('returns plain error sentence when source errors exist, even if counters are 0', () => {
    const status = createMockStatus({
      sources: {
        x: {
          status: 'error',
          last_attempted_at: null,
          last_completed_at: null,
          items_count: 0,
          coverage_until: null,
          errors: [{ code: 'RATE_LIMITED', message: 'Rate limit encountered' }],
        },
        youtube: {
          status: 'idle',
          last_attempted_at: null,
          last_completed_at: null,
          items_count: 0,
          coverage_until: null,
          errors: [],
        },
      },
      counters: { new_saved: 0, need_attention: 0, pending: 0 },
    });
    const mainState = computeMainSystemState(status);
    const sentence = getStatusSentence(mainState, status, false);

    expect(sentence).toContain('Attention needed');
    expect(sentence.toLowerCase()).not.toContain('all synced');
  });

  it('alerts on account mismatch blocker with plain sentence', () => {
    const status = createMockStatus({
      accounts: {
        expected_x_handle: '@OverTimeBharat',
        detected_x_handle: '@WrongAccount',
        is_matched: false,
      },
    });
    const mainState = computeMainSystemState(status);
    const sentence = getStatusSentence(mainState, status, false);

    expect(sentence).toContain('Different X account detected (@WrongAccount)');
    expect(sentence).toContain('Expected @OverTimeBharat');
  });

  it('in completely clean idle state returns ready sentence and does not fabricate "All synced"', () => {
    const status = createMockStatus();
    const mainState = computeMainSystemState(status);
    const sentence = getStatusSentence(mainState, status, false);

    expect(sentence).toBe('System ready. No active collection.');
  });
});

describe('5. Transcript Timestamp Link Generation', () => {
  it('generates correct timestamp URL with floored seconds', () => {
    const url = buildTranscriptTimestampUrl('abc12345', 75);
    expect(url).toBe('https://www.youtube.com/watch?v=abc12345&t=75s');
  });

  it('floors fractional seconds', () => {
    const url = buildTranscriptTimestampUrl('vid_99', 123.85);
    expect(url).toBe('https://www.youtube.com/watch?v=vid_99&t=123s');
  });

  it('handles zero seconds properly', () => {
    const url = buildTranscriptTimestampUrl('vid_zero', 0);
    expect(url).toBe('https://www.youtube.com/watch?v=vid_zero&t=0s');
  });

  it('clamps negative seconds to 0', () => {
    const url = buildTranscriptTimestampUrl('vid_neg', -45);
    expect(url).toBe('https://www.youtube.com/watch?v=vid_neg&t=0s');
  });

  it('encodes special characters in videoId', () => {
    const url = buildTranscriptTimestampUrl('foo=bar&baz', 10);
    expect(url).toBe('https://www.youtube.com/watch?v=foo%3Dbar%26baz&t=10s');
  });
});

describe('6. ErrorBoundary Crash Fallback', () => {
  it('updates state via getDerivedStateFromError', () => {
    const testError = new Error('Test crash in interface component');
    const newState = ErrorBoundary.getDerivedStateFromError(testError);
    expect(newState.hasError).toBe(true);
    expect(newState.error).toBe(testError);
  });

  it('renders fallback banner "Interface error. Open diagnostics" when crashed', () => {
    const boundary = new ErrorBoundary({ children: React.createElement('div', null, 'Normal content') });
    boundary.state = {
      hasError: true,
      error: new Error('Critical React Render Failure'),
      errorInfo: null,
    };

    const rendered = boundary.render() as React.ReactElement;
    expect(rendered).not.toBeNull();
    // Verify fallback structure
    expect(rendered.props.className).toBe('error-fallback-container');
    expect(rendered.props['role']).toBe('alert');
  });
});

describe('7. Outbox Queue Storage & Replay Logic', () => {
  it('adds, counts, and retrieves batches from outbox', async () => {
    const outbox = new OutboxQueue();
    expect(await outbox.count()).toBe(0);

    const batchId = await outbox.add({
      run_id: 'run_test_01',
      source: 'x',
      items: [{ id: 'tweet_101', text: 'Sample tweet' }],
    });

    expect(batchId).toBeDefined();
    expect(await outbox.count()).toBe(1);

    const allBatches = await outbox.getAll();
    expect(allBatches.length).toBe(1);
    expect(allBatches[0].id).toBe(batchId);
    expect(allBatches[0].run_id).toBe('run_test_01');
    expect(allBatches[0].attempts).toBe(0);
  });

  it('removes batch from outbox', async () => {
    const outbox = new OutboxQueue();
    const id = await outbox.add({
      run_id: 'run_test_02',
      source: 'youtube',
      items: [],
    });

    expect(await outbox.count()).toBe(1);
    await outbox.remove(id);
    expect(await outbox.count()).toBe(0);
  });

  it('replays batch through ApiClient and removes on commit acknowledgement', async () => {
    const outbox = new OutboxQueue();
    const id = await outbox.add({
      run_id: 'run_test_03',
      source: 'x',
      items: [{ id: 'tweet_202' }],
    });

    const mockApiClient = {
      postBatches: vi.fn().mockResolvedValue({
        ok: true,
        data: { committed: 1, run_id: 'run_test_03' },
      }),
    } as unknown as ApiClient;

    const result = await outbox.replayBatch(id, mockApiClient);
    expect(result.success).toBe(true);
    expect(mockApiClient.postBatches).toHaveBeenCalledWith({
      run_id: 'run_test_03',
      source: 'x',
      items: [{ id: 'tweet_202' }],
    });
    // Successfully committed batch removed from outbox
    expect(await outbox.count()).toBe(0);
  });

  it('retains batch in outbox when API commit fails or rejects', async () => {
    const outbox = new OutboxQueue();
    const id = await outbox.add({
      run_id: 'run_test_04',
      source: 'x',
      items: [{ id: 'tweet_303' }],
    });

    const mockApiClient = {
      postBatches: vi.fn().mockResolvedValue({
        ok: false,
        error: { code: 'DB_LOCKED', message: 'DuckDB lock held by concurrent worker' },
      }),
    } as unknown as ApiClient;

    const result = await outbox.replayBatch(id, mockApiClient);
    expect(result.success).toBe(false);
    expect(result.error).toBe('DuckDB lock held by concurrent worker');
    // Batch remains in outbox for subsequent retry
    expect(await outbox.count()).toBe(1);
    const batches = await outbox.getAll();
    expect(batches[0].attempts).toBe(1);
    expect(batches[0].last_error).toBe('DuckDB lock held by concurrent worker');
  });
});

describe('8. Formatting & Truncation Helpers', () => {
  it('truncates snippet to 150 characters with ellipsis', () => {
    const longText = 'A'.repeat(200);
    const truncated = truncateSnippet(longText, 150);
    expect(truncated.length).toBe(150);
    expect(truncated.endsWith('…')).toBe(true);
  });

  it('does not truncate text under limit', () => {
    const shortText = 'Short tweet';
    expect(truncateSnippet(shortText, 150)).toBe('Short tweet');
  });

  it('formats seconds into readable timestamp strings', () => {
    expect(formatSeconds(0)).toBe('0:00');
    expect(formatSeconds(45)).toBe('0:45');
    expect(formatSeconds(125)).toBe('2:05');
    expect(formatSeconds(3665)).toBe('1:01:05');
  });
});
