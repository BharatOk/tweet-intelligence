/**
 * Thread traversal and extraction on conversation detail pages.
 */

import { SELECTORS } from './selectors';
import { extractTweet, ExtractedTweet, normalizeHandle } from './extract';

export interface ThreadNode {
  tweet_id: string;
  parent_tweet_id?: string;
  ordinal: number;
  author_handle: string;
  author_name: string;
  text: string;
  url: string;
  timestamp: string | null;
}

export interface ExtractedThread {
  thread_id: string;
  author_handle: string;
  author_name: string;
  nodes: ThreadNode[];
  context_replies: ExtractedTweet[];
  coverage_state: 'complete' | 'partial';
  exhausted: boolean;
  total_nodes: number;
}

/** Build the observed authored prefix, never author replies to other people.
 * Parent IDs remain unknown unless the source supplied them; position is not
 * evidence that a post replies to its immediately preceding member.
 */
export function buildObservedThread(items: ExtractedTweet[], requestedId: string, sourceEndObserved: boolean) {
  const requestedIndex = items.findIndex(item => item.tweet_id === requestedId);
  if (requestedIndex < 0) return null;
  const author = items[requestedIndex].author_handle.toLowerCase();
  let start = requestedIndex;
  while (start > 0 && items[start - 1].author_handle.toLowerCase() === author) start--;
  const authored: ExtractedTweet[] = [];
  const context: ExtractedTweet[] = [];
  let inContext = false;
  for (const item of items.slice(start)) {
    if (item.author_handle.toLowerCase() !== author) inContext = true;
    if (inContext) context.push(item);
    else authored.push(item);
  }
  const root = authored[0];
  return {
    kind: 'thread' as const,
    thread_id: root.tweet_id,
    root_tweet_id: root.tweet_id,
    author_handle: root.author_handle,
    author_name: root.author_name,
    tweet_ids: authored.map(item => item.tweet_id),
    members: authored.map((item, ordinal) => ({
      ...item, text: item.clean_text, ordinal, parent_tweet_id: null,
      relation: 'same_author_reply', verification: 'observed',
    })),
    context_replies: context,
    coverage_state: 'partial',
    coverage: { source_end_observed: sourceEndObserved, member_detail_verified: false },
  };
}

/** Insert newly mounted IDs between the neighbors observed in this snapshot.
 * Lazy loading can add an earlier continuation after a later reply was seen.
 */
export function mergeObservedOrder(order: string[], snapshot: string[]): boolean {
  let conflict = false;
  for (let index = 0; index < snapshot.length; index++) {
    const id = snapshot[index];
    const previous = snapshot[index - 1];
    if (!order.includes(id)) {
      const next = snapshot.slice(index + 1).find(nextId => order.includes(nextId));
      if (previous && order.includes(previous)) order.splice(order.indexOf(previous) + 1, 0, id);
      else if (next) order.splice(order.indexOf(next), 0, id);
      else order.push(id);
    }
    if (previous && order.indexOf(previous) >= order.indexOf(id)) conflict = true;
  }
  return !conflict;
}

/**
 * Traverses conversation container, extracts root tweet and strictly ordered
 * same-author continuation nodes (ordinals 0, 1, 2...), separates 3rd-party context replies,
 * and verifies exhaustion.
 */
export function extractThread(
  container: Element | Document,
  options?: {
    expectedAuthor?: string;
    rootTweetId?: string;
    isInterrupted?: boolean;
  }
): ExtractedThread | null {
  const tweetEls = Array.from(container.querySelectorAll(SELECTORS.tweet));
  if (tweetEls.length === 0) {
    return null;
  }

  // 1. Resolve root tweet
  let rootEl: Element | undefined;
  if (options?.rootTweetId) {
    rootEl = tweetEls.find((el) => {
      const link = el.querySelector('a[href*="/status/"]');
      return link?.getAttribute('href')?.includes(`/status/${options.rootTweetId}`);
    });
  }
  if (!rootEl) {
    rootEl = tweetEls[0];
  }

  const rootExtracted = extractTweet(rootEl);
  if (!rootExtracted) {
    return null;
  }

  const authorHandle = rootExtracted.author_handle;
  const authorName = rootExtracted.author_name;
  const rootTweetId = rootExtracted.tweet_id;

  const normalizedAuthor = normalizeHandle(authorHandle).toLowerCase();

  // Root node gets ordinal 0
  const nodes: ThreadNode[] = [
    {
      tweet_id: rootTweetId,
      ordinal: 0,
      author_handle: authorHandle,
      author_name: authorName,
      text: rootExtracted.clean_text,
      url: rootExtracted.url,
      timestamp: rootExtracted.timestamp,
    },
  ];

  const contextReplies: ExtractedTweet[] = [];
  let previousNodeId = rootTweetId;

  // 2. Walk remaining tweets in the conversation
  const rootIndex = tweetEls.indexOf(rootEl);
  const remainingEls = tweetEls.slice(rootIndex + 1);

  for (const el of remainingEls) {
    const item = extractTweet(el);
    if (!item) continue;

    const itemAuthor = normalizeHandle(item.author_handle).toLowerCase();

    // Check if same-author continuation
    if (itemAuthor === normalizedAuthor) {
      nodes.push({
        tweet_id: item.tweet_id,
        parent_tweet_id: previousNodeId,
        ordinal: nodes.length,
        author_handle: item.author_handle,
        author_name: item.author_name,
        text: item.clean_text,
        url: item.url,
        timestamp: item.timestamp,
      });
      previousNodeId = item.tweet_id;
    } else {
      // 3rd-party context reply
      contextReplies.push(item);
    }
  }

  // 3. Exhaustion & coverage state
  // Check if interrupted or truncated
  const isInterrupted = options?.isInterrupted ?? false;
  const coverage_state: 'complete' | 'partial' = isInterrupted ? 'partial' : 'complete';
  const exhausted = !isInterrupted;

  return {
    thread_id: rootTweetId,
    author_handle: authorHandle,
    author_name: authorName,
    nodes,
    context_replies: contextReplies,
    coverage_state,
    exhausted,
    total_nodes: nodes.length,
  };
}
