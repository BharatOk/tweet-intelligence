// @vitest-environment jsdom
import { existsSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { extractArticle, parseArticleBlocks } from './articles';
import { extractXDetailRecord, XContentCoordinator } from './x';
import { SELECTORS } from './selectors';

const repoFile = (p: string) => {
  for (let dir = process.cwd(); ; dir = dirname(dir)) {
    const candidate = join(dir, p);
    if (existsSync(candidate)) return candidate;
    if (dirname(dir) === dir) throw new Error(`fixture not found walking up from cwd: ${p}`);
  }
};
const fixture = readFileSync(repoFile('tests/fixtures/x-article-canonical.html'), 'utf8');
const quotedPreview = readFileSync(repoFile('tests/fixtures/x-quoted-article-preview.html'), 'utf8');
const troyArticle = readFileSync(repoFile('tests/fixtures/x-article-troy-v12.html'), 'utf8');
// Fully mounted fixtures fit in one viewport; lazy traversal overrides this layout.
beforeEach(() => {
  vi.spyOn(window, 'scrollY', 'get').mockReturnValue(0);
  vi.spyOn(document.documentElement, 'scrollHeight', 'get').mockReturnValue(window.innerHeight);
  vi.spyOn(document.body, 'scrollHeight', 'get').mockReturnValue(window.innerHeight);
  const originalRect = Element.prototype.getBoundingClientRect;
  vi.spyOn(Element.prototype, 'getBoundingClientRect').mockImplementation(function(this:Element) {
    if (!this.matches(SELECTORS.articleBody)) return originalRect.call(this);
    const bottom=Math.max(document.body.scrollHeight,document.documentElement.scrollHeight)-window.scrollY;
    return {x:0,y:0,top:0,bottom,left:0,right:600,width:600,height:bottom,toJSON(){}};
  });
});

afterEach(() => { vi.useRealTimers(); vi.restoreAllMocks(); vi.unstubAllGlobals(); window.history.replaceState(null, '', '/'); });

const quotedThread = readFileSync(repoFile('tests/fixtures/x-quoted-thread-preview.html'), 'utf8');
it('opens the real no-href quoted thread control and preserves the surrounding post', async () => {
  vi.useFakeTimers();
  window.history.replaceState(null, '', '/coldemailchris/status/2107985325238960530');
  document.body.innerHTML='<a data-testid="AppTabBar_Profile_Link" href="/OverTimeBharat"></a>'+quotedThread;
  // The canonical surrounding post is expanded; the quote retains its control.
  document.querySelector('[data-testid="tweetText"]')!.textContent='Full surrounding post';
  const label=[...document.querySelectorAll('span')].find(e=>e.textContent==='Show this thread')!;
  label.closest('[role="link"]')!.addEventListener('click',()=>window.history.replaceState(null,'','/coldemailchris/status/2104580000000000000'));
  label.remove(); // This timeline-only label is absent on the canonical page.
  const pending=extractXDetailRecord(document,{tweetId:'2107985325238960530',expectThread:false,expectQuotedThread:true} as any);
  await vi.advanceTimersByTimeAsync(25000);
  const {record}=await pending;
  expect(record.tweet_id).toBe('2107985325238960530');
  expect(record.quote_tweet_id).toBe('2104580000000000000');
  expect(record.quoted_detail).toMatchObject({tweet_id:'2104580000000000000',expect_thread:true});
});
it('carries a quoted thread control from the timeline into its detail request', async () => {
  document.body.innerHTML='<a data-testid="AppTabBar_Profile_Link" href="/OverTimeBharat"></a><h2 role="heading">Posts</h2>'+quotedThread;
  vi.stubGlobal('chrome',{runtime:{sendMessage:(m:any,cb?:any)=>{
    if(m.type==='EXTRACT_X_DETAIL') {
      expect(m.payload.expect_quoted_thread).toBe(true);
      expect(m.payload.expect_thread).toBe(false);
      cb({ok:true,data:{record:{kind:'tweet',tweet_id:m.payload.tweet_id,content_state:'complete'}}});
    } else { const response={ok:true,data:{saved:1}}; cb?.(response); return Promise.resolve(response); }
  }}});
  expect((await new XContentCoordinator().executeTimelineScrape(document,{runId:'quote-intent',maxPostsPerRun:1})).totalTimelineItems).toBe(1);
});
it('recognizes thread labels after whitespace and class changes', async () => {
  document.body.innerHTML='<a data-testid="AppTabBar_Profile_Link" href="/OverTimeBharat"></a><h2 role="heading">Posts</h2>'+quotedThread;
  const label=[...document.querySelectorAll('span')].find(e=>e.textContent==='Show this thread')!;
  label.textContent='Show\nthis\u00a0thread';
  label.className='unrelated-new-style';
  vi.stubGlobal('chrome',{runtime:{sendMessage:(m:any,cb?:any)=>{
    if(m.type==='EXTRACT_X_DETAIL') {
      expect(m.payload.expect_quoted_thread).toBe(true);
      expect(m.payload.expect_thread).toBe(false);
      cb({ok:true,data:{record:{kind:'tweet',tweet_id:m.payload.tweet_id,content_state:'complete'}}});
    } else { const response={ok:true,data:{saved:1}}; cb?.(response); return Promise.resolve(response); }
  }}});
  expect((await new XContentCoordinator().executeTimelineScrape(document,{runId:'quote-intent',maxPostsPerRun:1})).totalTimelineItems).toBe(1);
});

it('rejects a quoted thread whose opening control never navigates', async () => {
  vi.useFakeTimers();
  window.history.replaceState(null,'','/coldemailchris/status/2107985325238960530');
  document.body.innerHTML='<a data-testid="AppTabBar_Profile_Link" href="/OverTimeBharat"></a>'+quotedThread;
  document.querySelector('[data-testid="tweetText"]')!.textContent='Full surrounding post';
  const pending=extractXDetailRecord(document,{tweetId:'2107985325238960530',expectThread:false});
  await vi.advanceTimersByTimeAsync(25000);
  expect((await pending).error).toContain('Quoted post in 2107985325238960530 did not open');
});

it('halts detail traversal immediately when the requested page navigates to Explore', async () => {
  vi.useFakeTimers();
  window.history.replaceState(null,'','/coldemailchris/status/2107985325238960530');
  document.body.innerHTML='<a data-testid="AppTabBar_Profile_Link" href="/OverTimeBharat"></a>'+quotedThread;
  const pending=extractXDetailRecord(document,{tweetId:'2107985325238960530',expectThread:true});
  await vi.advanceTimersByTimeAsync(500);
  window.history.replaceState(null,'','/explore');
  await vi.advanceTimersByTimeAsync(1000);
  expect((await pending).error).toContain('left requested post');
});

it('rejects an unopened quoted article instead of declaring the surrounding tweet complete', async () => {
  vi.useFakeTimers();
  document.body.innerHTML = '<a data-testid="AppTabBar_Profile_Link" href="/OverTimeBharat"></a>' + quotedPreview;
  const pending = extractXDetailRecord(document, {tweetId:'2107924196764586474', expectThread:false});
  await vi.advanceTimersByTimeAsync(20000);
  expect((await pending).error).toContain('Quoted post in 2107924196764586474 did not open');
});

it('opens a quoted article and retains both original post and canonical article identity', async () => {
  vi.useFakeTimers();
  window.history.replaceState(null, '', '/troyaitken_/status/2107924196764586474');
  document.body.innerHTML = '<a data-testid="AppTabBar_Profile_Link" href="/OverTimeBharat"></a>' + quotedPreview;
  document.querySelector('[data-testid="article-cover-image"]')!.closest('[role="link"]')!.addEventListener('click', () => {
    window.history.replaceState(null, '', '/troyaitken_/status/2107433841732317652');
    document.body.innerHTML = '<a data-testid="AppTabBar_Profile_Link" href="/OverTimeBharat"></a>' + troyArticle;
  });
  const pending = extractXDetailRecord(document, {tweetId:'2107924196764586474', expectThread:false});
  await vi.advanceTimersByTimeAsync(20000);
  const {record} = await pending;
  expect(record.tweet_id).toBe('2107924196764586474');
  expect(record.raw_text).toContain('Your marketing team after installing this system');
  expect(record.quote_tweet_id).toBe('2107433841732317652');
  expect(record.quoted_detail).toMatchObject({tweet_id:'2107433841732317652',expect_article:true,expect_thread:false});
  // The worker follows this canonical request in a separate extraction step.
  const canonicalPending=extractXDetailRecord(document,{tweetId:record.quoted_detail.tweet_id,expectThread:false,expectArticle:true});
  await vi.advanceTimersByTimeAsync(20000);
  const canonical=await canonicalPending;
  expect(canonical.error).toBeUndefined();
  expect(canonical.record.raw_text).toContain('book a call at buzzlead.io.');
  expect(canonical.record.article).toMatchObject({article_id:'2107433841732317652',linked_tweet_id:'2107433841732317652',content_state:'complete',full_body_source_end_observed:true});
}, 30000);

it('opens an unquoted attached article link without assigning a quote identity', async () => {
  vi.useFakeTimers();
  window.history.replaceState(null, '', '/troyaitken_/status/2107924196764586474');
  document.body.innerHTML = '<a data-testid="AppTabBar_Profile_Link" href="/OverTimeBharat"></a>' + quotedPreview;
  const preview=document.querySelector('[data-testid="article-cover-image"]')!.closest('[role="link"]')!;
  const link=document.createElement('a');
  link.href='/i/article/2107433841732317652';
  link.textContent='Read the full article';
  preview.replaceWith(link);
  link.addEventListener('click', event => {
    event.preventDefault();
    window.history.replaceState(null, '', '/i/article/2107433841732317652');
    document.body.innerHTML='<a data-testid="AppTabBar_Profile_Link" href="/OverTimeBharat"></a>'+troyArticle;
  });
  const pending=extractXDetailRecord(document,{tweetId:'2107924196764586474',expectThread:false,expectArticle:true});
  await vi.advanceTimersByTimeAsync(25000);
  const {record}=await pending;
  expect(record.tweet_id).toBe('2107924196764586474');
  expect(record.quote_tweet_id).toBeFalsy();
  expect(record.related_records[1].content_text).toContain('book a call at buzzlead.io.');
  expect(record.related_records[1].article_id).toBe('2107433841732317652');
}, 15000);

it('delivers a quoted article and its canonical parent without nesting or counting extra timeline items', async () => {
  document.body.innerHTML = '<a data-testid="AppTabBar_Profile_Link" href="/OverTimeBharat"></a><h2 role="heading">Posts</h2>' + quotedPreview;
  const quoted = {kind:'tweet',tweet_id:'2107866062280708527',raw_text:'Full canonical article',content_state:'complete'};
  const article = {kind:'article',article_id:quoted.tweet_id,linked_tweet_id:quoted.tweet_id,content_text:'Full canonical article',content_state:'complete'};
  let records:any[]=[];
  vi.stubGlobal('chrome',{runtime:{sendMessage:(m:any,cb?:any)=>{
    if(m.type==='EXTRACT_X_DETAIL') {
      expect(m.payload.expect_article).toBe(true);
      cb({ok:true,data:{record:{kind:'tweet',tweet_id:'2107924196764586474',quote_tweet_id:quoted.tweet_id,related_records:[quoted,article]}}});
    }
    else if(m.type==='X_BATCH'){records=m.payload.records;cb({ok:true,data:{saved:records.length}});}
    else { const response={ok:true}; cb?.(response); return Promise.resolve(response); }
  }}});
  const result=await new XContentCoordinator().executeTimelineScrape(document,{runId:'quoted-article-delivery',maxPostsPerRun:1});
  expect(result.totalTimelineItems).toBe(1);
  expect(records).toHaveLength(3);
  expect(records.filter(r=>r.kind==='article')).toHaveLength(1);
  expect(records.every(r=>!r.related_records && !r.article)).toBe(true);
});

it('rejects an article seen on the timeline when its canonical page loses the article marker', async () => {
  vi.useFakeTimers();
  document.body.innerHTML = '<a data-testid="AppTabBar_Profile_Link" href="/OverTimeBharat"></a>' + quotedPreview;
  document.querySelector('[data-testid="article-cover-image"]')!.closest('[role="link"]')!.remove();
  const pending=extractXDetailRecord(document,{tweetId:'2107924196764586474',expectThread:false,expectArticle:true});
  await vi.advanceTimersByTimeAsync(25000);
  expect((await pending).error).toContain('no verified full article');
}, 15000);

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
}, 15000);

it('sends a linked article exactly once without duplicating its blocks inside parent/thread records', async () => {
  document.body.innerHTML = '<a data-testid="AppTabBar_Profile_Link" href="/OverTimeBharat"></a><h2 role="heading">Posts</h2>' + fixture;
  const article = extractArticle(document.querySelector('article')!, 'https://x.com/i/article/2106847718639632443')!;
  const {article_blocks, ...metadata} = article;
  const root = {tweet_id:'2106847718639632443',detail_checked_at:'2026-10-07T09:48:00Z',raw_text:article.content_text,
    article:{...metadata,blocks:article_blocks}};
  let records:any[] = [];
  vi.stubGlobal('chrome', {runtime:{sendMessage:(m:any, cb?:any)=> {
    if(m.type==='EXTRACT_X_DETAIL') cb({ok:true,data:{record:{kind:'thread',thread_id:root.tweet_id,root_tweet_id:root.tweet_id,members:[root],coverage_state:'complete'}}});
    else if(m.type==='X_BATCH') { records=m.payload.records;cb({ok:true,data:{saved:records.length}}); }
    else { const response={ok:true}; cb?.(response); return Promise.resolve(response); }
  }}});
  await new XContentCoordinator().executeTimelineScrape(document,{runId:'article-delivery',maxPostsPerRun:1});
  expect(records.filter(r=>r.kind==='article')).toHaveLength(1);
  expect(records.find(r=>r.kind==='tweet').article).toBeUndefined();
  expect(records.find(r=>r.kind==='thread').members[0].article).toBeUndefined();
  expect(Buffer.byteLength(JSON.stringify(records),'utf8')).toBeLessThan(131072);
}, 15000);

it('rejects a known article whose canonical body is missing instead of saving an empty complete parent', async () => {
  vi.useFakeTimers();
  document.body.innerHTML = '<a data-testid="AppTabBar_Profile_Link" href="/OverTimeBharat"></a>' + fixture;
  document.querySelector('[data-testid="longformRichTextComponent"]')!.remove();
  const pending = extractXDetailRecord(document, {tweetId:'2106847718639632443', expectThread:false});
  await vi.advanceTimersByTimeAsync(3000);
  expect(await pending).toEqual({error:'Article 2106847718639632443 has no verified full canonical body.'});
});

it('captures article blocks that mount only after scrolling to the source end', async () => {
  vi.useFakeTimers();
  document.body.innerHTML = '<a data-testid="AppTabBar_Profile_Link" href="/OverTimeBharat"></a>' + fixture;
  const body = document.querySelector('[data-testid="longformRichTextComponent"]')!;
  body.innerHTML = '<p>Initial article paragraph with enough content to pass the former length-only completeness check.</p>';
  let y = 0;
  vi.spyOn(window, 'scrollY', 'get').mockImplementation(() => y);
  vi.spyOn(document.documentElement, 'scrollHeight', 'get').mockReturnValue(2000);
  vi.spyOn(document.body, 'scrollHeight', 'get').mockReturnValue(2000);
  vi.spyOn(window, 'scrollBy').mockImplementation(() => {
    y = Math.min(2000 - window.innerHeight, y + 600);
    if (y + window.innerHeight >= 2000 && !body.querySelector('#late-end')) {
      body.insertAdjacentHTML('beforeend', '<p id="late-end">Actual final article paragraph only rendered after traversal.</p>');
    }
  });
  const pending = extractXDetailRecord(document, { tweetId: '2106847718639632443', expectThread: false });
  await vi.advanceTimersByTimeAsync(15000);
  const result = await pending;
  expect(result.record.article.content_text).toContain('Actual final article paragraph only rendered after traversal.');
  expect(result.record.article.full_body_source_end_observed).toBe(true);
});

it('rejects an article when scrolling never reaches its source end', async () => {
  vi.useFakeTimers();
  document.body.innerHTML = '<a data-testid="AppTabBar_Profile_Link" href="/OverTimeBharat"></a>' + fixture;
  document.querySelector('[data-testid="longformRichTextComponent"]')!.innerHTML = '<p>This article paragraph has enough content, but its source end must still be verified.</p>';
  vi.spyOn(document.documentElement, 'scrollHeight', 'get').mockReturnValue(10000);
  vi.spyOn(document.body, 'scrollHeight', 'get').mockReturnValue(10000);
  vi.spyOn(window, 'scrollBy').mockImplementation(() => {});
  const pending = extractXDetailRecord(document, { tweetId: '2106847718639632443', expectThread: false });
  await vi.advanceTimersByTimeAsync(31000);
  expect((await pending).error).toContain('did not settle');
}, 15000);

it('reaches the authored end of an article taller than the former per-pass scroll budget', async () => {
  // OF-166: a ~34k-character inline article body renders far taller than
  // 36 passes * min(650, 0.8 * innerHeight). The end must still be reached and
  // verified, not abandoned as "did not settle" while the body is fully present.
  vi.useFakeTimers();
  document.body.innerHTML = '<a data-testid="AppTabBar_Profile_Link" href="/OverTimeBharat"></a>' + fixture;
  const articleBottom = 30000;
  vi.spyOn(document.documentElement, 'scrollHeight', 'get').mockReturnValue(articleBottom);
  vi.spyOn(document.body, 'scrollHeight', 'get').mockReturnValue(articleBottom);
  let y = 0;
  vi.spyOn(window, 'scrollY', 'get').mockImplementation(() => y);
  vi.spyOn(window, 'scrollBy').mockImplementation((options: any) => {
    y = Math.min(articleBottom - window.innerHeight, y + options.top);
  });
  const pending = extractXDetailRecord(document, { tweetId: '2106847718639632443', expectThread: false });
  await vi.advanceTimersByTimeAsync(31000);
  const result = await pending;
  expect(result.error).toBeUndefined();
  expect(result.record.article.full_body_source_end_observed).toBe(true);
  expect(result.record.article.content_text.length).toBeGreaterThan(50);
}, 90000);

it('preserves authored code and image descriptions without widget labels',()=>{
 const body=document.createElement('div');
 body.innerHTML='<section data-block="true"><span>text</span><button aria-label="Copy to clipboard">Copy</button><pre><code>We pay architecture firms.\n\nWould you be open to a quote?</code></pre></section><section data-block="true"><img alt="Company qualification checklist"><div>read image description</div><button>ALT</button></section><section data-block="true"><span data-text="true">Authored caption</span></section>';
 expect(parseArticleBlocks(body).map(b=>b.content)).toEqual(['We pay architecture firms.\n\nWould you be open to a quote?','Company qualification checklist','Authored caption']);
});

it('retains all five authored GIF descriptions from the live article DOM', () => {
  const media = JSON.parse(readFileSync(repoFile('tests/fixtures/x-article-gif-descriptions.json'), 'utf8'));
  const body = document.createElement('div');
  body.innerHTML = media.map((item: { html: string }) => item.html).join('');
  expect(parseArticleBlocks(body).map(block => block.content)).toEqual(media.map((item: { description: string }) => item.description));
});

it('uses the authored video description instead of a generic poster and player controls', () => {
  const body = document.createElement('div');
  body.innerHTML = '<section data-block="true"><img alt="GIF"><video aria-label="Authored funnel diagram"></video><button aria-label="Pause">Pause</button><span>GIF</span></section>';
  expect(parseArticleBlocks(body).map(block => block.content)).toEqual(['Authored funnel diagram']);
});

it('carries visible quoted article thread intent from the timeline even without quoted prose',async()=>{
 document.body.innerHTML='<a data-testid="AppTabBar_Profile_Link" href="/OverTimeBharat"></a><h2 role="heading">Posts</h2>'+quotedPreview;
 const quote=document.querySelector('[data-testid="article-cover-image"]')!.closest('[role="link"]')!;
 quote.querySelector('[data-testid="tweetText"]')?.remove();quote.insertAdjacentHTML('beforeend','<span class="new-layout">Show\nthis thread</span>');
 let requested:any;
 vi.stubGlobal('chrome',{runtime:{sendMessage:(m:any,cb?:any)=>{
  if(m.type==='EXTRACT_X_DETAIL'){requested=m.payload;cb({ok:true,data:{record:{kind:'tweet',tweet_id:m.payload.tweet_id,content_state:'complete'}}});}
  else{const response={ok:true,data:{saved:1}};cb?.(response);return Promise.resolve(response);}
 }}});
 await new XContentCoordinator().executeTimelineScrape(document,{runId:'article-thread-intent',maxPostsPerRun:1});
 expect(requested).toMatchObject({expect_quoted_thread:true,expect_article:true,expect_thread:false});
});
it('preserves timeline-only quoted thread intent when the quoted post also contains an article',async()=>{
 vi.useFakeTimers();window.history.replaceState(null,'','/troyaitken_/status/2107924196764586474');
 document.body.innerHTML='<a data-testid="AppTabBar_Profile_Link" href="/OverTimeBharat"></a>'+quotedPreview;
 const quote=document.querySelector('[data-testid="article-cover-image"]')!.closest('[role="link"]')!;
 quote.addEventListener('click',()=>window.history.replaceState(null,'','/troyaitken_/status/2107433841732317652'));
 const pending=extractXDetailRecord(document,{tweetId:'2107924196764586474',expectThread:false,expectQuotedThread:true});
 await vi.advanceTimersByTimeAsync(20000);
 expect((await pending).record.quoted_detail).toMatchObject({expect_thread:true,expect_article:true});
});

// ── D-102: durable, semantic/ARIA-first article block detection ──────────────
it('detects headings from semantic tags without relying on volatile classes', () => {
  const body = document.createElement('div');
  body.innerHTML = '<h1>One</h1><h2>Two</h2><h3>Three</h3><p>Para</p><blockquote>Quote</blockquote>';
  expect(parseArticleBlocks(body).map(b => b.block_type)).toEqual(['h1', 'h2', 'h3', 'p', 'blockquote']);
});

it('detects ARIA role=heading (aria-level) and role=blockquote', () => {
  const body = document.createElement('div');
  body.innerHTML = [
    '<div data-block="true" role="heading" aria-level="1"><span data-text="true">H1</span></div>',
    '<div data-block="true" role="heading" aria-level="2"><span data-text="true">H2</span></div>',
    '<div data-block="true" role="heading" aria-level="3"><span data-text="true">H3</span></div>',
    '<div data-block="true" role="blockquote"><span data-text="true">Quote</span></div>',
  ].join('');
  expect(parseArticleBlocks(body).map(b => b.block_type)).toEqual(['h1', 'h2', 'h3', 'blockquote']);
});

it('detects list items via role/tag and identifies ordered lists via an <ol> parent', () => {
  const body = document.createElement('div');
  body.innerHTML = [
    '<ol><li data-block="true"><span data-text="true">First</span></li></ol>',
    '<ul><li data-block="true"><span data-text="true">Bullet</span></li></ul>',
    '<div data-block="true" role="listitem"><span data-text="true">Role item</span></div>',
  ].join('');
  const blocks = parseArticleBlocks(body);
  expect(blocks.map(b => b.block_type)).toEqual(['li', 'li', 'li']);
  expect(blocks.map(b => b.ordered)).toEqual([true, false, false]);
});

it('uses volatile classes only as a last-resort fallback and never lets them override stable signals', () => {
  const body = document.createElement('div');
  body.innerHTML = [
    '<div data-block="true" class="longform-header-two">Only a volatile class</div>', // fallback -> h2
    '<h2 data-block="true" class="longform-header-one">Semantic tag wins</h2>',        // tag beats class
    '<div data-block="true" role="blockquote" class="longform-header-three">ARIA wins</div>', // role beats class
  ].join('');
  expect(parseArticleBlocks(body).map(b => b.block_type)).toEqual(['h2', 'h2', 'blockquote']);
});

it('still falls back to volatile list classes when X renders items as plain divs', () => {
  const body = document.createElement('div');
  body.innerHTML = '<div data-block="true" class="longform-ordered-list-item"><span data-text="true">X div item</span></div>';
  const [block] = parseArticleBlocks(body);
  expect(block.block_type).toBe('li');
  expect(block.ordered).toBe(true);
});

it('captures ARIA-only blocks via the fallback query when data-block is absent', () => {
  const body = document.createElement('div');
  body.innerHTML = '<div role="heading" aria-level="2">Heading</div><div role="listitem">Item</div>';
  expect(parseArticleBlocks(body).map(b => b.block_type)).toEqual(['h2', 'li']);
});

// ── D-102 FINAL gaps: stable-first preview text + always-on semantic fallback ─
it('reads preview text from a stable data-testid before the volatile class', () => {
  const card = document.createElement('div');
  card.setAttribute('data-testid', 'card.wrapper');
  card.innerHTML =
    '<span data-testid="article-title">A title</span>' +
    '<span data-testid="article-preview-desc">Stable preview text</span>' +
    '<span class="article-preview-desc">Volatile preview text</span>';
  const article = extractArticle(card)!;
  expect(article.content_state).toBe('preview');
  expect(article.content_text).toBe('Stable preview text');
});

it('falls back to the volatile .article-preview-desc class when no stable signal exists', () => {
  const card = document.createElement('div');
  card.setAttribute('data-testid', 'card.wrapper');
  card.innerHTML =
    '<span class="article-title">A title</span>' +
    '<span class="article-preview-desc">Legacy preview text</span>';
  expect(extractArticle(card)!.content_text).toBe('Legacy preview text');
});

it('falls back to semantic structure (dir=auto line-clamp) on real captured card markup', () => {
  document.body.innerHTML = '<a data-testid="AppTabBar_Profile_Link" href="/OverTimeBharat"></a>' + quotedPreview;
  const article = extractArticle(document)!;
  expect(article.content_state).toBe('preview');
  expect(article.content_text).toContain('We built a self-compounding outbound engine');
});

it('still captures semantic blocks lacking data-block when other blocks are marked', () => {
  const body = document.createElement('div');
  body.innerHTML = [
    '<div data-block="true"><span data-text="true">Marked paragraph</span></div>',
    '<h2>Unmarked semantic heading</h2>',
    '<blockquote>Unmarked semantic quote</blockquote>',
  ].join('');
  expect(parseArticleBlocks(body).map(b => [b.block_type, b.content])).toEqual([
    ['p', 'Marked paragraph'],
    ['h2', 'Unmarked semantic heading'],
    ['blockquote', 'Unmarked semantic quote'],
  ]);
});
