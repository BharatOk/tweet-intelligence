// @vitest-environment jsdom
import { readFileSync } from 'node:fs';
import { afterEach, expect, it, vi } from 'vitest';
import { extractArticle } from './articles';
import { extractXDetailRecord, XContentCoordinator } from './x';

const fixture = readFileSync('tests/fixtures/x-article-canonical.html', 'utf8');
afterEach(() => { vi.useRealTimers(); vi.restoreAllMocks(); vi.unstubAllGlobals(); });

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
  expect(record.article.article_blocks).toBeUndefined();
});

it('sends a linked article exactly once without duplicating its blocks inside parent/thread records', async () => {
  document.body.innerHTML = '<a data-testid="AppTabBar_Profile_Link" href="/OverTimeBharat"></a><h2 role="heading">Posts</h2>' + fixture;
  const article = extractArticle(document.querySelector('article')!, 'https://x.com/i/article/2106847718639632443')!;
  const {article_blocks, ...metadata} = article;
  const root = {tweet_id:'2106847718639632443',detail_checked_at:'2026-10-07T09:48:00Z',raw_text:article.content_text,
    article:{...metadata,blocks:article_blocks}};
  let records:any[] = [];
  vi.stubGlobal('chrome', {runtime:{sendMessage:(m:any, cb:any)=> {
    if(m.type==='EXTRACT_X_DETAIL') cb({ok:true,data:{record:{kind:'thread',thread_id:root.tweet_id,root_tweet_id:root.tweet_id,members:[root],coverage_state:'complete'}}});
    else if(m.type==='X_BATCH') { records=m.payload.records;cb({ok:true,data:{saved:records.length}}); }
    else cb({ok:true});
  }}});
  await new XContentCoordinator().executeTimelineScrape(document,{runId:'article-delivery',maxPostsPerRun:1});
  expect(records.filter(r=>r.kind==='article')).toHaveLength(1);
  expect(records.find(r=>r.kind==='tweet').article).toBeUndefined();
  expect(records.find(r=>r.kind==='thread').members[0].article).toBeUndefined();
  expect(Buffer.byteLength(JSON.stringify(records),'utf8')).toBeLessThan(131072);
});

it('rejects a known article whose canonical body is missing instead of saving an empty complete parent', async () => {
  vi.useFakeTimers();
  document.body.innerHTML = '<a data-testid="AppTabBar_Profile_Link" href="/OverTimeBharat"></a>' + fixture;
  document.querySelector('[data-testid="longformRichTextComponent"]')!.remove();
  const pending = extractXDetailRecord(document, {tweetId:'2106847718639632443', expectThread:false});
  await vi.advanceTimersByTimeAsync(3000);
  expect(await pending).toEqual({error:'Article 2106847718639632443 has no verified full canonical body.'});
});
