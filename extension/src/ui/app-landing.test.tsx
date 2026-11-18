// @vitest-environment jsdom
/**
 * The app opens on the run dashboard, not on a generated paper.
 *
 * D-059: "I do not want an automated daily brief. That's wrong." The brief was
 * the landing route and its own nav item; it is gone. These tests pin the new
 * landing route and prove no brief request is ever made by the shell.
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
    return {ok: false, error: {code: 'GONE', message: 'the brief was removed', retryable: false}};
  },
}}));
vi.mock('../outbox', () => ({defaultOutbox: {count: async () => 0}}));

import {FullApp} from './app';

let container: HTMLDivElement;
let root: ReturnType<typeof createRoot>;
const navButton = (label: string) => container.querySelector<HTMLButtonElement>(`button[aria-label="${label}"]`)!;

beforeEach(() => {(globalThis as any).IS_REACT_ACT_ENVIRONMENT = true; window.location.hash = '';});
afterEach(() => {if (root) act(() => root.unmount()); container?.remove(); mocks.briefCalls = 0;});

it('opens on the run dashboard', async () => {
  container = document.createElement('div'); document.body.append(container);
  root = createRoot(container);
  await act(async () => root.render(<FullApp/>));
  expect(container.textContent).toContain('Run now');
  expect(mocks.briefCalls).toBe(0);
});

it('has no brief route or nav item left', async () => {
  container = document.createElement('div'); document.body.append(container);
  root = createRoot(container);
  await act(async () => root.render(<FullApp/>));
  expect(container.querySelector('button[aria-label="Brief"]')).toBeNull();
  expect(container.textContent).not.toContain('The Brief');
  expect(mocks.briefCalls).toBe(0);
});

it('honours an explicit #/overview link', async () => {
  window.location.hash = '#/overview';
  container = document.createElement('div'); document.body.append(container);
  root = createRoot(container);
  await act(async () => root.render(<FullApp/>));
  expect(container.textContent).toContain('Run now');
  expect(mocks.briefCalls).toBe(0);
});

it('sends an unknown or legacy #/brief link to the dashboard', async () => {
  window.location.hash = '#/brief';
  container = document.createElement('div'); document.body.append(container);
  root = createRoot(container);
  await act(async () => root.render(<FullApp/>));
  expect(container.textContent).toContain('Run now');
  expect(mocks.briefCalls).toBe(0);
  expect(container.querySelector('button[aria-label="Overview"]')!.className).toContain('active');
});
