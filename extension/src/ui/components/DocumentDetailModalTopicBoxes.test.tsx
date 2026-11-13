// @vitest-environment jsdom
import React, {act} from 'react';
import {createRoot, Root} from 'react-dom/client';
import {afterEach, expect, it, vi} from 'vitest';
import {DocumentDetailModal} from './DocumentDetailModal';

let root: Root; let container: HTMLDivElement;
const videoItem = {
  id: 'video1', kind: 'video', title: 'Expert video', source_url: 'https://www.youtube.com/watch?v=video1',
  content_state: 'complete', content_text: 'transcript body', transcript_language: 'en', transcript_is_generated: false,
} as any;
const boxesData = (boxes: any[]) => ({
  ok: true, data: {video_id: 'video1', tracks: [{language: 'en', is_generated: false, status: 'done', chunk_count: 10, boxes}]},
});
async function render(apiBox: any, source = videoItem) {
  container = document.createElement('div'); document.body.append(container);
  root = createRoot(container); (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  const api = {getVideoTopicBoxes: vi.fn().mockResolvedValue(apiBox)} as any;
  await act(async () => root.render(<DocumentDetailModal item={source} api={api} onClose={() => {}}/>));
  return api;
}
afterEach(() => {if (root) act(() => root.unmount()); container?.remove();});

it('renders topic boxes with descriptions and mm:ss ranges', async () => {
  await render(boxesData([{id: 'b1', description: 'Cold email deliverability fixes', unclassified: false, chunk_ids: [0, 1], est_tokens: 120, ranges_ms: [[0, 120000]]}]));
  expect(container.textContent).toContain('TOPIC BOXES');
  expect(container.textContent).toContain('Cold email deliverability fixes');
  expect(container.textContent).toContain('[0:00–2:00]');
  expect(container.textContent).toContain('~120 tokens');
});

it('shows the pending note when no boxes exist yet', async () => {
  await render(boxesData([]));
  expect(container.textContent).toContain('No Topic Boxes yet');
});

it('shows nothing broken when the endpoint is unavailable (old Core)', async () => {
  await render({ok: false, error: {code: 'HTTP_ERROR', message: 'HTTP 404'}});
  expect(container.textContent).toContain('No Topic Boxes yet');
});

it('does not request topic boxes for non-video items', async () => {
  container = document.createElement('div'); document.body.append(container);
  root = createRoot(container); (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  const api = {getVideoTopicBoxes: vi.fn()} as any;
  await act(async () => root.render(<DocumentDetailModal item={{id: 't1', kind: 'tweet', content_state: 'complete', source_url: 'https://x.com/x/status/1', content_text: 'hi'} as any} api={api} onClose={() => {}}/>));
  expect(api.getVideoTopicBoxes).not.toHaveBeenCalled();
  expect(container.textContent).not.toContain('TOPIC BOXES');
});
