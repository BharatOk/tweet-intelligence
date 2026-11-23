/** Theme ownership for the dashboard. Light is the default presentation. */

export type Theme = 'light' | 'dark';

const STORAGE_KEY = 'ti-theme';
const listeners = new Set<(theme: Theme) => void>();
let current: Theme | null = null;

function readStored(): Theme {
  try {
    if (typeof localStorage !== 'undefined') {
      const value = localStorage.getItem(STORAGE_KEY);
      if (value === 'light' || value === 'dark') return value;
    }
  } catch {
    /* storage can be blocked in some extension contexts */
  }
  return 'light';
}

export function getStoredTheme(): Theme {
  return current ?? readStored();
}

export function applyTheme(theme: Theme): void {
  if (typeof document === 'undefined') return;
  document.documentElement.dataset.theme = theme;
  document.documentElement.style.colorScheme = theme;
}

export function storeTheme(theme: Theme): void {
  current = theme;
  try {
    if (typeof localStorage !== 'undefined') localStorage.setItem(STORAGE_KEY, theme);
  } catch {
    /* ignore */
  }
  listeners.forEach((listener) => listener(theme));
}

/** Subscribe every toggle instance to the same theme change. */
export function subscribeTheme(listener: (theme: Theme) => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

/** Initialise before first paint. Safe to call from any entry point. */
export function initTheme(): Theme {
  const theme = readStored();
  current = theme;
  applyTheme(theme);
  return theme;
}
