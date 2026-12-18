// @vitest-environment jsdom
// Wave 71 Area H P1: verify ChannelsTab renders "Next retry:" for failing and
// pending videos carrying an ISO retry_after timestamp, and omits it otherwise.
import React, { act } from 'react';
import { createRoot, Root } from 'react-dom/client';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ChannelsTab } from './ChannelsTab';
import { formatFriendlyDate } from '../state';

const TEST_CHANNEL: any = {
  channel_id: 'UC_retry_test',
  title: 'Retry Test Channel',
  name: 'Retry Test Channel',
  preferred_languages: ['en'],
  enabled: true,
};

function makeStubApi(videos: any[]): any {
  return {
    getChannelVideos: vi.fn().mockResolvedValue({
      ok: true,
      data: {
        channel_id: TEST_CHANNEL.channel_id,
        items: videos,
        total: videos.length,
        limit: 100,
        offset: 0,
      },
    }),
    getYoutubeErrors: vi.fn().mockResolvedValue({
      ok: true,
      data: {
        items: [],
        total: 0,
        has_more: false,
        source: 'youtube',
      },
    }),
  };
}

describe('ChannelsTab retry_after rendering', () => {
  let root: Root | undefined;
  let container: HTMLDivElement | undefined;

  afterEach(() => {
    if (root) act(() => root?.unmount());
    root = undefined;
    container?.remove();
    container = undefined;
    vi.restoreAllMocks();
  });

  async function renderChannelsTab(videos: any[]) {
    (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
    container = document.createElement('div');
    document.body.append(container);
    root = createRoot(container);
    const api = makeStubApi(videos);
    await act(async () => {
      root?.render(
        <ChannelsTab
          api={api}
          channels={[TEST_CHANNEL]}
          isLoading={false}
          onResolveChannel={vi.fn()}
          onAddChannel={vi.fn()}
          onToggleChannel={vi.fn()}
          onDeleteChannel={vi.fn()}
        />
      );
    });
    return container;
  }

  it('renders "Next retry:" for a failing video with an ISO retry_after timestamp', async () => {
    const retryAfter = new Date(Date.now() + 3600_000).toISOString();
    const el = await renderChannelsTab([
      {
        video_id: 'vid_fail_1',
        title: 'Rate-limited lecture',
        transcript_status: 'failed',
        transcript_error: 'HTTP 429 too many requests',
        retry_after: retryAfter,
      },
    ]);

    expect(el.textContent).toContain('1 video transcript error(s)');
    expect(el.textContent).toContain('Rate-limited lecture');
    expect(el.textContent).toContain('Next retry:');
    expect(el.textContent).toContain(`Next retry: ${formatFriendlyDate(retryAfter)}`);
  });

  it('renders "Next retry:" for a pending video carrying retry_after', async () => {
    const retryAfter = new Date(Date.now() + 7200_000).toISOString();
    const el = await renderChannelsTab([
      {
        video_id: 'vid_pend_1',
        title: 'Queued backoff video',
        transcript_status: 'pending',
        transcript_error: 'temporary network timeout',
        retry_after: retryAfter,
      },
    ]);

    expect(el.textContent).toContain('1 pending video(s) with a last-attempt error');
    expect(el.textContent).toContain('Queued backoff video');
    expect(el.textContent).toContain('Next retry:');
    expect(el.textContent).toContain(`Next retry: ${formatFriendlyDate(retryAfter)}`);
  });

  it('omits "Next retry:" when retry_after is absent', async () => {
    const el = await renderChannelsTab([
      {
        video_id: 'vid_fail_no_retry',
        title: 'Permanent failure video',
        transcript_status: 'captions_disabled',
        transcript_error: 'Captions are disabled',
        retry_after: null,
      },
    ]);

    expect(el.textContent).toContain('Permanent failure video');
    expect(el.textContent).not.toContain('Next retry:');
  });

  it('renders "Retry due (next sync)" when retry_after is already in the past', async () => {
    const pastRetryAfter = '2026-01-01T00:00:00Z';
    const el = await renderChannelsTab([
      {
        video_id: 'vid_live_offline_past',
        title: 'Scheduled live stream waiting for sync',
        transcript_status: 'unavailable',
        transcript_error: 'playability LIVE_STREAM_OFFLINE',
        retry_after: pastRetryAfter,
      },
    ]);

    expect(el.textContent).toContain('Scheduled live stream waiting for sync');
    expect(el.textContent).toContain('Retry due (next sync)');
    expect(el.textContent).not.toContain('Next retry:');
  });
});
