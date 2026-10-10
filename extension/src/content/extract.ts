/**
 * Tweet extraction and inline "Show more" expansion handling.
 */

import { SELECTORS, assertSafeTarget } from './selectors';
import { waitForXNetwork, sleepXOnline, xOnlineNow } from './network';

/** Match the user's expansion label, scoped to this post rather than its quote. */
export function findShowMoreControl(tweetEl: Element): Element | null {
  for (const label of Array.from(tweetEl.querySelectorAll('button,a,[role="button"],span'))) {
    if (!/^show more$/i.test((label.textContent || '').replace(/\s+/g, ' ').trim())) continue;
    const target = label.closest('button,a,[role="button"]') || label;
    if (target !== tweetEl && !tweetEl.contains(target)) continue;
    if (target.closest('[hidden],[aria-hidden="true"]')) continue;
    const style = tweetEl.ownerDocument.defaultView?.getComputedStyle(target);
    if (style?.display === 'none' || style?.visibility === 'hidden') continue;
    const quote = target.closest('[data-testid="quoteTweet"],[role="link"]');
    if (quote && quote !== tweetEl && quote.querySelector(SELECTORS.userName)) continue;
    if (label.closest(SELECTORS.tweetText) && !label.closest('button,a,[role="button"]')) continue;
    return target;
  }
  return null;
}

/** True only for descendants owned by this post, excluding embedded quotes. */
function isOwnPostElement(el: Element, post: Element): boolean {
  for (let parent: Element | null = el; parent && parent !== post; parent = parent.parentElement) {
    if (parent.matches('[data-testid="quoteTweet"]') || (parent.matches('[role="link"]') && parent.querySelector(SELECTORS.userName))) return false;
  }
  return post.contains(el);
}

export function findOwnTweetText(post: Element): Element | undefined {
  return Array.from(post.querySelectorAll(SELECTORS.tweetText)).find(el => isOwnPostElement(el, post));
}

export interface ExtractedTweet {
  tweet_id: string;
  url: string;
  author_id?: string;
  author_handle: string;
  author_name: string;
  raw_text: string;
  clean_text: string;
  timestamp: string | null;
  posted_at: string | null;
  likes: number;
  replies: number;
  reposts: number;
  quote_tweet_id?: string;
  metrics: {
    likes: number;
    replies: number;
    reposts: number;
  };
  reply_to?: string;
  quote_id?: string;
  media: string[];
  hashtags: string[];
  links: string[];
  article_links: string[];
  content_state: 'complete' | 'partial' | 'preview';
}

/**
 * Parses numeric metrics from text strings such as "42", "1.2K", "3M", or aria-labels.
 */
export function parseMetricNumber(rawText: string | null | undefined): number {
  if (!rawText) return 0;
  const match = rawText.match(/([\d,.]+)\s*([KkMmBb])?/);
  if (!match) return 0;

  let num = parseFloat(match[1].replace(/,/g, ''));
  if (isNaN(num)) return 0;

  const suffix = (match[2] || '').toUpperCase();
  if (suffix === 'K') num *= 1_000;
  else if (suffix === 'M') num *= 1_000_000;
  else if (suffix === 'B') num *= 1_000_000_000;

  return Math.round(num);
}

/**
 * Normalizes author handle to always include leading @.
 */
export function normalizeHandle(handle: string): string {
  const trimmed = handle.trim();
  return trimmed.startsWith('@') ? trimmed : `@${trimmed}`;
}

/**
 * Extracts author handle and display name from user container or tweet element.
 */
export function extractAuthor(el: Element): { handle: string; name: string } {
  const userNameEl = el.querySelector(SELECTORS.userName) || el;
  const fullText = userNameEl.textContent || '';

  const handleMatch = fullText.match(/@([A-Za-z0-9_]+)/);
  const handle = handleMatch ? `@${handleMatch[1]}` : '';

  let name = '';
  if (handleMatch && handleMatch.index !== undefined) {
    name = fullText.substring(0, handleMatch.index).trim();
  }
  if (!name) {
    const firstSpan = userNameEl.querySelector('span');
    name = firstSpan?.textContent?.trim() || handle.replace(/^@/, '');
  }

  return { handle, name };
}

/**
 * Extracts full tweet metadata from an article[data-testid="tweet"] element.
 */
export function extractTweet(tweetEl: Element): ExtractedTweet | null {
  const { handle: author_handle, name: author_name } = extractAuthor(tweetEl);
  // Prefer the author's timestamp permalink. Quotes and media can precede it.
  const linksToStatus = Array.from(tweetEl.querySelectorAll('a[href*="/status/"]')).filter(a => isOwnPostElement(a, tweetEl));
  const ownedLinks = linksToStatus.filter(a => {
    const match = a.getAttribute('href')?.match(/\/(\w+)\/status\/(\d+)/);
    return match && `@${match[1]}`.toLowerCase() === author_handle.toLowerCase();
  });
  const linkEl = ownedLinks.find(a => a.querySelector('time')) ||
    ownedLinks.find(a => /\/status\/\d+(?:[?#]|$)/.test(a.getAttribute('href') || '')) ||
    ownedLinks[0] || linksToStatus[0];
  const href = linkEl?.getAttribute('href') || '';
  const statusMatch = href.match(/\/status\/(\d+)/);
  if (!statusMatch) {
    return null;
  }
  const tweet_id = statusMatch[1];
  const statusPath = href.match(/\/([^/]+)\/status\/\d+/)?.[0];
  const url = `https://x.com${statusPath}`;

  // Text content
  const textEl = findOwnTweetText(tweetEl);
  const textCopy = textEl?.cloneNode(true) as Element | undefined;
  // X decorates shortened link labels with an aria-hidden ellipsis; it is
  // not missing tweet prose. Preserve the rest of the full DOM link label.
  textCopy?.querySelectorAll('a span[aria-hidden="true"]').forEach(span => {
    if (/^(…|\.\.\.)$/.test(span.textContent || '')) span.remove();
  });
  const raw_text = textCopy?.textContent || '';
  const clean_text = raw_text.replace(/\s+/g, ' ').trim();

  // Timestamp
  const timeEl = linkEl?.querySelector(SELECTORS.timestamp) ||
    Array.from(tweetEl.querySelectorAll('time')).find(t => !t.closest('[data-testid="quoteTweet"], [role="link"]'));
  const timestamp = timeEl?.getAttribute('datetime') || null;

  // Metrics
  const likeEl = tweetEl.querySelector(SELECTORS.metrics.like);
  const replyEl = tweetEl.querySelector(SELECTORS.metrics.reply);
  const retweetEl = tweetEl.querySelector(SELECTORS.metrics.retweet);

  const likes = parseMetricNumber(likeEl?.getAttribute('aria-label') || likeEl?.textContent);
  const replies = parseMetricNumber(replyEl?.getAttribute('aria-label') || replyEl?.textContent);
  const reposts = parseMetricNumber(retweetEl?.getAttribute('aria-label') || retweetEl?.textContent);

  // Reply target
  let reply_to: string | undefined;
  const replyContext = tweetEl.textContent?.match(/Replying to\s+(@[A-Za-z0-9_]+)/i);
  if (replyContext) {
    reply_to = replyContext[1];
  }

  // Quote tweet ID
  let quote_id: string | undefined;
  const quoteEl = Array.from(tweetEl.querySelectorAll('[data-testid="quoteTweet"],[role="link"]')).find(el => el.matches('[data-testid="quoteTweet"]') || el.querySelector(SELECTORS.userName));
  if (quoteEl) {
    const quoteLink = quoteEl.querySelector('a[href*="/status/"]');
    const quoteMatch = quoteLink?.getAttribute('href')?.match(/\/status\/(\d+)/);
    if (quoteMatch) {
      quote_id = quoteMatch[1];
    }
  }

  // Media URLs
  const media: string[] = [];
  const mediaEls = tweetEl.querySelectorAll(SELECTORS.media);
  mediaEls.forEach((m) => {
    const src = m.getAttribute('src');
    if (src && !src.includes('profile_images') && !src.includes('emoji')) {
      media.push(src);
    }
  });

  // Hashtags
  const hashtags: string[] = [];
  const tagMatches = raw_text.match(/#[A-Za-z0-9_]+/g);
  if (tagMatches) {
    tagMatches.forEach((tag) => {
      if (!hashtags.includes(tag)) hashtags.push(tag);
    });
  }

  // Links
  const links: string[] = [];
  const article_links: string[] = [];
  const anchorEls = tweetEl.querySelectorAll('a[href]');
  anchorEls.forEach((a) => {
    const h = a.getAttribute('href') || '';
    if (h.includes('/article/') || h.includes('/i/article/')) {
      const fullArtUrl = h.startsWith('http') ? h : `https://x.com${h}`;
      if (!article_links.includes(fullArtUrl)) {
        article_links.push(fullArtUrl);
      }
    } else if (
      !h.includes('/status/') &&
      !h.includes('/hashtag/') &&
      !h.startsWith('/') &&
      h.startsWith('http')
    ) {
      if (!links.includes(h)) links.push(h);
    }
  });

  // Check if unexpanded show-more button is currently present or if text is truncated without button
  const hasShowMore = !!findShowMoreControl(tweetEl);
  const isTruncatedNoButton = !hasShowMore && (
    raw_text.endsWith('…') ||
    raw_text.endsWith('...') ||
    tweetEl.getAttribute('data-truncated') === 'true' ||
    (raw_text.length >= 280 && (raw_text.includes('…') || raw_text.includes('...')))
  );
  const content_state: 'complete' | 'partial' = (hasShowMore || isTruncatedNoButton) ? 'partial' : 'complete';

  return {
    tweet_id,
    url,
    author_handle,
    author_name,
    raw_text,
    clean_text,
    timestamp,
    posted_at: timestamp,
    likes, replies, reposts,
    quote_tweet_id: quote_id,
    metrics: { likes, replies, reposts },
    reply_to,
    quote_id,
    media,
    hashtags,
    links,
    article_links,
    content_state,
  };
}

/**
 * Handles inline "Show more" expansion:
 * 1. Checks for button presence.
 * 2. Asserts target is safe (never a prohibited button).
 * 3. Clicks button.
 * 4. Awaits settlement.
 * 5. Verifies stable text growth and removal of the expansion control on the same post.
 * If text expands, returns 'complete'; if button disappears without text growing or mismatch occurs, returns 'partial'.
 */
export async function handleShowMore(
  tweetEl: Element,
  options?: { timeoutMs?: number; cancelled?: () => boolean }
): Promise<{ expanded: boolean; content_state: 'complete' | 'partial' }> {
  const doc = tweetEl.ownerDocument;
  if (!await waitForXNetwork(doc, options?.cancelled)) return { expanded: false, content_state: 'partial' };
  const button = findShowMoreControl(tweetEl);
  if (!button) {
    return { expanded: false, content_state: 'complete' };
  }
  if (options?.cancelled?.()) return { expanded: false, content_state: 'partial' };

  // Safety Assertion: Prohibit clicking like, repost, reply, etc.
  assertSafeTarget(button);

  const textEl = findOwnTweetText(tweetEl);
  const initialLength = textEl?.textContent?.length || 0;
  const initialId = extractTweet(tweetEl)?.tweet_id;

  // Perform safe click
  if (typeof (button as any).click === 'function') {
    (button as HTMLElement).click();
  } else {
    button.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
  }

  const deadline = xOnlineNow(doc) + (options?.timeoutMs ?? 3000);
  let previousText = '';
  while (true) {
    if (!await waitForXNetwork(doc, options?.cancelled)) break;
    if (options?.cancelled?.() || !tweetEl.isConnected ||
        (initialId && extractTweet(tweetEl)?.tweet_id !== initialId)) break;
    const text = findOwnTweetText(tweetEl)?.textContent || '';
    if (text.length > initialLength && !findShowMoreControl(tweetEl)) {
      if (text === previousText) return { expanded: true, content_state: 'complete' };
      previousText = text;
    } else previousText = '';
    if (xOnlineNow(doc) >= deadline) break;
    await sleepXOnline(doc, Math.min(100, deadline - xOnlineNow(doc)), options?.cancelled);
  }

  // Failed expansion or button gone without text growth: keep content_state='partial'
  return { expanded: false, content_state: 'partial' };
}
