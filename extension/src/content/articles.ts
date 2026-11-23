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
 *
 * D-102 candidate selection, ranked by durability:
 *   1. `[data-block="true"]` — X's own block marker on longform/DraftEditor
 *      articles. A data attribute is far more durable than a generated CSS
 *      class, and on captured live articles it marks EVERY authored block
 *      (including semantic h2/li/blockquote), so it stays the primary set.
 *   2. Semantic / ARIA blocks (`p, h1, h2, h3, blockquote, li` plus the
 *      `heading`/`blockquote`/`listitem` roles) are ALWAYS unioned in — never
 *      only when zero marked blocks exist. X can add a block type that uses
 *      plain semantic tags without the marker; gating the fallback on "no
 *      marked blocks" would silently drop those blocks (a D-103 miss).
 * The union is de-duplicated by node identity, and semantic descendants of a
 * marked wrapper are skipped so one authored block never yields two records.
 * Block-TYPE detection itself is unchanged (semantic tag > ARIA > class).
 */
export function parseArticleBlocks(bodyEl: Element): ArticleBlock[] {
  const blocks: ArticleBlock[] = [];
  const markedBlocks = Array.from(bodyEl.querySelectorAll('[data-block="true"]'));
  const markedSet = new Set<Element>(markedBlocks);
  const semanticBlocks = Array.from(
    bodyEl.querySelectorAll('p, h1, h2, h3, blockquote, li, [role="heading"], [role="blockquote"], [role="listitem"]')
  ).filter(node => !markedSet.has(node) && !markedBlocks.some(m => m.contains(node)));
  // Preserve authored document order when the two sources are interleaved.
  const candidateNodes = [...markedBlocks, ...semanticBlocks].sort((a, b) =>
    // 4 === Node.DOCUMENT_POSITION_FOLLOWING; use the numeric constant so this
    // also works in Node-env (non-DOM) test runners where `Node` is undefined.
    a.compareDocumentPosition(b) & 4 ? -1 : 1
  );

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
 * Locates the article preview (timeline card) description text.
 *
 * D-102 ranking, most durable first:
 *   1. data-testid — stable author-supplied hooks; a descriptive-name match
 *      lets a future X testid rename still land here.
 *   2. ARIA — role=paragraph / an element labelled as the description.
 *   3. Semantic structure — X marks authored text blocks with dir="auto"; the
 *      card body is the line-clamped block (the title is not), which survives
 *      arbitrary generated-class renames.
 *   4. LAST RESORT — X's volatile `.article-preview-desc` class, kept only for
 *      legacy/fixture markup; a volatile class can never override a signal
 *      from tiers 1-3.
 */
function findPreviewDescription(container: Element | Document): Element | null {
  // 1) Stable data-testid hooks (if X exposes one for the preview body).
  const byTestId = Array.from(container.querySelectorAll('[data-testid]')).find(el =>
    /article.{0,24}(desc|description|preview|excerpt|body)|card.{0,24}(desc|description|text)/i.test(
      el.getAttribute('data-testid') || ''
    )
  );
  if (byTestId) return byTestId;

  // 2) ARIA signals.
  const byAria = container.querySelector('[role="paragraph"], [aria-label*="description" i]');
  if (byAria) return byAria;

  // 3) Structural signal: authored text blocks carry dir="auto"; the preview
  //    body is line-clamped, which distinguishes it from the card title.
  const byStructure = Array.from(container.querySelectorAll('[dir="auto"]'))
    .find(el => (el.getAttribute('style') || '').includes('line-clamp'));
  if (byStructure) return byStructure;

  // 4) LAST RESORT — volatile generated class.
  return container.querySelector('.article-preview-desc');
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

  // Preview card only — D-102 stable-first description lookup (see helper).
  const previewDescEl = findPreviewDescription(container);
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
