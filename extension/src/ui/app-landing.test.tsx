// @vitest-environment jsdom
/**
 * The app opens on the brief.
 *
 * The product is the morning paper, not the run dashboard: "I don't want the
 * harness. I want the app." These tests pin the landing route and prove Overview
 * is still one click away for the run controls.
 */
import React, {act} from 'react';
import {createRoot} from 'react-dom/client';
import {afterEach, beforeEach, expect, it, vi} from 'vitest';

const mocks = vi.hoisted(() => ({briefCalls: 0}));

vi.mock('../api', () => ({defaultApiClient: {
  getStatus: async () => ({ok: true, data: {sources: {x: {status: 'idle', items_count: 0, errors: []}}, counters: {}}}),
  getChannels: async () => ({ok: true, data: []}),
  getBrief: async () => {
    mocks.briefCalls++;
    return {ok: true, data: {
      generated_at: '2026-11-18T12:00:00Z', hours: 24, cutoff: '2026-11-17T12:00:00Z',
      mode: 'llm', text: 'rendered text', gaps: [], counts: {articles: 0, posts: 1, quick: 0, threads: 0, videos: 0},
      sections: {articles: [], posts: [{ref: 'tweet:1', url: 'https://x.com/s/status/1', author: '@seller',
        date: '2026-11-18', state: 'complete', summary: 'A stored summary'}], quick: [], threads: [], videos: []},
      edition: {headline: 'Deliverability tightened this week',
        sections: [{title: 'What changed', items: [{text: 'Two agencies lost their domains.', refs: ['tweet:1']}]}]},
    }};
  },
}}));
vi.mock('../outbox', () => ({defaultOutbox: {count: async () => 0}}));

import {FullApp} from './app';

let container: HTMLDivElement;
let root: ReturnType<typeof createRoot>;
const navButton = (label: string) => container.querySelector<HTMLButtonElement>(`button[aria-label="${label}"]`)!;

beforeEach(() => {(globalThis as any).IS_REACT_ACT_ENVIRONMENT = true; window.location.hash = '';});
afterEach(() => {if (root) act(() => root.unmount()); container?.remove(); mocks.briefCalls = 0;});

it('opens on the brief rather than the run dashboard', async () => {
  container = document.createElement('div'); document.body.append(container);
  root = createRoot(container);
  await act(async () => root.render(<FullApp/>));
  expect(mocks.briefCalls).toBe(1);
  expect(container.textContent).toContain('The Brief');
  expect(container.textContent).toContain('Deliverability tightened this week');
  expect(container.textContent).not.toContain('Run now');
});

it('keeps the run controls one click away', async () => {
  container = document.createElement('div'); document.body.append(container);
  root = createRoot(container);
  await act(async () => root.render(<FullApp/>));
  await act(async () => navButton('Overview').click());
  expect(container.textContent).toContain('Run now');
  expect(container.textContent).not.toContain('Deliverability tightened this week');
});

it('honours an explicit #/overview link instead of the brief', async () => {
  window.location.hash = '#/overview';
  container = document.createElement('div'); document.body.append(container);
  root = createRoot(container);
  await act(async () => root.render(<FullApp/>));
  expect(container.textContent).toContain('Run now');
  expect(mocks.briefCalls).toBe(0);
});
