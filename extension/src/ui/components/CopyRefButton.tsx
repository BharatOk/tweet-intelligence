import React, { useState } from 'react';
import { formatFriendlyDate } from '../state';

/** Exact MCP pull handle for an item: tweet:<id> / article:<id> / youtube:<id> / thread:<id>. */
export function refHandleForItem(item: { kind?: string; id?: string; ref?: string }): string {
  if (item.ref && item.ref.includes(':')) return item.ref;
  const prefix =
    item.kind === 'video' || item.kind === 'youtube'
      ? 'youtube'
      : item.kind === 'article'
        ? 'article'
        : item.kind === 'thread'
          ? 'thread'
          : 'tweet';
  return `${prefix}:${item.id || ''}`;
}

/** Clipboard payload: MCP ref + author + date metadata (Wave 33). */
export function copyRefText(item: any): string {
  const ref = refHandleForItem(item);
  const rawHandle = item.author_handle || item.handle;
  const author = rawHandle
    ? (String(rawHandle).startsWith('@') ? String(rawHandle) : `@${rawHandle}`)
    : (item.author_name || item.channel || item.author || 'unknown');
  const dateRaw = item.published_at || item.collected_at;
  if (dateRaw) {
    return `${ref} · ${author} · ${formatFriendlyDate(dateRaw)}`;
  }
  return `${ref} · ${author}`;
}

export async function clipboardWrite(text: string): Promise<boolean> {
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
