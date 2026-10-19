// @vitest-environment jsdom
import { describe, it, expect } from 'vitest';
import { buildObservedThread, extractThread, mergeObservedOrder } from './threads';
import { extractTweet } from './extract';

describe('observed thread ordering and boundary', () => {
  it('never certifies a legacy DOM snapshot as exhausted or canonically complete', () => {
    document.body.innerHTML = '<article data-testid="tweet"><div data-testid="User-Name">Author @author</div><a href="/author/status/101"></a><div data-testid="tweetText">Observed root only</div></article>';
    expect(extractThread(document,{rootTweetId:'101'})).toMatchObject({
      total_nodes:1,coverage_state:'partial',exhausted:false,
      nodes:[expect.objectContaining({tweet_id:'101',text:'Observed root only'})],
    });
  });
  it('inserts lazy continuations/context before later replies and detects conflicting order', () => {
    const order: string[] = [];
    expect(mergeObservedOrder(order,['root','self','anytime'])).toBe(true);
    expect(mergeObservedOrder(order,['root','self','third','outsider','anytime'])).toBe(true);
    expect(order).toEqual(['root','self','third','outsider','anytime']);
    expect(mergeObservedOrder(order,['self','root'])).toBe(false);
  });
  it('keeps an authored prefix but excludes later author replies to third parties without fabricating parents', () => {
    document.body.innerHTML = [['101','author'],['102','author'],['103','other'],['104','author']].map(([id,author])=>`<article><div data-testid="User-Name">${author} @${author}</div><a href="/${author}/status/${id}"><time datetime="2026-10-06T00:00:00Z"></time></a><div data-testid="tweetText">Post ${id}</div></article>`).join('');
    const items = Array.from(document.querySelectorAll('article')).map(a=>extractTweet(a)!);
    const thread = buildObservedThread(items,'101',true)!;
    expect(thread.tweet_ids).toEqual(['101','102']);
    expect(thread.members.map(m=>m.ordinal)).toEqual([0,1]);
    expect(thread.members.every(m=>m.parent_tweet_id===null)).toBe(true);
    expect(thread.context_replies.map(m=>m.tweet_id)).toEqual(['103','104']);
    expect(thread.coverage_state).toBe('partial'); // source end alone cannot verify members
    expect(buildObservedThread(items,'999',true)).toBeNull();
  });
});
