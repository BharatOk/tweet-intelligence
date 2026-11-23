// @vitest-environment jsdom
import React, { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, expect, it } from 'vitest';
import { ThemeToggle } from './components/ThemeToggle';
import { AreaChart, BarChart, DonutChart } from './components/Charts';
import { getStoredTheme, storeTheme } from './theme';

afterEach(() => {
  storeTheme('light');
  try { localStorage.clear(); } catch { /* ignore */ }
  delete document.documentElement.dataset.theme;
});

it('toggles between light and dark, persists the choice, and reflects aria-pressed', async () => {
  const container = document.createElement('div');
  document.body.append(container);
  const root = createRoot(container);
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  try {
    await act(async () => root.render(<ThemeToggle />));
    const button = container.querySelector('button')!;
    expect(document.documentElement.dataset.theme).toBe('light');
    expect(button.getAttribute('aria-pressed')).toBe('false');
    expect(button.getAttribute('aria-label')).toBe('Switch to dark mode');

    await act(async () => button.click());
    expect(document.documentElement.dataset.theme).toBe('dark');
    expect(getStoredTheme()).toBe('dark');
    expect(button.getAttribute('aria-pressed')).toBe('true');
    expect(button.getAttribute('aria-label')).toBe('Switch to light mode');

    await act(async () => button.click());
    expect(document.documentElement.dataset.theme).toBe('light');
    expect(getStoredTheme()).toBe('light');
  } finally {
    act(() => root.unmount());
    container.remove();
  }
});

it('keeps two toggle instances in sync', async () => {
  const container = document.createElement('div');
  document.body.append(container);
  const root = createRoot(container);
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  try {
    await act(async () => root.render(<><ThemeToggle /><ThemeToggle /></>));
    const buttons = container.querySelectorAll('button');
    expect(buttons.length).toBe(2);
    await act(async () => buttons[0].click());
    expect(buttons[0].getAttribute('aria-pressed')).toBe('true');
    expect(buttons[1].getAttribute('aria-pressed')).toBe('true');
    expect(buttons[1].textContent).toContain('Light');
  } finally {
    act(() => root.unmount());
    container.remove();
  }
});

it('renders SVG charts with real series values and accessible labels', async () => {
  const container = document.createElement('div');
  document.body.append(container);
  const root = createRoot(container);
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  try {
    await act(async () => root.render(
      <>
        <AreaChart labels={['Jun', 'Jul']} series={[{ name: 'X', color: '#ec4899', values: [3, 7] }]} ariaLabel="Ingestion" />
        <BarChart groups={[{ label: 'boxes', values: [5], colors: ['#8b5cf6'] }]} ariaLabel="LLM" />
        <DonutChart segments={[{ label: 'X', value: 4, color: '#8b5cf6' }]} centerValue="4" ariaLabel="Sources" />
      </>
    ));
    expect(container.querySelectorAll('svg').length).toBe(3);
    expect(container.querySelector('svg[aria-label="Ingestion"]')).not.toBeNull();
    expect(container.querySelector('svg[aria-label="LLM"]')).not.toBeNull();
    expect(container.querySelector('[aria-label="Sources"]')).not.toBeNull();
    expect(container.textContent).toContain('4');
  } finally {
    act(() => root.unmount());
    container.remove();
  }
});
