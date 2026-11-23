/**
 * X Article extraction and structured block parsing.
 */

import { SELECTORS } from './selectors';
import { extractAuthor } from './extract';

export interface ArticleBlock {
  id: string;
  block_type: 'p' | 'h1' | 'h2' | 'h3' | 'blockquote' | 'li' | 'unknown';
  ordered?: boolean;
  content: string;
}

export interface ExtractedArticle {
  article_id: string;
  url: string;
  title: string;
  author_handle: string;
  author_name: string;
  published_at?: string;
  article_blocks: ArticleBlock[];
  content_text: string;
  content_state: 'complete' | 'preview' | 'partial';
  total_characters: number;
}

/**
 * Detects whether a list item is ordered, preferring the stable structural
 * signal (<ol> ancestor) over X's volatile generated class (D-102 last resort).
 */
function isOrderedListItem(node: Element): boolean {
  const list = node.closest('ol, ul, [role="list"]');
  if (list) return list.tagName.toLowerCase() === 'ol';
  // LAST RESORT: only consulted when no list ancestor exists. ARIA has no
  // distinct "ordered list" role, so a class is the only remaining signal.
  const cls = typeof node.className === 'string' ? node.className : '';
  return cls.includes('longform-ordered-list-item');
}

/**
 * Classifies an article block using signals ranked by durability (D-102):
 *   1. semantic HTML tags   (p / h1 / h2 / h3 / blockquote)
 *   2. ARIA roles + aria-level (role=heading/blockquote/listitem)
 *   3. X's volatile generated CSS classes — LAST RESORT only.
 * Stable signals are returned immediately, so a volatile class can never
 * override a semantic tag or ARIA role that contradicts it.
 */
function detectBlockType(node: Element): Pick<ArticleBlock, 'block_type' | 'ordered'> {
  const tag = node.tagName.toLowerCase();

  // 1) Semantic tags — most stable, least prone to X markup changes.
  if (tag === 'p' || tag === 'h1' || tag === 'h2' || tag === 'h3' || tag === 'blockquote') {
    return { block_type: tag };
  }

  // 2) ARIA roles — stable, author-supplied accessibility signals.
  const role = (node.getAttribute('role') || '').toLowerCase();
  if (role === 'heading') {
    const level = (node.getAttribute('aria-level') || '').trim();
    if (level === '1') return { block_type: 'h1' };
    if (level === '3') return { block_type: 'h3' };
    return { block_type: 'h2' }; // heading with missing/unknown level defaults to h2
  }
  if (role === 'blockquote') return { block_type: 'blockquote' };
  if (role === 'listitem' || tag === 'li' || !!node.closest('ol, ul, [role="list"]')) {
    return { block_type: 'li', ordered: isOrderedListItem(node) };
  }

  // 3) LAST RESORT — X's volatile generated classes. These rename often; they
  //    are used only when no stable semantic/ARIA/list signal was found, and
  //    they are never allowed to override the signals above.
  const cls = typeof node.className === 'string' ? node.className : '';
  if (cls.includes('longform-header-one')) return { block_type: 'h1' };
  if (cls.includes('longform-header-two')) return { block_type: 'h2' };
  if (cls.includes('longform-header-three')) return { block_type: 'h3' };
  if (cls.includes('longform-blockquote')) return { block_type: 'blockquote' };
  if (/longform-(un)?ordered-list-item/.test(cls)) {
    return { block_type: 'li', ordered: cls.includes('longform-ordered-list-item') };
  }

  return { block_type: 'p' };
}

/**
 * Parses structured blocks (paragraphs, headings, blockquotes) from a container.
 */
export function parseArticleBlocks(bodyEl: Element): ArticleBlock[] {
  const blocks: ArticleBlock[] = [];
  const draftBlocks = bodyEl.querySelectorAll('[data-block="true"]');
  // Fallback query also includes ARIA-role blocks and list items so the
  // semantic/ARIA paths work even when X drops the data-block attribute.
  const candidateNodes = draftBlocks.length
    ? draftBlocks
    : bodyEl.querySelectorAll('p, h1, h2, h3, blockquote, li, [role="heading"], [role="blockquote"], [role="listitem"]');

  candidateNodes.forEach((node, idx) => {
    const code = node.querySelector('pre code');
    const authored = Array.from(node.querySelectorAll('[data-text="true"]'));
    const imageDescriptions = Array.from(node.querySelectorAll('img[alt]')).map(image => image.getAttribute('alt')?.trim()).filter(Boolean);
    const videoDescriptions = Array.from(node.querySelectorAll('video[aria-label]')).map(video => video.getAttribute('aria-label')?.trim()).filter(Boolean);
    const mediaDescriptions = videoDescriptions.length ? videoDescriptions : imageDescriptions;
    const text = (code?.textContent ?? (authored.length ? authored.map(span => span.textContent || '').join('') :
      mediaDescriptions.length ? mediaDescriptions.join('\n') : node.textContent))?.trim() || '';
    if (!text) return;

    const detected = detectBlockType(node);
    blocks.push({
      id: `block_${idx}`,
      block_type: detected.block_type,
      content: text,
      ...(detected.block_type === 'li' ? { ordered: detected.ordered ?? false } : {}),
    });
  });

  return blocks;
}

/**
 * Extracts article content from an article page or an article preview card.
 * Full article requires body presence with structured blocks.
 * If only card preview is available, marks content_state='preview'.
 */
export function extractArticle(
  container: Element | Document,
  fallbackUrl?: string
): ExtractedArticle | null {
  // Check if container is an article card (timeline preview)
  const hasMatches = typeof (container as any).matches === 'function';
  const isCard =
    hasMatches &&
    ((container as Element).matches(SELECTORS.articleCard) ||
      (container as Element).closest(SELECTORS.articleCard) ||
      !container.querySelector(SELECTORS.articleBody));

  const isFullArticlePage =
    !isCard && (!!container.querySelector(SELECTORS.articleBody) || !!container.querySelector(SELECTORS.articleRoot));

  // Determine URL and Article ID
  let url = fallbackUrl || '';
  if (!url && typeof (container as any).querySelector === 'function') {
    const link = container.querySelector('a[href*="/article/"]') || container.querySelector('a[href*="/i/article/"]');
    if (link) {
      url = link.getAttribute('href') || '';
      if (!url.startsWith('http')) {
        url = `https://x.com${url}`;
      }
    }
  }

  let article_id = '';
  const match = url.match(/\/article\/(\d+)/) || url.match(/\/article\/([A-Za-z0-9_-]+)/);
  if (match) {
    article_id = match[1];
  } else {
    article_id = `art_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`;
  }

  // Author
  const authorRoot = ('body' in container && (container as Document).body) ? (container as Document).body : (container as Element);
  const { handle: author_handle, name: author_name } = extractAuthor(authorRoot);

  // Published date
  const timeEl = container.querySelector(SELECTORS.timestamp);
  const published_at = timeEl?.getAttribute('datetime') || undefined;

  // Title
  const titleEl = container.querySelector(SELECTORS.articleTitle);
  const title = titleEl?.textContent?.trim() || 'Untitled Article';

  // Body and structured blocks
  const bodyEl = container.querySelector(SELECTORS.articleBody);

  if (isFullArticlePage && bodyEl) {
    const article_blocks = parseArticleBlocks(bodyEl);
    const content_text = article_blocks.map((b) => b.content).join('\n\n');
    const total_characters = content_text.length;

    const content_state: 'complete' | 'partial' =
      article_blocks.length > 0 && total_characters > 50 ? 'complete' : 'partial';

    return {
      article_id,
      url,
      title,
      author_handle,
      author_name,
      published_at,
      article_blocks,
      content_text,
      content_state,
      total_characters,
    };
  }

  // Preview card only
  const previewDescEl = container.querySelector('.article-preview-desc');
  const previewText = previewDescEl?.textContent?.trim() || title;

  return {
    article_id,
    url,
    title,
    author_handle,
    author_name,
    published_at,
    article_blocks: [],
    content_text: previewText,
    content_state: 'preview',
    total_characters: previewText.length,
  };
}
