// Tier 2 zero-DOM collector unit tests (Wave 3B). All network/chrome mocked:
// no tab, no debugger, no real fetch is ever touched by these tests.
import { describe, expect, it, vi } from 'vitest';
import {
  chunkRecordsByBytes,
  collectXViaDeviceFollow,
  extractBottomCursor,
  extractTimelineTweetIds,
  mapDeviceFollowRecords,
  parseTwidUserId,
} from './xApiCollector';

const SELF_ID = '1259132411302088704';

function tweet(id: string, userId: string, text = `post ${id} #gtm https://example.com/${id}`) {
  return {
    id_str: id,
    full_text: text,
    user_id_str: userId,
    created_at: 'Mon Nov 23 19:14:05 +0000 2026',
    favorite_count: 3,
    reply_count: 1,
    retweet_count: 2,
    conversation_id_str: id,
    in_reply_to_status_id_str: '111',
    quoted_status_id_str: '222',
    entities: {
      hashtags: [{ text: 'gtm' }],
      urls: [{ expanded_url: 'https://example.com/expanded' }],
      media: [{ media_url_https: 'https://pbs.twimg.com/x.jpg' }],
    },
  };
}

function payload(entries: Array<{ id: string; user: string; cursor?: string }>, users: Record<string, any>) {
  const tweets: Record<string, any> = {};
  const timelineEntries = entries.map((e) => {
    if (e.cursor) {
      return { entryId: `cursor-${e.cursor.toLowerCase()}-1`, content: { operation: { cursor: { cursorType: e.cursor, value: `tok-${e.cursor}` } } } };
    }
    tweets[e.id] = tweet(e.id, e.user);
    return { entryId: `tweet-${e.id}`, content: { item: { content: {} } } };
  });
  return { globalObjects: { tweets, users }, timeline: { instructions: [{ addEntries: { entries: timelineEntries } }] } };
}

const USERS = {
  [SELF_ID]: { id_str: SELF_ID, screen_name: 'OverTimeBharat', name: 'Bharat' },
  '9001': { id_str: '9001', screen_name: 'coldemailchris', name: 'Christian' },
  '9002': { id_str: '9002', screen_name: 'MitchellKeller_', name: 'Mitchell' },
};

function chromeWithCookies(ct0: string | null, twid: string | null) {
  return {
    cookies: {
      get: vi.fn(async ({ name }: { name: string }) => {
        if (name === 'ct0') return ct0 === null ? null : { value: ct0 };
        if (name === 'twid') return twid === null ? null : { value: twid };
        return null;
      }),
    },
  };
}

function fakeFetch(pages: any[]) {
  let call = 0;
  return vi.fn(async (url: string) => {
    const page = pages[Math.min(call, pages.length - 1)];
    call++;
    if (page === 'ERROR') return { ok: false, status: 500, json: async () => ({}) };
    return { ok: true, status: 200, json: async () => page };
  });
}

function deps(overrides: any = {}) {
  const dispatchBatch = vi.fn(async (records: any[]) => ({ ok: true, saved: records.length }));
  return {
    chromeApi: chromeWithCookies('csrf-token', `u%3D${SELF_ID}`),
    fetchFn: fakeFetch([
      payload(
        [
          { id: '', user: '', cursor: 'Top' },
          { id: '101', user: '9001' },
          { id: '102', user: '9002' },
          { id: '103', user: '9001' },
          { id: '', user: '', cursor: 'Bottom' },
        ],
        USERS,
      ),
      payload([{ id: '104', user: '9002' }], USERS),
    ]),
    dispatchBatch,
    isCancelled: () => false,
    waitWhilePaused: async () => {},
    onDetectedAccount: vi.fn(),
    onWatchlistHandles: vi.fn(),
    ...overrides,
  };
}

describe('parseTwidUserId', () => {
  it('parses plain and URI-encoded forms', () => {
    expect(parseTwidUserId(`u=${SELF_ID}`)).toBe(SELF_ID);
    expect(parseTwidUserId(`u%3D${SELF_ID}`)).toBe(SELF_ID);
  });
  it('rejects garbage', () => {
    expect(parseTwidUserId('')).toBeNull();
    expect(parseTwidUserId(undefined)).toBeNull();
    expect(parseTwidUserId('u=abc')).toBeNull();
    expect(parseTwidUserId('x=123456789')).toBeNull();
  });
});

describe('payload extraction', () => {
  it('extracts timeline ids in order and the Bottom cursor', () => {
    const p = deps().fetchFn; // unused; build payload directly
    const pl = payload(
      [
        { id: '', user: '', cursor: 'Top' },
        { id: '101', user: '9001' },
        { id: '102', user: '9001' },
        { id: '', user: '', cursor: 'Bottom' },
      ],
      USERS,
    );
    expect(extractTimelineTweetIds(pl)).toEqual(['101', '102']);
    expect(extractBottomCursor(pl)).toBe('tok-Bottom');
    void p;
  });

  it('wave29: no timeline entries -> no ids (never falls back to all globalObjects tweets)', () => {
    // Embedded quoted/mentioned stranger tweets live in globalObjects; the old
    // fallback treated them as timeline entries and polluted the watchlist
    // (131 handles synced instead of the 30 device_follow authors).
    const pl: any = {
      globalObjects: {
        tweets: { '555': tweet('555', '9999'), '101': tweet('101', '9001') },
        users: { ...USERS, '9999': { id_str: '9999', screen_name: 'SomeStranger', name: 'Stranger' } },
      },
    };
    expect(extractTimelineTweetIds(pl)).toEqual([]);
    const pl2: any = { globalObjects: pl.globalObjects, timeline: { instructions: [{ addEntries: { entries: [] } }] } };
    expect(extractTimelineTweetIds(pl2)).toEqual([]);
  });
});

describe('collectXViaDeviceFollow happy path', () => {
  it('paginates 2 pages, skips checkpoint ids, dispatches and reports watchlist handles', async () => {
    const d = deps();
    const result = await collectXViaDeviceFollow(
      { runId: 'run-1', expectedAccount: '@overtimebharat', knownCheckpointIds: ['101'], maxPostsPerRun: 200 },
      d,
    );
    expect(result).toMatchObject({ ok: true, totalSaved: 3, totalFailed: 0, totalQueued: 0, totalTimelineItems: 4 });
    const dispatchedIds = d.dispatchBatch.mock.calls.flatMap((c: any[]) => c[0].map((r: any) => r.tweet_id));
    expect(dispatchedIds).toEqual(['102', '103', '104']);
    expect(d.onDetectedAccount).toHaveBeenCalledWith('OverTimeBharat');
    const watch = (d.onWatchlistHandles as any).mock.calls[0][0] as string[];
    expect(watch).toContain('@coldemailchris');
    expect(watch).toContain('@mitchellkeller_');
    expect(watch).not.toContain('@overtimebharat');
    // Zero tabs / zero debugger: the module only ever received cookies+fetch+dispatch.
    expect((d.chromeApi as any).tabs).toBeUndefined();
    expect((d.chromeApi as any).debugger).toBeUndefined();
  });

  it('zero-new-items completes cleanly without dispatch or fallback', async () => {
    const d = deps();
    const result = await collectXViaDeviceFollow(
      { runId: 'run-1', expectedAccount: 'OverTimeBharat', knownCheckpointIds: ['101', '102', '103', '104'], maxPostsPerRun: 200 },
      d,
    );
    expect(result).toMatchObject({ ok: true, totalSaved: 0, totalQueued: 0 });
    expect(d.dispatchBatch).not.toHaveBeenCalled();
  });
});

describe('collectXViaDeviceFollow fallbacks (all must return undefined, dispatch nothing)', () => {
  const opts = { runId: 'run-1', expectedAccount: '@OverTimeBharat', knownCheckpointIds: [] as string[], maxPostsPerRun: 200 };

  it('missing cookies API', async () => {
    const d = deps({ chromeApi: {} });
    expect(await collectXViaDeviceFollow(opts, d)).toBeUndefined();
    expect(d.dispatchBatch).not.toHaveBeenCalled();
  });

  it('empty ct0', async () => {
    const d = deps({ chromeApi: chromeWithCookies('', `u=${SELF_ID}`) });
    expect(await collectXViaDeviceFollow(opts, d)).toBeUndefined();
    expect(d.dispatchBatch).not.toHaveBeenCalled();
  });

  it('unparsable twid', async () => {
    const d = deps({ chromeApi: chromeWithCookies('csrf', 'garbage') });
    expect(await collectXViaDeviceFollow(opts, d)).toBeUndefined();
    expect(d.dispatchBatch).not.toHaveBeenCalled();
  });

  it('account mismatch (self present but wrong handle)', async () => {
    const wrongUsers = { ...USERS, [SELF_ID]: { id_str: SELF_ID, screen_name: 'SomeoneElse', name: 'X' } };
    const d = deps({
      fetchFn: fakeFetch([payload([{ id: '101', user: '9001' }], wrongUsers)]),
    });
    expect(await collectXViaDeviceFollow(opts, d)).toBeUndefined();
    expect(d.dispatchBatch).not.toHaveBeenCalled();
  });

  it('self never appears in any page', async () => {
    const noSelf = { '9001': USERS['9001'] };
    const d = deps({ fetchFn: fakeFetch([payload([{ id: '101', user: '9001' }], noSelf)]) });
    expect(await collectXViaDeviceFollow(opts, d)).toBeUndefined();
    expect(d.dispatchBatch).not.toHaveBeenCalled();
  });

  it('device_follow non-200 on first page', async () => {
    const d = deps({ fetchFn: fakeFetch(['ERROR']) });
    expect(await collectXViaDeviceFollow(opts, d)).toBeUndefined();
    expect(d.dispatchBatch).not.toHaveBeenCalled();
  });
});

// Wave 23: device_follow fidelity — quoted parents, X Articles, note_tweet
// untruncation, and a STRICT timeline-authors-only watchlist.
describe('mapDeviceFollowRecords Wave 23 fidelity', () => {
  const FIDELITY_USERS = {
    ...USERS,
    '9003': { id_str: '9003', screen_name: 'quotedauthor', name: 'Quoted' },
    '9009': { id_str: '9009', screen_name: 'pollutedguest', name: 'Guest' },
  };

  function fidelityPayload(tweets: Record<string, any>, entries: string[]) {
    return {
      globalObjects: { tweets, users: FIDELITY_USERS },
      timeline: { instructions: [{ addEntries: { entries: entries.map((id) => ({ entryId: `tweet-${id}`, content: {} })) } }] },
    };
  }

  it('emits the quoted parent present in the payload exactly once, with its own author', () => {
    const quoter = tweet('101', '9001');
    quoter.quoted_status_id_str = '201';
    const parent = tweet('201', '9003', 'the quoted parent text');
    parent.quoted_status_id_str = '';
    const pl = fidelityPayload({ '101': quoter, '201': parent }, ['101']);
    const records = mapDeviceFollowRecords(pl, ['101']);
    expect(records.map((r: any) => r.tweet_id)).toEqual(['101', '201']);
    const parentRec = records.find((r: any) => r.tweet_id === '201');
    expect(parentRec.author_handle).toBe('quotedauthor');
    expect(parentRec.clean_text).toBe('the quoted parent text');
    // Dedup: parent also a timeline entry -> still emitted once.
    const pl2 = fidelityPayload({ '101': quoter, '201': parent }, ['101', '201']);
    const records2 = mapDeviceFollowRecords(pl2, ['101', '201']);
    expect(records2.filter((r: any) => r.tweet_id === '201')).toHaveLength(1);
    // Missing quote parent in payload -> no phantom record, no crash.
    const pl3 = fidelityPayload({ '101': quoter }, ['101']);
    expect(mapDeviceFollowRecords(pl3, ['101']).map((r: any) => r.tweet_id)).toEqual(['101']);
  });

  it('preserves ext.article as article_links + a kind=article record, and entities article URLs', () => {
    const withExt = tweet('301', '9001', 'https://x.com/i/article/301');
    withExt.quoted_status_id_str = '';
    (withExt as any).ext = {
      article: {
        id: '301',
        title: 'Big Article',
        content: { blocks: [{ text: 'para one' }, { text: 'para two' }] },
        cover_media: { original_img_url: 'https://pbs.twimg.com/cover.jpg' },
      },
    };
    const entOnly = tweet('302', '9001', 'read this https://t.co/abc');
    entOnly.quoted_status_id_str = '';
    (entOnly.entities as any).urls = [{ url: 'https://t.co/abc', expanded_url: 'https://x.com/i/article/302' }];
    const pl = fidelityPayload({ '301': withExt, '302': entOnly }, ['301', '302']);
    const records = mapDeviceFollowRecords(pl, ['301', '302']);
    const t301 = records.find((r: any) => r.tweet_id === '301' && r.kind === 'tweet');
    expect(t301.article_links).toEqual(['https://x.com/i/article/301']);
    const a301 = records.find((r: any) => r.kind === 'article');
    expect(a301).toMatchObject({
      article_id: '301', tweet_id: '301', title: 'Big Article',
      author_handle: 'coldemailchris', cover_url: 'https://pbs.twimg.com/cover.jpg',
    });
    expect(a301.text).toBe('para one\npara two');
    const t302 = records.find((r: any) => r.tweet_id === '302');
    expect(t302.article_links).toEqual(['https://x.com/i/article/302']);
    expect(records.filter((r: any) => r.kind === 'article')).toHaveLength(1);
  });

  it('prefers ext.note_tweet full text over the truncated compat full_text', () => {
    const long = tweet('401', '9001', 'a very long truncated post… https://t.co/xyz');
    long.quoted_status_id_str = '';
    (long as any).ext = { note_tweet: { text: 'the full untruncated long post text' } };
    const pl = fidelityPayload({ '401': long }, ['401']);
    const records = mapDeviceFollowRecords(pl, ['401']);
    expect(records[0].clean_text).toBe('the full untruncated long post text');
    expect(records[0].raw_text).toBe('the full untruncated long post text');
  });

  it('watchlist is STRICTLY timeline authors: quoted/mentioned guests never pollute it', async () => {
    const quoter = tweet('101', '9001', 'quoting someone');
    quoter.quoted_status_id_str = '201';
    const parent = tweet('201', '9009', 'guest parent text');
    parent.quoted_status_id_str = '';
    const pl = fidelityPayload({ '101': quoter, '201': parent }, ['101']);
    const d = deps({ fetchFn: fakeFetch([pl]) });
    const result = await collectXViaDeviceFollow(
      { runId: 'run-1', expectedAccount: '@overtimebharat', knownCheckpointIds: [], maxPostsPerRun: 200 },
      d,
    );
    expect(result?.ok).toBe(true);
    const watch = (d.onWatchlistHandles as any).mock.calls[0][0] as string[];
    expect(watch).toEqual(['@coldemailchris']);
    expect(watch).not.toContain('@pollutedguest');
    // The quoted parent IS captured as a record (fidelity), just not watchlisted.
    const dispatchedIds = d.dispatchBatch.mock.calls.flatMap((c: any[]) => c[0].map((r: any) => r.tweet_id));
    expect(dispatchedIds).toContain('201');
  });
});

describe('chunkRecordsByBytes', () => {
  it('keeps every serialized chunk under the byte cap and preserves all records', () => {
    const records = Array.from({ length: 60 }, (_, i) => ({
      kind: 'tweet',
      tweet_id: String(1000 + i),
      clean_text: 'x'.repeat(4000),
    }));
    const chunks = chunkRecordsByBytes(records);
    expect(chunks.flat()).toEqual(records);
    for (const chunk of chunks) {
      expect(new TextEncoder().encode(JSON.stringify(chunk)).length).toBeLessThanOrEqual(100 * 1024);
    }
    expect(chunks.length).toBeGreaterThan(1);
  });
});
