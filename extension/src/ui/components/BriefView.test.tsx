// @vitest-environment jsdom
import React, {act} from 'react';
import {createRoot, Root} from 'react-dom/client';
import {afterEach, expect, it, vi} from 'vitest';
import {BriefView} from './BriefView';

let root: Root; let container: HTMLDivElement;
const item = (ref: string, extra: any = {}) => ({
  ref, url: `https://x.com/seller/status/1`, author: '@seller', date: '2026-11-18',
  state: 'complete', summary: 'A stored summary of the post', excerpt: 'The authored excerpt of the post', ...extra,
} as any);
const brief = (extra: any = {}) => ({
  generated_at: '2026-11-18T12:00:00Z', hours: 24, cutoff: '2026-11-17T12:00:00Z',
  mode: 'plain', text: 'rendered text', gaps: [], counts: {articles: 0, posts: 1, quick: 0, threads: 0, videos: 0},
  sections: {articles: [], posts: [item('tweet:1')], quick: [], threads: [], videos: []}, ...extra,
} as any);
const written = (extra: any = {}) => brief({
  mode: 'llm',
  edition: {headline: 'Deliverability tightened this week', sections: [
    {title: 'What changed', items: [{text: 'Two agencies lost their sending domains.', refs: ['tweet:1']}]},
  ]}, ...extra,
});
function apiMock(getBrief: any) { return {getBrief} as any; }
async function render(getBrief: any, coreConnected = true) {
  container = document.createElement('div'); document.body.append(container);
  root = createRoot(container); (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  await act(async () => root.render(<BriefView api={apiMock(getBrief)} coreConnected={coreConnected}/>));
}
const byLabel = (label: string) => container.querySelector<HTMLButtonElement>(`[aria-label="${label}"]`)!;
afterEach(() => {if (root) act(() => root.unmount()); container?.remove();});

it('renders the written edition with a citation that expands to its source', async () => {
  const getBrief = vi.fn().mockResolvedValue({ok: true, data: written()});
  await render(getBrief);
  expect(getBrief).toHaveBeenCalledWith(24, true);
  expect(container.textContent).toContain('Deliverability tightened this week');
  expect(container.textContent).toContain('WHAT CHANGED');
  expect(container.textContent).toContain('Two agencies lost their sending domains.');
  expect(container.textContent).toContain('Post');
  expect(container.textContent).not.toContain('The authored excerpt of the post');
  await act(async () => byLabel('Show tweet:1').click());
  expect(container.textContent).toContain('The authored excerpt of the post');
  expect(container.textContent).toContain('Open source');
  expect(byLabel('Show tweet:1').getAttribute('aria-expanded')).toBe('true');
});

it('drops to the plain edition and says why when the writing model does not answer', async () => {
  const getBrief = vi.fn().mockResolvedValue({ok: true, data: brief({llm_error: 'quota exhausted'})});
  await render(getBrief);
  expect(container.textContent).toContain('PLAIN EDITION');
  expect(container.textContent).toContain('the writing model did not answer (quota exhausted)');
  expect(container.textContent).toContain('WHAT EXPERTS ARE SAYING');
  expect(container.textContent).toContain('@seller');
  expect(container.textContent).toContain('The authored excerpt of the post');
});

it('reports stored-but-incomplete items instead of hiding them', async () => {
  const getBrief = vi.fn().mockResolvedValue({ok: true, data: brief({gaps: ['2 articles stored partial, not complete']})});
  await render(getBrief);
  expect(container.textContent).toContain('1 item stored but not complete');
  expect(container.textContent).toContain('2 articles stored partial, not complete');
});

it('says nothing arrived rather than showing an empty page', async () => {
  const getBrief = vi.fn().mockResolvedValue({ok: true, data: brief({
    sections: {articles: [], posts: [], quick: [], threads: [], videos: []},
    counts: {articles: 0, posts: 0, quick: 0, threads: 0, videos: 0},
  })});
  await render(getBrief);
  expect(container.textContent).toContain('Nothing arrived in this window yet');
});

it('re-requests the brief when the window changes', async () => {
  const getBrief = vi.fn().mockResolvedValue({ok: true, data: written()});
  await render(getBrief);
  const select = container.querySelector<HTMLSelectElement>('#brief-window')!;
  await act(async () => {select.value = '168'; select.dispatchEvent(new Event('change', {bubbles: true}));});
  expect(getBrief).toHaveBeenLastCalledWith(168, true);
});

it('shows the failure and retries it without losing the request', async () => {
  const getBrief = vi.fn()
    .mockResolvedValueOnce({ok: false, error: {code: 'BRIEF_FAILED', message: 'Archive read failed'}})
    .mockResolvedValueOnce({ok: true, data: written()});
  await render(getBrief);
  expect(container.textContent).toContain('Archive read failed');
  await act(async () => byLabel('Refresh the brief').click());
  expect(getBrief).toHaveBeenCalledTimes(2);
  expect(container.textContent).toContain('Deliverability tightened this week');
  expect(container.textContent).not.toContain('Archive read failed');
});

it('shows a thread as its opening post plus what it lands on', async () => {
  const getBrief = vi.fn().mockResolvedValue({ok: true, data: brief({
    counts: {articles: 0, posts: 0, quick: 0, threads: 1, videos: 0},
    sections: {articles: [], posts: [], quick: [], videos: [], threads: [
      item('thread:9', {author: '@expert', members: 12, excerpt: 'The opening post.', payoff: 'The payoff line.'}),
    ]},
  })});
  await render(getBrief);
  expect(container.textContent).toContain('The opening post.');
  expect(container.textContent).toContain('lands on: ');
  expect(container.textContent).toContain('The payoff line.');
  expect(container.textContent).toContain('12 posts');
});

it('ends on one quiet truth line, not a status report', async () => {
  const getBrief = vi.fn().mockResolvedValue({ok: true, data: brief()});
  await render(getBrief);
  expect(container.textContent).toContain('1 item from your sources, assembled');
  expect(container.textContent).not.toContain('read_source');
  expect(container.textContent).not.toContain('Need attention');
});

it('shows the offline hint without asking Core for a brief', async () => {
  const getBrief = vi.fn();
  await render(getBrief, false);
  expect(getBrief).not.toHaveBeenCalled();
  expect(container.textContent).toContain('Core is offline');
});
