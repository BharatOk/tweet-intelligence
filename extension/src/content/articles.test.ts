// @vitest-environment jsdom
import { readFileSync } from 'node:fs';
import { afterEach, expect, it, vi } from 'vitest';
import { extractArticle } from './articles';
import { extractXDetailRecord } from './x';

const fixture = readFileSync('tests/fixtures/x-article-canonical.html', 'utf8');
afterEach(() => { vi.useRealTimers(); vi.restoreAllMocks(); });

it('captures the real canonical X rich article with all paragraphs and list blocks', () => {
  document.body.innerHTML = fixture;
  const article = extractArticle(document.querySelector('article')!, 'https://x.com/i/article/2106847718639632443')!;
  expect(article.content_state).toBe('complete');
  expect(article.title).toBe('Scrape Local Businesses From Google Maps (FULL COURSE)');
  expect(article.content_text).toContain("We've generated $70M+ in pipeline");
  expect(article.content_text).toContain('Join up @ gtmu.io');
  expect(article.article_blocks.length).toBeGreaterThan(100);
  expect(article.article_blocks.some(b => b.block_type === 'h2')).toBe(true);
});

it('retains canonical article text on its parent and carries a separate full article record', async () => {
  vi.useFakeTimers();
  document.body.innerHTML = '<a data-testid="AppTabBar_Profile_Link" href="/OverTimeBharat"></a>' + fixture;
  const pending = extractXDetailRecord(document, {tweetId:'2106847718639632443', expectThread:false});
  await vi.advanceTimersByTimeAsync(3000);
  const {record} = await pending;
  expect(record.raw_text).toContain('Join up @ gtmu.io');
  expect(record.article).toMatchObject({article_id:'2106847718639632443',content_state:'complete'});
  expect(record.article.blocks.length).toBeGreaterThan(100);
});

it('rejects a known article whose canonical body is missing instead of saving an empty complete parent', async () => {
  vi.useFakeTimers();
  document.body.innerHTML = '<a data-testid="AppTabBar_Profile_Link" href="/OverTimeBharat"></a>' + fixture;
  document.querySelector('[data-testid="longformRichTextComponent"]')!.remove();
  const pending = extractXDetailRecord(document, {tweetId:'2106847718639632443', expectThread:false});
  await vi.advanceTimersByTimeAsync(3000);
  expect(await pending).toEqual({error:'Article 2106847718639632443 has no verified full canonical body.'});
});
