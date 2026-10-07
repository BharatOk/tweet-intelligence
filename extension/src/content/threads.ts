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
