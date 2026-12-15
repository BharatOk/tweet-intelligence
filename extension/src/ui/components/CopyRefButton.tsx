import React, { useState } from 'react';
import { formatFriendlyDate } from '../state';

/** Exact MCP pull handle for an item: tweet:<id> / article:<id> / video:<id> / thread:<id>. */
export function refHandleForItem(item: { kind: string; id: string }): string {
  const prefix = item.kind === 'video' ? 'video' : item.kind === 'article' ? 'article' : item.kind === 'thread' ? 'thread' : 'tweet';
  return `${prefix}:${item.id}`;
}

/** Clipboard payload: MCP ref + author + date metadata (Wave 33). */
export function copyRefText(item: any): string {
  const ref = refHandleForItem(item);
  const author = item.author_handle
    ? (String(item.author_handle).startsWith('@') ? String(item.author_handle) : `@${item.author_handle}`)
    : (item.author_name || item.author || 'unknown');
  const date = formatFriendlyDate(item.published_at || item.collected_at);
  return `${ref} · ${author} · ${date}`;
}

async function clipboardWrite(text: string): Promise<boolean> {
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(text);
      return true;
    }
    throw new Error('clipboard unavailable');
  } catch {
    try {
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      const ok = document.execCommand('copy');
      ta.remove();
      return ok;
    } catch {
      return false;
    }
  }
}

export const CopyRefButton: React.FC<{ item: any; style?: React.CSSProperties }> = ({ item, style }) => {
  const [copied, setCopied] = useState(false);
  const onClick = async (e: React.MouseEvent) => {
    e.stopPropagation();
    const ok = await clipboardWrite(copyRefText(item));
    if (ok) {
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    }
  };
  return (
    <button
      type="button"
      className="btn btn-secondary"
      style={{ minHeight: '28px', padding: '2px 10px', fontSize: '11px', ...style }}
      onClick={onClick}
      aria-label="Copy ref"
    >
      {copied ? 'Copied!' : 'Copy ref'}
    </button>
  );
};
