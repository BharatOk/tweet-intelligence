// @vitest-environment jsdom
import { afterEach, describe, it, expect, vi } from 'vitest';
import { extractTweet, handleShowMore, findShowMoreControl } from './extract';

describe('canonical parent identity and text', () => {
  it('binds parent date/URL rather than quote/media and preserves Unicode/newlines', () => {
    document.body.innerHTML = `<article><div data-testid="User-Name">Author @author</div>
      <div data-testid="quoteTweet"><a href="/quoted/status/999"><time datetime="2026-03-27T00:00:00Z"></time></a></div>
      <a href="/author/status/101/photo/1"></a><div data-testid="tweetText">👋 नमस्ते\nمرحبا <a href="https://t.co/example">example.com/full<span aria-hidden="true">…</span></a></div>
      <a href="/author/status/101?s=20"><time datetime="2026-10-06T14:02:02Z"></time></a></article>`;
    expect(extractTweet(document.querySelector('article')!)!).toMatchObject({
      tweet_id:'101', url:'https://x.com/author/status/101', posted_at:'2026-10-06T14:02:02Z',
      raw_text:'👋 नमस्ते\nمرحبا example.com/full', content_state:'complete', quote_tweet_id:'999',
    });
  });
  it('keeps a missing source date unknown and real prose ellipsis partial', () => {
    document.body.innerHTML = `<article><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">Unfinished prose…</div></article>`;
    expect(extractTweet(document.querySelector('article')!)!).toMatchObject({posted_at:null,timestamp:null,content_state:'partial'});
  });
});

describe('Show more after React DOM replacement', () => {
  afterEach(()=>vi.useRealTimers());
  it('does not click after Stop and interrupts an already pending expansion', async () => {
    vi.useFakeTimers();
    document.body.innerHTML = `<article><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">Short preview</div><button data-testid="tweet-text-show-more-link">Show more</button></article>`;
    const post=document.querySelector('article')!;
    const clicked=vi.fn();
    post.querySelector('button')!.addEventListener('click',clicked);
    await expect(handleShowMore(post,{cancelled:()=>true})).resolves.toEqual({expanded:false,content_state:'partial'});
    expect(clicked).not.toHaveBeenCalled();
    let stopped=false;
    const pending=handleShowMore(post,{cancelled:()=>stopped});
    await vi.advanceTimersByTimeAsync(100);
    stopped=true;
    await vi.advanceTimersByTimeAsync(100);
    await expect(pending).resolves.toEqual({expanded:false,content_state:'partial'});
    expect(clicked).toHaveBeenCalledOnce();
  });
  it('waits for delayed text replacement and removal of the expansion control', async () => {
    vi.useFakeTimers();
    document.body.innerHTML = `<article><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">Short preview</div><button data-testid="tweet-text-show-more-link">Show more</button></article>`;
    const post=document.querySelector('article')!;
    post.querySelector('button')!.addEventListener('click',()=>{
      setTimeout(()=>{post.querySelector('[data-testid="tweetText"]')!.outerHTML='<div data-testid="tweetText">The full post arrives after the former half-second deadline.</div>';},800);
      setTimeout(()=>post.querySelector('button')!.remove(),1000);
    });
    const result=handleShowMore(post);
    let settled=false;
    void result.then(()=>{settled=true;});
    await vi.advanceTimersByTimeAsync(900);
    expect(settled).toBe(false);
    await vi.advanceTimersByTimeAsync(400);
    await expect(result).resolves.toEqual({expanded:true,content_state:'complete'});
  });
  it('rejects text growth while the Show more control remains unresolved', async () => {
    vi.useFakeTimers();
    document.body.innerHTML = `<article><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">Short preview</div><button data-testid="tweet-text-show-more-link">Show more</button></article>`;
    const post=document.querySelector('article')!;
    post.querySelector('button')!.addEventListener('click',()=>{post.querySelector('[data-testid="tweetText"]')!.textContent='A longer preview that is still truncated';});
    const result=handleShowMore(post);
    await vi.advanceTimersByTimeAsync(3100);
    await expect(result).resolves.toEqual({expanded:false,content_state:'partial'});
  });
  it('reads the newly mounted text node after a safe inline expansion', async () => {
    document.body.innerHTML = `<article><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">Short preview</div><button data-testid="tweet-text-show-more-link">Show more</button></article>`;
    const post = document.querySelector('article')!;
    post.querySelector('button')!.addEventListener('click', () => {
      post.querySelector('[data-testid="tweetText"]')!.outerHTML = '<div data-testid="tweetText">The complete expanded post in a replacement text node.</div>';
      post.querySelector('button')!.remove();
    });
    await expect(handleShowMore(post)).resolves.toEqual({expanded:true, content_state:'complete'});
  });
  it('rejects expansion when a recycled card now belongs to another post', async () => {
    document.body.innerHTML = `<article><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">Short preview</div><button data-testid="tweet-text-show-more-link">Show more</button></article>`;
    const post = document.querySelector('article')!;
    post.querySelector('button')!.addEventListener('click', () => {
      post.querySelector('a')!.setAttribute('href','/author/status/102');
      post.querySelector('[data-testid="tweetText"]')!.textContent = 'A much longer different post after this DOM card was recycled.';
      post.querySelector('button')!.remove();
    });
    await expect(handleShowMore(post)).resolves.toEqual({expanded:false, content_state:'partial'});
  });
});

describe('user-facing Show more controls', () => {
  afterEach(() => vi.useRealTimers());
  it('expands by visible text after implementation identifiers change', async () => {
    document.body.innerHTML = `<article><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">Short preview</div><button class="completely-new-class"><span>Show   more</span></button></article>`;
    const post = document.querySelector('article')!;
    expect(extractTweet(post)?.content_state).toBe('partial');
    post.querySelector('button')!.addEventListener('click', () => {
      post.querySelector('[data-testid="tweetText"]')!.textContent = 'Complete text expanded through its visible label.';
      post.querySelector('button')!.remove();
    });
    await expect(handleShowMore(post)).resolves.toEqual({ expanded: true, content_state: 'complete' });
  });
  it('does not click prose, hidden controls or a nested quote while expanding the parent', async () => {
    document.body.innerHTML = `<article><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText"><span>Show more</span></div><button hidden>Show more</button><div role="link"><div data-testid="User-Name">Quote @quote</div><div data-testid="tweetText">Quote preview</div><button>Show more</button></div></article>`;
    const post = document.querySelector('article')!;
    const click = vi.fn();
    post.querySelectorAll('button,span').forEach(el => el.addEventListener('click', click));
    await expect(handleShowMore(post)).resolves.toEqual({ expanded: false, content_state: 'complete' });
    expect(click).not.toHaveBeenCalled();
  });
});

describe('identifier-independent detail affordances', () => {
  it('reads accessible metric labels when metric testids are renamed', () => {
    document.body.innerHTML = `<article><div data-testid="User-Name">Author @author</div><a href="/author/status/101"><time datetime="2026-10-06T14:02:02Z"></time></a><div data-testid="tweetText">Body</div><button aria-label="31 Likes. Like"></button><button aria-label="5 Replies. Reply"></button><button aria-label="1 repost. Repost"></button><div role="link"><div data-testid="User-Name">Quote @q</div><button aria-label="999 Likes. Like"></button></div></article>`;
    expect(extractTweet(document.querySelector('article')!)).toMatchObject({ likes: 31, replies: 5, reposts: 1 });
  });
  it('expands through the stable show-more testid even when its label changes', async () => {
    document.body.innerHTML = `<article><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">Short preview</div><button class="new-class" data-testid="tweet-text-show-more-link">Expand</button></article>`;
    const post = document.querySelector('article')!;
    expect(findShowMoreControl(post)).toBe(post.querySelector('button'));
    post.querySelector('button')!.addEventListener('click', () => {
      post.querySelector('[data-testid="tweetText"]')!.textContent = 'The complete expanded post arrived from the identifier-backed control.';
      post.querySelector('button')!.remove();
    });
    await expect(handleShowMore(post)).resolves.toEqual({ expanded: true, content_state: 'complete' });
  });
  it('ignores a hidden identifier-backed show-more control', () => {
    document.body.innerHTML = `<article><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">Complete</div><button hidden data-testid="tweet-text-show-more-link">Show more</button></article>`;
    expect(findShowMoreControl(document.querySelector('article')!)).toBeNull();
  });
});

describe('quoted text ownership', () => {
  it('keeps a quote-only parent empty instead of copying its clipped quote', () => {
    document.body.innerHTML = `<article><div data-testid="User-Name">Aryan @aryanlabde</div><a href="/aryanlabde/status/101"><time datetime="2026-06-24T00:00:00Z"></time></a><div role="link"><div data-testid="User-Name">Quoted @quoted</div><a href="/quoted/status/201"><time></time></a><div data-testid="tweetText">Clipped quote…</div></div></article>`;
    expect(extractTweet(document.querySelector('article')!)).toMatchObject({tweet_id:'101',raw_text:'',clean_text:'',content_state:'complete',quote_tweet_id:'201'});
  });
  it('does not mistake a same-author quoted timestamp for the outer permalink', () => {
    document.body.innerHTML = `<article><div data-testid="User-Name">Aryan @aryanlabde</div><div data-testid="quoteTweet"><div data-testid="User-Name">Aryan @aryanlabde</div><a href="/aryanlabde/status/201"><time></time></a><div data-testid="tweetText">Quoted prose</div></div><a href="/aryanlabde/status/101"><time></time></a><div data-testid="tweetText">Outer prose</div></article>`;
    expect(extractTweet(document.querySelector('article')!)).toMatchObject({tweet_id:'101',raw_text:'Outer prose',quote_tweet_id:'201'});
  });
});
