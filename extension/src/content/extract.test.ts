// @vitest-environment jsdom
import { describe, it, expect } from 'vitest';
import { extractTweet } from './extract';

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
