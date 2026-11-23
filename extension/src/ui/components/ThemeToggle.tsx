import React, { useEffect, useState } from 'react';
import { Sun, Moon } from 'lucide-react';
import { Theme, applyTheme, getStoredTheme, storeTheme, subscribeTheme } from '../theme';

/** A real, persisted light/dark switch shared by every instance. Light is default. */
export const ThemeToggle: React.FC<{ compact?: boolean }> = ({ compact = false }) => {
  const [theme, setTheme] = useState<Theme>(() => getStoredTheme());

  useEffect(() => subscribeTheme(setTheme), []);
  useEffect(() => { applyTheme(theme); }, [theme]);

  const toggle = () => storeTheme(theme === 'light' ? 'dark' : 'light');
  const label = theme === 'light' ? 'Switch to dark mode' : 'Switch to light mode';

  return (
    <button
      type="button"
      className={`theme-toggle ${compact ? 'theme-toggle-compact' : ''}`}
      onClick={toggle}
      aria-label={label}
      aria-pressed={theme === 'dark'}
      title={label}
    >
      {theme === 'light' ? <Moon size={compact ? 16 : 18} /> : <Sun size={compact ? 16 : 18} />}
      {!compact && <span>{theme === 'light' ? 'Dark' : 'Light'}</span>}
    </button>
  );
};
