/**
 * Tweet Intelligence - Vector 3: X/Twitter Ingestion Engine Stress & Edge Cases.
 *
 * Tests:
 * 1. Inline "Show more" expansion:
 *    - Button click -> wait -> text length increases (success -> complete)
 *    - Button click -> button vanishes -> text length does NOT increase (failure -> content_state="partial")
 *    - Button click -> times out / fails to settle -> content_state="partial"
 *    - Large tweet with no "Show more" button -> content_state="partial"
 * 2. Deep multi-tweet thread trees:
 *    - 15+ tweet thread with strictly monotonic ordinals (0, 1, 2, ...)
 *    - Parent/child traversal
 *    - Separation of 3rd-party replies into context_replies
 *    - Interrupted / truncated thread tracking
 * 3. Long-form X articles:
 *    - 10,000+ word articles with complex block formatting (p, h1, h2, blockquote)
 *    - Chunk staging <= 128 KiB boundaries
 *    - Perfect SHA-256 verification upon reassembly
 * 4. Prohibited actions safety:
 *    - assertSafeTarget() strictly halts on ANY social action click (like, retweet, reply, bookmark, follow, unfollow, send)
 */

import { describe, it, expect } from 'vitest';
import { JSDOM } from 'jsdom';
import crypto from 'crypto';

import {
  SELECTORS,
  PROHIBITED_SELECTORS,
  assertSafeTarget,
  isProhibitedElement,
} from '../../extension/src/content/selectors';
import {
  extractTweet,
  handleShowMore,
} from '../../extension/src/content/extract';
import { extractThread } from '../../extension/src/content/threads';
import { extractArticle, parseArticleBlocks } from '../../extension/src/content/articles';

describe('Vector 3: X/Twitter Ingestion Engine Stress & Edge Cases', () => {

  // ====================================================================
  // 1. Inline "Show More" Expansion Stress
  // ====================================================================
  describe('Inline "Show more" Expansion', () => {
    it('handles button click -> wait -> text grows -> content_state="complete"', async () => {
      const dom = new JSDOM(`
        <article data-testid="tweet">
          <a href="/OverTimeBharat/status/10001">Link</a>
          <div data-testid="User-Name"><span>Bharat</span><span>@OverTimeBharat</span></div>
          <div data-testid="tweetText">This is truncated text...</div>
          <button data-testid="tweet-text-show-more-link">Show more</button>
        </article>
      `);
      const tweetEl = dom.window.document.querySelector('article')!;
      const button = tweetEl.querySelector(SELECTORS.showMore)!;

      // Simulate click expanding text
      button.addEventListener('click', () => {
        const textEl = tweetEl.querySelector(SELECTORS.tweetText)!;
        textEl.textContent = 'This is the full expanded text that grew significantly in size past the truncation boundary.';
        button.remove();
      });

      const result = await handleShowMore(tweetEl, { waitMs: 10 });
      expect(result.expanded).toBe(true);
      expect(result.content_state).toBe('complete');
    });

    it('handles button click -> button vanishes -> text does NOT increase -> content_state="partial"', async () => {
      const dom = new JSDOM(`
        <article data-testid="tweet">
          <a href="/OverTimeBharat/status/10002">Link</a>
          <div data-testid="User-Name"><span>Bharat</span><span>@OverTimeBharat</span></div>
          <div data-testid="tweetText">Truncated text before failed expansion.</div>
          <button data-testid="tweet-text-show-more-link">Show more</button>
        </article>
      `);
      const tweetEl = dom.window.document.querySelector('article')!;
      const button = tweetEl.querySelector(SELECTORS.showMore)!;

      // Simulate click removing button but failing to expand text (e.g. network failure / DOM glitch)
      button.addEventListener('click', () => {
        button.remove();
      });

      const result = await handleShowMore(tweetEl, { waitMs: 10 });
      expect(result.expanded).toBe(false);
      expect(result.content_state).toBe('partial');
    });

    it('handles click settling without growth -> content_state="partial"', async () => {
      const dom = new JSDOM(`
        <article data-testid="tweet">
          <a href="/OverTimeBharat/status/10003">Link</a>
          <div data-testid="User-Name"><span>Bharat</span><span>@OverTimeBharat</span></div>
          <div data-testid="tweetText">Static text that does not expand.</div>
          <button data-testid="tweet-text-show-more-link">Show more</button>
        </article>
      `);
      const tweetEl = dom.window.document.querySelector('article')!;
      // Button click does nothing to text
      const result = await handleShowMore(tweetEl, { waitMs: 10 });
      expect(result.expanded).toBe(false);
      expect(result.content_state).toBe('partial');
    });

    it('marks large tweet with no "Show more" button but ending with ellipsis as content_state="partial"', () => {
      const dom = new JSDOM(`
        <article data-testid="tweet">
          <a href="/OverTimeBharat/status/10004">Link</a>
          <div data-testid="User-Name"><span>Bharat</span><span>@OverTimeBharat</span></div>
          <div data-testid="tweetText">This is a long tweet that was clipped by the timeline view without a show more button present…</div>
        </article>
      `);
      const tweetEl = dom.window.document.querySelector('article')!;
      const extracted = extractTweet(tweetEl);
      expect(extracted).not.toBeNull();
      expect(extracted?.content_state).toBe('partial');
    });
  });

  // ====================================================================
  // 2. Deep Multi-Tweet Thread Trees (15+ Tweets)
  // ====================================================================
  describe('Deep Multi-Tweet Thread Trees', () => {
    it('extracts 15+ tweet thread with monotonic ordinals and context reply separation', () => {
      let articlesHtml = '';
      const author = '@OverTimeBharat';

      // 18 tweets from OverTimeBharat in sequence
      for (let i = 0; i < 18; i++) {
        articlesHtml += `
          <article data-testid="tweet">
            <a href="/OverTimeBharat/status/${20000 + i}">Link</a>
            <div data-testid="User-Name"><span>Bharat</span><span>${author}</span></div>
            <div data-testid="tweetText">Thread post ${i} explaining recursive architecture in detail.</div>
            <time datetime="2026-09-18T10:${i < 10 ? '0' + i : i}:00Z"></time>
          </article>
        `;
      }

      // Intersperse 5 third-party replies
      for (let j = 0; j < 5; j++) {
        articlesHtml += `
          <article data-testid="tweet">
            <a href="/RandomUser${j}/status/${30000 + j}">Link</a>
            <div data-testid="User-Name"><span>Random User ${j}</span><span>@RandomUser${j}</span></div>
            <div data-testid="tweetText">Third party question or reply ${j}.</div>
            <time datetime="2026-09-18T11:00:00Z"></time>
          </article>
        `;
      }

      const dom = new JSDOM(`<div>${articlesHtml}</div>`);
      const container = dom.window.document.body;

      const thread = extractThread(container, { rootTweetId: '20000' });
      expect(thread).not.toBeNull();
      expect(thread?.total_nodes).toBe(18);
      expect(thread?.author_handle).toBe('@OverTimeBharat');
      expect(thread?.context_replies.length).toBe(5);
      expect(thread?.coverage_state).toBe('partial');
      expect(thread?.exhausted).toBe(false);

      // Verify strictly monotonic ordinals (0, 1, 2, ... 17)
      for (let k = 0; k < thread!.nodes.length; k++) {
        const node = thread!.nodes[k];
        expect(node.ordinal).toBe(k);
        if (k === 0) {
          expect(node.tweet_id).toBe('20000');
          expect(node.parent_tweet_id).toBeUndefined();
        } else {
          expect(node.tweet_id).toBe(String(20000 + k));
          expect(node.parent_tweet_id).toBe(String(20000 + k - 1));
        }
      }

      // Verify third-party replies are separated
      expect(thread?.context_replies[0].author_handle).toBe('@RandomUser0');
      expect(thread?.context_replies[4].author_handle).toBe('@RandomUser4');
    });

    it('marks thread coverage_state="partial" and exhausted=false when interrupted', () => {
      const dom = new JSDOM(`
        <div>
          <article data-testid="tweet">
            <a href="/OverTimeBharat/status/25000">Link</a>
            <div data-testid="User-Name"><span>Bharat</span><span>@OverTimeBharat</span></div>
            <div data-testid="tweetText">Root tweet of interrupted thread</div>
          </article>
          <article data-testid="tweet">
            <a href="/OverTimeBharat/status/25001">Link</a>
            <div data-testid="User-Name"><span>Bharat</span><span>@OverTimeBharat</span></div>
            <div data-testid="tweetText">Child tweet before scroll cutoff</div>
          </article>
        </div>
      `);
      const thread = extractThread(dom.window.document.body, { isInterrupted: true });
      expect(thread).not.toBeNull();
      expect(thread?.coverage_state).toBe('partial');
      expect(thread?.exhausted).toBe(false);
      expect(thread?.nodes.length).toBe(2);
    });
  });

  // ====================================================================
  // 3. Long-Form X Articles (10,000+ Words & Chunk Staging)
  // ====================================================================
  describe('Long-Form X Articles & Chunk Staging', () => {
    it('parses 10,000+ word article with p, h1, h2, blockquote blocks', () => {
      const sampleParagraph = 'Antigravity intelligence architecture enables robust local-first autonomous execution with bounded verification. '.repeat(10); // ~110 words
      let blocksHtml = '';

      // Generate 100 blocks (~11,000 words)
      for (let i = 0; i < 100; i++) {
        if (i % 20 === 0) {
          blocksHtml += `<h1>Section Heading Level 1 - Chapter ${i / 20}</h1>`;
        } else if (i % 10 === 0) {
          blocksHtml += `<h2>Sub-Section Heading Level 2 - Part ${i / 10}</h2>`;
        } else if (i % 7 === 0) {
          blocksHtml += `<blockquote>"Reliability means robustness against real failure modes." - Principle ${i}</blockquote>`;
        } else {
          blocksHtml += `<p>Paragraph ${i}: ${sampleParagraph}</p>`;
        }
      }

      const dom = new JSDOM(`
        <div class="x-article-root">
          <div data-testid="User-Name"><span>Bharat</span><span>@OverTimeBharat</span></div>
          <h1 data-testid="article-title">Comprehensive 10,000+ Word Treatise on Autonomous Systems</h1>
          <time datetime="2026-09-18T08:00:00Z"></time>
          <div data-testid="article-body">
            ${blocksHtml}
          </div>
        </div>
      `, { url: 'https://x.com/i/article/88888888' });

      const extracted = extractArticle(dom.window.document);
      expect(extracted).not.toBeNull();
      expect(extracted?.content_state).toBe('complete');
      expect(extracted?.article_blocks.length).toBe(100);
      expect(extracted?.total_characters).toBeGreaterThan(60000);

      // Verify block types preserved
      const blockTypes = new Set(extracted?.article_blocks.map(b => b.block_type));
      expect(blockTypes.has('p')).toBe(true);
      expect(blockTypes.has('h1')).toBe(true);
      expect(blockTypes.has('h2')).toBe(true);
      expect(blockTypes.has('blockquote')).toBe(true);

      // Verify chunk staging simulation: chunking <= 128 KiB
      const fullText = extracted!.content_text;
      const fullBytes = Buffer.from(fullText, 'utf-8');
      const expectedSha = crypto.createHash('sha256').update(fullBytes).digest('hex');

      const MAX_CHUNK_SIZE = 128 * 1024; // 128 KiB
      expect(fullBytes.length).toBeLessThan(MAX_CHUNK_SIZE * 5); // Verify sized appropriately

      const chunks: Buffer[] = [];
      for (let offset = 0; offset < fullBytes.length; offset += MAX_CHUNK_SIZE) {
        chunks.push(fullBytes.subarray(offset, offset + MAX_CHUNK_SIZE));
      }

      // Reassemble and verify SHA-256
      const reassembled = Buffer.concat(chunks);
      const computedSha = crypto.createHash('sha256').update(reassembled).digest('hex');
      expect(computedSha).toBe(expectedSha);
      expect(reassembled.toString('utf-8')).toBe(fullText);
    });
  });

  // ====================================================================
  // 4. Prohibited Actions Safety (Strict Gate 12)
  // ====================================================================
  describe('Prohibited Actions Safety (assertSafeTarget)', () => {
    it('strictly throws SAFETY VIOLATION on any social action button', () => {
      const prohibitedFixtures = [
        '<button data-testid="like">Like</button>',
        '<button data-testid="unlike">Unlike</button>',
        '<button data-testid="retweet">Repost</button>',
        '<button data-testid="unretweet">Undo Repost</button>',
        '<button data-testid="reply">Reply</button>',
        '<button data-testid="bookmark">Bookmark</button>',
        '<button data-testid="removeBookmark">Remove Bookmark</button>',
        '<button data-testid="userFollow">Follow</button>',
        '<button data-testid="userUnfollow">Unfollow</button>',
        '<button data-testid="sendDM">Send DM</button>',
        '<button data-testid="tweetButton">Post</button>',
        '<div aria-label="Like this post">❤️</div>',
        '<div aria-label="Repost">🔁</div>',
        '<div aria-label="Follow @Bharat">Follow</div>',
        '<div aria-label="Send via Direct Message">Direct Message</div>',
      ];

      for (const html of prohibitedFixtures) {
        const dom = new JSDOM(html);
        const el = dom.window.document.body.firstElementChild!;
        expect(isProhibitedElement(el)).toBe(true);
        expect(() => assertSafeTarget(el)).toThrowError(/SAFETY VIOLATION/);
      }
    });

    it('strictly throws SAFETY VIOLATION on null or undefined element', () => {
      expect(() => assertSafeTarget(null)).toThrowError(/Cannot click null or undefined/);
    });

    it('allows safe navigation and reading elements', () => {
      const safeFixtures = [
        '<button data-testid="tweet-text-show-more-link">Show more</button>',
        '<a href="/OverTimeBharat/status/123" role="link">View post</a>',
        '<div data-testid="tweetText">Readable text content</div>',
        '<div data-testid="AppTabBar_Profile_Link">Profile</div>',
      ];

      for (const html of safeFixtures) {
        const dom = new JSDOM(html);
        const el = dom.window.document.body.firstElementChild!;
        expect(isProhibitedElement(el)).toBe(false);
        expect(() => assertSafeTarget(el)).not.toThrow();
      }
    });
  });
});
