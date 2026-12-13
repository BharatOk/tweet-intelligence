/**
 * DOM selectors and safety constraints for Twitter / X content scripts.
 *
 * D-102 note (2026-11-23): dead/unused keys were removed so they cannot mislead
 * future edits. Their live equivalents are inline literals in production and
 * must be updated there:
 *   - notification -> x.ts (findNewPostNotificationLink, notification-card selector)
 *   - quoteTweet   -> extract.ts ('[data-testid="quoteTweet"]' literals)
 *   - threadLink / userAvatar / metrics.bookmark -> no live production usage.
 */

export const SELECTORS = {
  tweet: 'article[data-testid="tweet"], div[role="article"][aria-labelledby]:not([data-slot="embedded-tweet-frame"] *), main article:not([role="none"]):not([role="link"] article):not([data-slot="embedded-tweet-frame"] article):not([data-testid="quoteTweet"] article):not([role="article"] article)',
  tweetText: '[data-testid="tweetText"], [id$="-text"]',
  showMore: '[data-testid="tweet-text-show-more-link"]',
  articleCard: '[data-testid="card.wrapper"], [data-testid="card.layoutLarge.detail"], [data-testid="article-card"]',
  articlePreview: '[data-testid="article-cover-image"], a[href*="/article/"]:not([href*="/media/"])',
  articleRoot: '[data-testid="twitterArticleReadView"], article[data-testid="article"], [data-testid="article-container"], .x-article-root',
  articleTitle: '[data-testid="twitter-article-title"], [data-testid="article-title"], .article-title, h1',
  articleBody: '[data-testid="longformRichTextComponent"], [data-testid="article-body"], .article-content',
  userName: '[data-testid="User-Name"], [id$="-author"]',
  // Stable testid first; ARIA label is an independent signal that survives a
  // testid rename (live X switcher exposes aria-label="Account menu").
  accountSwitcher: '[data-testid="SideNav_AccountSwitcher_Button"], button[aria-label="Account menu" i]',
  // The own-profile href is the canonical identity signal. Live X gives the
  // link aria-label="Profile" and href="/OverTimeBharat"; keep both paths so a
  // single selector rename cannot make preflight declare NOT_LOGGED_IN.
  profileLink: '[data-testid="AppTabBar_Profile_Link"], a[aria-label="Profile" i][href^="/"], a[aria-label="Profile" i][href^="http"]',
  postsHeading: '[data-testid="TopNavBar"] h2[role="heading"], h2[role="heading"], div[role="heading"], main h2:not(.sr-only)',
  timestamp: 'time, [id$="-time"]',
  media: '[data-testid="tweetPhoto"] img, [id$="-attachments"] img, video',
  metrics: {
    like: '[data-testid="like"], [data-testid="unlike"]',
    reply: '[data-testid="reply"]',
    retweet: '[data-testid="retweet"], [data-testid="unretweet"]',
  },
  challenge: [
    '[data-testid="challenge"]',
    '[data-testid="challenge-container"]',
    '#arkoseframe',
    '#arkose-iframe-container',
    'iframe[src*="arkose"]',
    'iframe[title*="Challenge"]',
  ],
} as const;

export const PROHIBITED_SELECTORS = [
  '[data-testid="like"]',
  '[data-testid="unlike"]',
  '[data-testid="retweet"]',
  '[data-testid="unretweet"]',
  '[data-testid="reply"]',
  '[data-testid="bookmark"]',
  '[data-testid="removeBookmark"]',
  '[data-testid*="follow"]',
  '[data-testid*="Follow"]',
  '[data-testid*="unfollow"]',
  '[data-testid*="Unfollow"]',
  '[data-testid="sendDM"]',
  '[data-testid="tweetButton"]',
  '[data-testid="tweetButtonInline"]',
  '[aria-label*="Like" i]',
  '[aria-label*="Liked" i]',
  '[aria-label*="Repost" i]',
  '[aria-label*="Retweet" i]',
  '[aria-label*="Reply" i]',
  '[aria-label*="Bookmark" i]',
  '[aria-label*="Follow" i]',
  '[aria-label*="Send" i]',
  '[aria-label*="Share" i]',
] as const;

/**
 * Checks if a DOM element or any of its ancestors match any prohibited selector.
 */
export function isProhibitedElement(el: Element | null): boolean {
  if (!el) return false;

  const testId = (el.getAttribute('data-testid') || '').toLowerCase();
  const engagementAction = (el.getAttribute('data-engagement-action') || '').toLowerCase();
  const ariaLabel = (el.getAttribute('aria-label') || '').toLowerCase();

  const isBlocked = (tid: string, aria: string, eng: string = '') => {
    return (
      tid === 'like' ||
      tid === 'unlike' ||
      tid === 'retweet' ||
      tid === 'unretweet' ||
      tid === 'reply' ||
      tid === 'bookmark' ||
      tid === 'removebookmark' ||
      tid.includes('follow') ||
      tid === 'senddm' ||
      tid === 'tweetbutton' ||
      tid === 'tweetbuttoninline' ||
      eng === 'like' ||
      eng === 'unlike' ||
      eng === 'retweet' ||
      eng === 'unretweet' ||
      eng === 'reply' ||
      eng === 'bookmark' ||
      eng === 'removebookmark' ||
      eng === 'share' ||
      aria.includes('like') ||
      aria.includes('repost') ||
      aria.includes('retweet') ||
      aria.includes('reply') ||
      aria.includes('bookmark') ||
      aria.includes('follow') ||
      aria.includes('send') ||
      aria.includes('share')
    );
  };

  if (isBlocked(testId, ariaLabel, engagementAction)) {
    return true;
  }

  for (const selector of PROHIBITED_SELECTORS) {
    try {
      if (el.matches(selector) || el.closest(selector)) {
        return true;
      }
    } catch {
      // Ignore syntax errors in unsupported selectors
    }
  }

  let curr: Element | null = el.parentElement;
  while (curr) {
    const pTid = (curr.getAttribute('data-testid') || '').toLowerCase();
    const pEng = (curr.getAttribute('data-engagement-action') || '').toLowerCase();
    const pAria = (curr.getAttribute('aria-label') || '').toLowerCase();
    if (isBlocked(pTid, pAria, pEng)) {
      return true;
    }
    curr = curr.parentElement;
  }

  return false;
}

/**
 * Asserts that a target DOM element is safe to click.
 * Strictly guarantees that likes, bookmarks, reposts, follows, replies, and sends are never clicked.
 */
export function assertSafeTarget(el: Element | null): void {
  if (!el) {
    throw new Error('SAFETY VIOLATION: Cannot click null or undefined element');
  }

  if (isProhibitedElement(el)) {
    const tagName = el.tagName;
    const testId = el.getAttribute('data-testid') || '';
    const ariaLabel = el.getAttribute('aria-label') || '';
    throw new Error(
      `SAFETY VIOLATION: Refusing to click prohibited social action element <${tagName} data-testid="${testId}" aria-label="${ariaLabel}">`
    );
  }
}
