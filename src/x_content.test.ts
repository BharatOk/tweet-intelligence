// @vitest-environment jsdom
/**
 * Tweet Intelligence: DOM contract tests for Content Scripts (Packets 4 & 5).
 * These fixture checks do not establish installed traversal or source completeness.
 *
 * Verifies:
 * - Gate 8: Notifications navigation, account check, wrong account rejection, heading check
 * - Gate 9: Rate limit and challenge detection, stall handling, 1-hour bounded guard
 * - Gate 10: Show more expansion verification, failed expansion handling (partial), thread ordering & exhaustion
 * - Gate 11: Article preview vs full body, block parsing, overlap checkpointing
 * - Gate 12: Prohibited action button safety, no Home fallback, no user tab navigation
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { JSDOM } from 'jsdom';
import fs from 'fs';
import path from 'path';

import {
  SELECTORS,
  PROHIBITED_SELECTORS,
  assertSafeTarget,
  isProhibitedElement,
} from '../extension/src/content/selectors';
import {
  extractTweet,
  handleShowMore,
  parseMetricNumber,
  normalizeHandle,
  extractAuthor,
} from '../extension/src/content/extract';
import { extractThread } from '../extension/src/content/threads';
import { extractArticle, parseArticleBlocks } from '../extension/src/content/articles';
import {
  XContentCoordinator,
  detectLoggedInAccount,
  verifyAccountPreflight,
  detectChallengeOrRateLimit,
  verifyPostsHeading,
  findNewPostNotificationLink,
  navigateToTimelineFromNotifications,
  collectTimelineTweets,
  createBatches,
  sendBatchToWorker,
  EXPECTED_X_ACCOUNT,
  RATE_LIMIT_GUARD_DURATION_MS,
} from '../extension/src/content/x';

function loadFixture(filename: string, url: string = 'https://x.com'): JSDOM {
  const fixturePath = path.resolve(__dirname, `../tests/fixtures/x/${filename}`);
  const html = fs.readFileSync(fixturePath, 'utf-8');
  return new JSDOM(html, { url });
}

describe('Packet 4 & 5: Twitter / X Content Scripts & Collection Engine', () => {
  let notificationsDom: JSDOM;
  let timelineDom: JSDOM;
  let threadDom: JSDOM;
  let articleDom: JSDOM;
  let challengeDom: JSDOM;

  beforeEach(() => {
    notificationsDom = loadFixture('notifications.html', 'https://x.com/notifications');
    timelineDom = loadFixture('timeline.html', 'https://x.com/i/timeline');
    threadDom = loadFixture('thread_detail.html', 'https://x.com/OverTimeBharat/status/3001');
    articleDom = loadFixture('article_detail.html', 'https://x.com/i/article/9900001');
    challengeDom = loadFixture('challenge.html', 'https://x.com/i/flow/consent_flow');
  });

  // ====================================================================
  // GATE 8: Notifications navigation, account check, wrong account rejection, heading check
  // ====================================================================
  describe('Gate 8: Notifications, Account Preflight & Timeline Navigation', () => {
    it('detects logged in account handle from navigation', () => {
      const doc = notificationsDom.window.document;
      const account = detectLoggedInAccount(doc);
      expect(account.loggedIn).toBe(true);
      expect(account.handle).toBe('@OverTimeBharat');
    });

    it('approves preflight when handle matches expected account (@OverTimeBharat)', () => {
      const doc = notificationsDom.window.document;
      const result = verifyAccountPreflight(doc, '@OverTimeBharat');
      expect(result.ok).toBe(true);
      expect(result.status).toBe('READY');
      expect(result.currentHandle).toBe('@OverTimeBharat');
    });

    it('rejects preflight with actionable error when different account is logged in', () => {
      const doc = notificationsDom.window.document;
      // Tamper handle to an unauthorized account
      const switcher = doc.querySelector(SELECTORS.accountSwitcher);
      if (switcher) switcher.textContent = '@ImposterAccount';

      const result = verifyAccountPreflight(doc, '@OverTimeBharat');
      expect(result.ok).toBe(false);
      expect(result.status).toBe('WRONG_ACCOUNT');
      expect(result.currentHandle).toBe('@ImposterAccount');
      expect(result.error).toContain('Different X account detected');
      expect(result.error).toContain('expected @OverTimeBharat');
    });

    it('halts preflight when logged out (no profile or switcher present)', () => {
      const emptyDom = new JSDOM('<html><body><div id="root">Logged out page</div></body></html>');
      const result = verifyAccountPreflight(emptyDom.window.document, '@OverTimeBharat');
      expect(result.ok).toBe(false);
      expect(result.status).toBe('NOT_LOGGED_IN');
      expect(result.error).toContain('No active X account detected');
    });

    it('finds unique new post notification link pointing to timeline', () => {
      const doc = notificationsDom.window.document;
      const link = findNewPostNotificationLink(doc);
      expect(link).not.toBeNull();
      expect(link?.getAttribute('href')).toBe('/i/timeline');
    });

    it('navigates from notifications to timeline and asserts safe target before clicking', () => {
      const doc = notificationsDom.window.document;
      const navResult = navigateToTimelineFromNotifications(doc);
      expect(navResult.ok).toBe(true);
      expect(navResult.targetUrl).toBe('/i/timeline');
    });

    it('verifies "Posts" heading on timeline and rejects missing/tampered headings', () => {
      const doc = timelineDom.window.document;
      expect(verifyPostsHeading(doc)).toBe(true);

      const tamperedDom = new JSDOM('<html><body><h2>Home</h2></body></html>');
      expect(verifyPostsHeading(tamperedDom.window.document)).toBe(false);
    });
  });

  // ====================================================================
  // GATE 9: Rate limit and challenge detection, stall handling
  // ====================================================================
  describe('Gate 9: Challenge / Rate Limit Detection & Bounded Guard', () => {
    it('detects Arkose challenge and sets 1-hour bounded guard', () => {
      const doc = challengeDom.window.document;
      const result = detectChallengeOrRateLimit(doc);
      expect(result.detected).toBe(true);
      expect(result.type).toBe('CHALLENGE_REQUIRED');
      expect(result.blockedUntil).toBeGreaterThan(Date.now() + 50 * 60 * 1000);
    });

    it('detects text-based rate limit banners and sets RATE_LIMITED status', () => {
      const dom = new JSDOM('<html><body><div>Rate limit exceeded. Try again later.</div></body></html>');
      const result = detectChallengeOrRateLimit(dom.window.document);
      expect(result.detected).toBe(true);
      expect(result.type).toBe('RATE_LIMITED');
      expect(result.reason).toContain('rate limit exceeded');
    });

    it('coordinator enters bounded 1-hour guard and refuses actions while active', async () => {
      const coordinator = new XContentCoordinator('@OverTimeBharat');
      const challengeDoc = challengeDom.window.document;

      // 1. First run triggers challenge detection
      const preflight1 = await coordinator.runPreflight(challengeDoc);
      expect(preflight1.ok).toBe(false);
      expect(coordinator.isRateLimited()).toBe(true);
      expect(coordinator.getBlockedRemainingMs()).toBeGreaterThan(0);

      // 2. Subsequent runs immediately fail without touching DOM
      const preflight2 = await coordinator.runPreflight(timelineDom.window.document);
      expect(preflight2.ok).toBe(false);
      expect(preflight2.error).toContain('Rate limit guard active');
    });

    it('reports an unverified empty timeline as a bounded failure without throwing', async () => {
      vi.useFakeTimers();
      const emptyTimelineDom = new JSDOM(
        '<html><body><div data-testid="TopNavBar"><h2 role="heading">Posts</h2></div><div data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</div></body></html>',
        {url:'https://x.com/i/timeline',pretendToBeVisual:true}
      );
      Object.defineProperty(emptyTimelineDom.window.document.documentElement,'scrollHeight',{value:50000});
      const scroll=vi.spyOn(emptyTimelineDom.window,'scrollBy').mockImplementation(()=>{});
      const coordinator = new XContentCoordinator('@OverTimeBharat');
      try {
        const pending = coordinator.executeTimelineScrape(emptyTimelineDom.window.document, {
          runId: 'run_stall_test',maxPostsPerRun:2,
        });
        await vi.advanceTimersByTimeAsync(100000);
        const res=await pending;
        expect(res).toMatchObject({ok:false,totalSaved:0,hitOverlap:false,error:expect.stringContaining('source end')});
        expect(scroll).toHaveBeenCalled();
      } finally {
        scroll.mockRestore();
        emptyTimelineDom.window.close();
        vi.useRealTimers();
      }
    });
  });

  // ====================================================================
  // GATE 10: Show more expansion verification, failed expansion handling (partial), thread ordering & exhaustion
  // ====================================================================
  describe('Gate 10: Show More Expansion & Thread Hierarchy', () => {
    it('verifies show-more expansion when text grows', async () => {
      const doc = timelineDom.window.document;
      const tweets = doc.querySelectorAll(SELECTORS.tweet);
      const truncatedTweet = tweets[1]; // 2nd tweet in timeline fixture has show-more

      const showMoreBtn = truncatedTweet.querySelector(SELECTORS.showMore) as HTMLElement;
      const textEl = truncatedTweet.querySelector(SELECTORS.tweetText)!;
      const initialText = textEl.textContent || '';

      // Simulate DOM expansion on click
      showMoreBtn.addEventListener('click', () => {
        textEl.textContent =
          initialText +
          ' [EXPANDED CONTENT: Complete long-form text here continuing for several paragraphs with all crucial context.]';
        showMoreBtn.remove();
      });

      const expansionResult = await handleShowMore(truncatedTweet);
      expect(expansionResult.expanded).toBe(true);
      expect(expansionResult.content_state).toBe('complete');
    });

    it('keeps content_state = "partial" if show-more button click does not grow text', async () => {
      const doc = timelineDom.window.document;
      const tweets = doc.querySelectorAll(SELECTORS.tweet);
      const truncatedTweet = tweets[1];

      // No click listener that grows text -> text remains unchanged
      const expansionResult = await handleShowMore(truncatedTweet);
      expect(expansionResult.expanded).toBe(false);
      expect(expansionResult.content_state).toBe('partial');
    });

    it('extracts thread with strict monotonic ordinals (0, 1, 2...) for same author', () => {
      const doc = threadDom.window.document;
      const thread = extractThread(doc, { rootTweetId: '3001' });

      expect(thread).not.toBeNull();
      expect(thread?.thread_id).toBe('3001');
      expect(thread?.author_handle).toBe('@OverTimeBharat');
      expect(thread?.nodes.length).toBe(3);

      // Verify strict sequential ordinals
      expect(thread?.nodes[0].ordinal).toBe(0);
      expect(thread?.nodes[0].tweet_id).toBe('3001');

      expect(thread?.nodes[1].ordinal).toBe(1);
      expect(thread?.nodes[1].tweet_id).toBe('3002');
      expect(thread?.nodes[1].parent_tweet_id).toBe('3001');

      expect(thread?.nodes[2].ordinal).toBe(2);
      expect(thread?.nodes[2].tweet_id).toBe('3003');
      expect(thread?.nodes[2].parent_tweet_id).toBe('3002');

      // A snapshot cannot establish canonical member verification or source end.
      expect(thread?.exhausted).toBe(false);
      expect(thread?.coverage_state).toBe('partial');
    });

    it('separates 3rd-party context replies from author thread chain', () => {
      const doc = threadDom.window.document;
      const thread = extractThread(doc, { rootTweetId: '3001' });

      expect(thread?.context_replies.length).toBe(1);
      expect(thread?.context_replies[0].author_handle).toBe('@ExternalDev');
      expect(thread?.context_replies[0].tweet_id).toBe('3004');
    });

    it('marks coverage_state = "partial" if thread extraction is interrupted mid-flight', () => {
      const doc = threadDom.window.document;
      const thread = extractThread(doc, { rootTweetId: '3001', isInterrupted: true });

      expect(thread?.coverage_state).toBe('partial');
      expect(thread?.exhausted).toBe(false);
    });
  });

  // ====================================================================
  // GATE 11: Article preview vs full body, block parsing, overlap checkpointing
  // ====================================================================
  describe('Gate 11: Article Extraction & Overlap Checkpointing', () => {
    it('extracts timeline article card as preview only (content_state = preview)', () => {
      const doc = timelineDom.window.document;
      const tweets = doc.querySelectorAll(SELECTORS.tweet);
      const articleTweet = tweets[3]; // 4th tweet contains article card

      const card = articleTweet.querySelector(SELECTORS.articleCard);
      expect(card).not.toBeNull();

      const extracted = extractArticle(card!);
      expect(extracted).not.toBeNull();
      expect(extracted?.title).toBe('The Future of Local-First Intelligence');
      expect(extracted?.content_state).toBe('preview');
      expect(extracted?.article_blocks.length).toBe(0);
    });

    it('extracts full article detail page with structured blocks (content_state = complete)', () => {
      const doc = articleDom.window.document;
      const extracted = extractArticle(doc);

      expect(extracted).not.toBeNull();
      expect(extracted?.title).toBe('The Future of Local-First Intelligence');
      expect(extracted?.author_handle).toBe('@OverTimeBharat');
      expect(extracted?.published_at).toBe('2026-09-15T14:30:00.000Z');
      expect(extracted?.content_state).toBe('complete');

      // Verify block types
      const blocks = extracted?.article_blocks || [];
      expect(blocks.length).toBeGreaterThanOrEqual(5);

      const blockTypes = blocks.map((b) => b.block_type);
      expect(blockTypes).toContain('p');
      expect(blockTypes).toContain('h2');
      expect(blockTypes).toContain('h3');
      expect(blockTypes).toContain('blockquote');

      // Verify quote block
      const quoteBlock = blocks.find((b) => b.block_type === 'blockquote');
      expect(quoteBlock?.content).toContain('Reliability means robustness against real failure modes');
    });

    it('stops timeline collection immediately upon encountering known overlap checkpoint', async () => {
      const doc = timelineDom.window.document;
      const knownCheckpoints = ['999999999999999999'];

      const result = await collectTimelineTweets(doc, knownCheckpoints);

      expect(result.hitOverlap).toBe(true);
      expect(result.overlapId).toBe('999999999999999999');
      // Should collect exactly the 5 preceding tweets before the checkpoint
      expect(result.records.length).toBe(5);

      // Verify the checkpoint tweet itself was not added past the stop condition
      const collectedIds = result.records.map((r) => r.tweet_id);
      expect(collectedIds).not.toContain('999999999999999999');
    });

    it('creates progressive batches of 1-25 records', () => {
      const items = Array.from({ length: 60 }, (_, i) => ({ id: `item_${i}` }));
      const batches = createBatches(items, 25);

      expect(batches.length).toBe(3);
      expect(batches[0].length).toBe(25);
      expect(batches[1].length).toBe(25);
      expect(batches[2].length).toBe(10);
    });
  });

  // ====================================================================
  // GATE 12: Safety verification: prohibited buttons never clicked, no Home fallback, no user tab navigation
  // ====================================================================
  describe('Gate 12: Absolute Safety & Prohibition Enforcements', () => {
    it('throws SAFETY VIOLATION when attempting to click any prohibited selector element', () => {
      const doc = timelineDom.window.document;

      const likeBtn = doc.querySelector('[data-testid="like"]');
      expect(() => assertSafeTarget(likeBtn)).toThrow(/SAFETY VIOLATION/);

      const retweetBtn = doc.querySelector('[data-testid="retweet"]');
      expect(() => assertSafeTarget(retweetBtn)).toThrow(/SAFETY VIOLATION/);

      const replyBtn = doc.querySelector('[data-testid="reply"]');
      expect(() => assertSafeTarget(replyBtn)).toThrow(/SAFETY VIOLATION/);

      const bookmarkBtn = doc.querySelector('[data-testid="bookmark"]');
      expect(() => assertSafeTarget(bookmarkBtn)).toThrow(/SAFETY VIOLATION/);
    });

    it('identifies prohibited elements correctly via isProhibitedElement helper', () => {
      const doc = timelineDom.window.document;

      const likeBtn = doc.querySelector('[data-testid="like"]');
      expect(isProhibitedElement(likeBtn)).toBe(true);

      const showMoreBtn = doc.querySelector(SELECTORS.showMore);
      expect(isProhibitedElement(showMoreBtn)).toBe(false);

      const threadLink = doc.querySelector('.thread-link');
      expect(isProhibitedElement(threadLink)).toBe(false);
    });

    it('refuses execution and does NOT fallback to /home when timeline heading is missing', async () => {
      vi.useFakeTimers();
      const docWithoutPosts = new JSDOM(
        '<html><body><div data-testid="SideNav_AccountSwitcher_Button">@OverTimeBharat</div><h2>Notifications</h2></body></html>'
      ).window.document;

      const coordinator = new XContentCoordinator('@OverTimeBharat');
      const pending = coordinator.executeTimelineScrape(docWithoutPosts, {
        runId: 'run_no_home_fallback',
      });
      try {
        await vi.advanceTimersByTimeAsync(31000);
        const res = await pending;
        expect(res.ok).toBe(false);
        expect(res.error).toContain('Refusing Home fallback');
        expect(docWithoutPosts.defaultView?.location.pathname).not.toBe('/home');
      } finally { vi.useRealTimers(); }
    });

    it('parses numeric metrics correctly across suffixes K, M, B and commas', () => {
      expect(parseMetricNumber('42')).toBe(42);
      expect(parseMetricNumber('1.2K')).toBe(1200);
      expect(parseMetricNumber('3.5M')).toBe(3500000);
      expect(parseMetricNumber('10,450 Likes')).toBe(10450);
      expect(parseMetricNumber('0')).toBe(0);
      expect(parseMetricNumber(null)).toBe(0);
    });
  });
});
