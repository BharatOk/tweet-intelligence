// Tier 2 zero-DOM X collector (Wave 3B).
//
// Collects the followed-account notification timeline directly via X's signed-in
// web API (device_follow.json) from the service worker: no tab is opened and no
// debugger is attached. Returns `undefined` whenever identity cannot be
// positively verified (missing cookies, unknown self, account mismatch, or an
// API failure on the first page), so the caller falls back to the existing
// Dual-DOM collector untouched.
//
// Identity verification (empirical, 2026-12-13): the classic
// /i/api/1.1/account/settings.json endpoint returns 404 under web session auth,
// and user-lookup endpoints require OAuth1. What DOES work: the `twid` cookie
// carries the numeric user id (`u=<id>`), and device_follow's globalObjects.users
// contains the logged-in user (matched by id_str) with its screen_name. We
// collect pages first, verify identity from that match, and only then dispatch
// any batch — a mismatch discards everything buffered and falls back.
//
// Cookie values are never logged or returned.

export const X_WEB_BEARER =
  'AAAAAAAAAAAAAAAAAAAAANRILgAAAAAAnNwIzUejRCOuH5E6I8xnZz4puTs%3D1Zv7ttfk8LF81IUq16cHjhLTvJu4FA33AGWWjCpTnA';

const DEVICE_FOLLOW_URL = 'https://x.com/i/api/2/notifications/device_follow.json';
const DEFAULT_PAGE_COUNT = 40;
const DEFAULT_MAX_PAGES = 30;
const MAX_CHUNK_BYTES = 100 * 1024; // safely under Core's 128 KiB body cap

export interface XApiDispatchResult {
  ok: boolean;
  saved?: number;
  queued?: boolean;
  rejected?: boolean;
}

export interface XApiCollectorDeps {
  chromeApi: any;
  fetchFn?: (input: any, init?: any) => Promise<any>;
  dispatchBatch: (records: any[], rootIds: string[]) => Promise<XApiDispatchResult>;
  isCancelled: () => boolean;
  waitWhilePaused: () => Promise<void>;
  onDetectedAccount?: (screenName: string) => void;
  onWatchlistHandles?: (handles: string[], mode?: 'merge' | 'authoritative') => void;
}

export interface XApiCollectorOptions {
  runId: string;
  expectedAccount: string;
  knownCheckpointIds: string[];
  retryItemIds?: string[];
  maxPostsPerRun: number;
  maxPages?: number;
  pageCount?: number;
}

export interface XApiCollectResult {
  ok: true;
  totalSaved: number;
  totalFailed: number;
  totalQueued: number;
  totalTimelineItems: number;
  error?: string;
}

const enc = new TextEncoder();

function normalizeHandle(value: unknown): string {
  return String(value || '').trim().replace(/^@+/, '').toLowerCase();
}

/** Parse the numeric user id out of a twid cookie value (`u=<id>`, URI-encoded or plain). */
export function parseTwidUserId(rawValue: unknown): string | null {
  if (typeof rawValue !== 'string' || !rawValue) return null;
  let decoded = rawValue;
  try {
    decoded = decodeURIComponent(rawValue);
  } catch {
    decoded = rawValue;
  }
  const m = decoded.match(/^u=(\d{5,25})$/);
  return m ? m[1] : null;
}

function deviceFollowUrl(pageCount: number, cursor?: string | null): string {
  const params =
    `count=${pageCount}&include_profile_interstitial_type=1&include_blocking=1&include_blocked_by=1` +
    `&include_followed_by=1&include_want_retweets=1&include_mute_edge=1&include_can_dm=1` +
    `&include_can_media_tag=1&include_ext_is_blue_verified=1&include_ext_verified_type=1` +
    `&include_ext_profile_image_shape=1&skip_status=1&cards_platform=Web-12&include_cards=1` +
    `&include_ext_alt_text=true&include_ext_limited_action_results=true&include_quote_count=true` +
    `&include_reply_count=1&tweet_mode=extended&include_ext_views=true&include_entities=true` +
    `&include_user_entities=true&include_ext_media_color=true&include_ext_media_availability=true` +
    `&include_ext_sensitive_media_warning=true&include_ext_trusted_friends_metadata=true` +
    `&send_error_codes=true&simple_quoted_tweet=true` +
    `&ext=mediaStats%2ChighlightedLabel%2CvoiceInfo%2CbirdwatchPivot%2CsuperFollowMetadata%2CunmentionInfo%2CeditControl%2Carticle`;
  return cursor ? `${DEVICE_FOLLOW_URL}?${params}&cursor=${encodeURIComponent(cursor)}` : `${DEVICE_FOLLOW_URL}?${params}`;
}

/** Ordered timeline tweet ids from instructions entries (`tweet-<id>`) ONLY.
 * No fallback to all globalObjects tweet keys: embedded quoted/retweeted/
 * mentioned tweets live in globalObjects too, and treating them as timeline
 * entries pollutes both the watchlist and the archive with stranger rows
 * (Wave 29: this fallback synced 131 handles instead of the 30 device_follow
 * authors). Missing entries -> no timeline ids this page. */
function getAddEntries(payload: any): any[] {
  const instructions = payload?.timeline?.instructions;
  if (!Array.isArray(instructions)) return [];
  const out: any[] = [];
  for (const inst of instructions) {
    if (Array.isArray(inst?.addEntries?.entries)) {
      out.push(...inst.addEntries.entries);
    }
  }
  return out;
}

export function extractTimelineTweetIds(payload: any): string[] {
  const entries = getAddEntries(payload);
  const ids: string[] = [];
  const seen = new Set<string>();
  for (const entry of entries) {
    const m = String(entry?.entryId || '').match(/^tweet-(\d+)$/);
    if (m && !seen.has(m[1])) {
      seen.add(m[1]);
      ids.push(m[1]);
    }
  }
  return ids;
}

/** Bottom pagination cursor from timeline entries, or null. */
export function extractBottomCursor(payload: any): string | null {
  const entries = getAddEntries(payload);
  for (const entry of entries) {
    const cursor = entry?.content?.operation?.cursor;
    if (cursor?.cursorType === 'Bottom' && typeof cursor.value === 'string' && cursor.value) {
      return cursor.value;
    }
  }
  return null;
}

function isoFromTwitterDate(value: unknown): string {
  if (typeof value !== 'string' || !value) return '';
  const ms = Date.parse(value);
  return Number.isFinite(ms) ? new Date(ms).toISOString() : '';
}

function findCoverUrl(obj: any, depth = 0): string {
  if (depth > 6 || !obj) return '';
  if (typeof obj === 'object') {
    for (const k of ['original_img_url', 'url', 'media_url_https']) {
      const v = obj[k];
      if (typeof v === 'string' && v.startsWith('http')) return v;
    }
    for (const v of Object.values(obj)) {
      const r = findCoverUrl(v, depth + 1);
      if (r) return r;
    }
  }
  return '';
}

/** Article payload attached to a tweet (`ext.article` in device_follow, else `article`). */
function tweetArticle(t: any): any {
  const art = t?.ext?.article ?? t?.article;
  return art && typeof art === 'object' ? art : null;
}

/** Canonical X Article links for a tweet: ext.article identity + article URLs in entities. */
function collectArticleLinks(t: any, entities: any): string[] {
  const out: string[] = [];
  const seen = new Set<string>();
  const push = (u: unknown) => {
    const s = String(u || '');
    if (s && !seen.has(s)) { seen.add(s); out.push(s); }
  };
  const art = tweetArticle(t);
  if (art) {
    if (typeof art.url === 'string' && art.url) push(art.url);
    else if (art.id) push(`https://x.com/i/article/${String(art.id)}`);
  }
  for (const u of Array.isArray(entities?.urls) ? entities.urls : []) {
    const exp = String(u?.expanded_url || u?.url || '');
    if (/\/i\/article\/\d+/.test(exp)) push(exp);
  }
  return out;
}

/** Map one globalObjects tweet to a tweet record (+ optional article record). */
function mapOneDeviceFollowTweet(id: string, t: any, users: any): { record: any; article?: any } | null {
  // Long note tweets: compat full_text is truncated ("… https://t.co/…"); the
  // untruncated text rides in ext.note_tweet when the payload carries it.
  const noteText = String(t?.ext?.note_tweet?.text || t?.note_tweet?.text || '');
  const text = noteText || String(t.full_text || t.text || '');
  if (!text) return null;
  const user = users[String(t.user_id_str || '')] || {};
  const handle = String(user.screen_name || '');
  const authorId = t.user_id_str ? String(t.user_id_str) : undefined;
  const entities = t.entities || {};
  const rawMedia = Array.isArray(t.extended_entities?.media) && t.extended_entities.media.length
    ? t.extended_entities.media
    : (Array.isArray(entities.media) ? entities.media : []);
  const media: string[] = Array.from(new Set<string>(
    rawMedia
      .map((m: any) => m?.media_url_https || m?.url || '')
      .filter(Boolean),
  ));
  const postedAt = isoFromTwitterDate(t.created_at);
  const likes = Number(t.favorite_count) || 0;
  const replies = Number(t.reply_count) || 0;
  const reposts = Number(t.retweet_count) || 0;
  const quoteId = t.quoted_status_id_str ? String(t.quoted_status_id_str) : undefined;
  const record = {
    kind: 'tweet',
    tweet_id: String(id),
    url: `https://x.com/${handle || 'i'}/status/${id}`,
    author_id: authorId,
    author_handle: handle,
    author_name: String(user.name || ''),
    raw_text: text,
    clean_text: text,
    timestamp: postedAt || null,
    posted_at: postedAt || null,
    likes,
    replies,
    reposts,
    quote_tweet_id: quoteId,
    metrics: { likes, replies, reposts },
    reply_to: t.in_reply_to_status_id_str ? String(t.in_reply_to_status_id_str) : undefined,
    reply_to_tweet_id: t.in_reply_to_status_id_str ? String(t.in_reply_to_status_id_str) : undefined,
    quote_id: quoteId,
    conversation_id: t.conversation_id_str ? String(t.conversation_id_str) : String(id),
    media,
    hashtags: (Array.isArray(entities.hashtags) ? entities.hashtags : []).map((h: any) => String(h?.text || '')).filter(Boolean),
    links: (Array.isArray(entities.urls) ? entities.urls : []).map((u: any) => u?.expanded_url || u?.url || '').filter(Boolean),
    article_links: collectArticleLinks(t, entities),
    content_state: 'complete',
  };
  const art = tweetArticle(t);
  if (!art?.id) return { record };
  const blocks = Array.isArray(art.content?.blocks) ? art.content.blocks : [];
  const body = blocks.map((b: any) => String(b?.text || '')).filter(Boolean).join('\n')
    || String(art.text || '');
  if (!body) return { record };
  return {
    record,
    article: {
      kind: 'article',
      article_id: String(art.id),
      tweet_id: String(id),
      url: record.url,
      title: String(art.title || ''),
      author_id: authorId,
      author_handle: handle,
      author_name: String(user.name || ''),
      raw_text: body,
      text: body,
      clean_text: body,
      blocks,
      cover_url: findCoverUrl(art.cover_media || {}),
      published_at: postedAt || null,
      posted_at: postedAt || null,
      content_state: 'complete',
    },
  };
}

/**
 * Map globalObjects tweets (in timeline order) to DOM-collector-compatible records.
 * Quoted parents present in the same payload are emitted once, in discovery
 * order after their quoter, instead of leaving a dangling quote_tweet_id.
 */
export function mapDeviceFollowRecords(payload: any, orderedIds: string[]): any[] {
  const tweets = payload?.globalObjects?.tweets || {};
  const users = payload?.globalObjects?.users || {};
  const records: any[] = [];
  const emitted = new Set<string>();
  const queue: string[] = [...orderedIds];
  for (let i = 0; i < queue.length; i++) {
    const id = queue[i];
    if (emitted.has(id)) continue;
    const t = tweets[id];
    if (!t) continue;
    emitted.add(id);
    const mapped = mapOneDeviceFollowTweet(id, t, users);
    if (mapped) {
      records.push(mapped.record);
      if (mapped.article) records.push(mapped.article);
    }
    const quoteId = t.quoted_status_id_str ? String(t.quoted_status_id_str) : '';
    if (quoteId && tweets[quoteId] && !emitted.has(quoteId)) queue.push(quoteId);
  }
  return records;
}

/** Greedily chunk records so each serialized chunk stays under maxBytes. */
export function chunkRecordsByBytes(records: any[], maxBytes: number = MAX_CHUNK_BYTES): any[][] {
  const chunks: any[][] = [];
  let current: any[] = [];
  let currentBytes = 2; // "[]"
  for (const record of records) {
    const size = enc.encode(JSON.stringify(record)).length + 1;
    if (current.length && currentBytes + size > maxBytes) {
      chunks.push(current);
      current = [];
      currentBytes = 2;
    }
    current.push(record);
    currentBytes += size;
  }
  if (current.length) chunks.push(current);
  return chunks;
}

export async function collectXViaDeviceFollow(
  opts: XApiCollectorOptions,
  deps: XApiCollectorDeps,
): Promise<XApiCollectResult | undefined> {
  const cookiesApi = deps.chromeApi?.cookies;
  if (!cookiesApi?.get) return undefined;
  const [ct0, twid] = await Promise.all([
    cookiesApi.get({ url: 'https://x.com', name: 'ct0' }).catch(() => null),
    cookiesApi.get({ url: 'https://x.com', name: 'twid' }).catch(() => null),
  ]);
  const csrf = typeof ct0?.value === 'string' ? ct0.value : '';
  const selfUserId = parseTwidUserId(twid?.value);
  if (!csrf || !selfUserId) return undefined;

  const fetchFn: typeof fetch = deps.fetchFn || fetch;
  const headers = {
    Authorization: `Bearer ${X_WEB_BEARER}`,
    'x-csrf-token': csrf,
    'x-twitter-auth-type': 'OAuth2Session',
    'x-twitter-active-user': 'yes',
  };
  const expected = normalizeHandle(opts.expectedAccount);
  const known = new Set(opts.knownCheckpointIds || []);
  const maxPages = opts.maxPages ?? DEFAULT_MAX_PAGES;
  const pageCount = opts.pageCount ?? DEFAULT_PAGE_COUNT;

  const buffered: any[] = [];
  const bufferedIds = new Set<string>();
  const seenUsers: Record<string, any> = {};
  // Watchlist source of truth: authors of actual timeline entries ONLY
  // (timelineIds -> tweets[id].user_id_str -> users[uid].screen_name).
  // seenUsers (every globalObjects user) also contains quoted / mentioned /
  // retweeted handles and must never pollute the device_follow watchlist.
  const timelineAuthorHandles = new Set<string>();
  let totalTimelineItems = 0;
  let verified = false;
  let selfScreenName = '';
  let cursor: string | null = null;

  for (let page = 0; page < maxPages; page++) {
    if (deps.isCancelled()) {
      return { ok: true, totalSaved: 0, totalFailed: 0, totalQueued: 0, totalTimelineItems };
    }
    let payload: any;
    try {
      const res = await fetchFn(deviceFollowUrl(pageCount, cursor), { headers, credentials: 'include' });
      if (!res?.ok) {
        if (page === 0) return undefined;
        break;
      }
      payload = await res.json();
    } catch {
      if (page === 0) return undefined;
      break;
    }
    if (!payload?.globalObjects?.tweets) {
      if (page === 0) return undefined;
      break;
    }

    Object.assign(seenUsers, payload.globalObjects.users || {});

    if (!verified) {
      const self = seenUsers[selfUserId];
      const screenName = typeof self?.screen_name === 'string' ? self.screen_name : '';
      if (screenName) {
        if (normalizeHandle(screenName) !== expected) return undefined; // wrong account -> DOM guard path
        verified = true;
        selfScreenName = screenName;
      }
    }

    const timelineIds = extractTimelineTweetIds(payload);
    totalTimelineItems += timelineIds.length;
    if (!timelineIds.length) break;

    for (const tid of timelineIds) {
      const tw = payload.globalObjects.tweets?.[tid];
      const uid = tw?.user_id_str ? String(tw.user_id_str) : '';
      const hn = normalizeHandle(payload.globalObjects.users?.[uid]?.screen_name);
      if (hn) timelineAuthorHandles.add(hn);
    }

    for (const record of mapDeviceFollowRecords(payload, timelineIds)) {
      const dedupKey = record.kind === 'article'
        ? `article:${record.article_id || record.tweet_id}`
        : `tweet:${record.tweet_id}`;
      if (known.has(record.tweet_id) || bufferedIds.has(dedupKey)) continue;
      bufferedIds.add(dedupKey);
      buffered.push(record);
    }

    const allKnown = timelineIds.every((id) => known.has(id));
    cursor = extractBottomCursor(payload);
    if ((allKnown && opts.maxPostsPerRun < 1000) || !cursor || buffered.length >= opts.maxPostsPerRun) break;
    await deps.waitWhilePaused();
  }

  if (!verified) return undefined;

  deps.onDetectedAccount?.(selfScreenName);

  const selfNorm = normalizeHandle(selfScreenName);
  const watchlistHandles = [...timelineAuthorHandles]
    .filter((h) => h && h !== selfNorm)
    .sort()
    .map((h) => `@${h}`);
  if (watchlistHandles.length) deps.onWatchlistHandles?.(watchlistHandles, 'merge');

  const records = buffered.slice(0, Math.max(0, opts.maxPostsPerRun));
  let totalSaved = 0;
  let totalFailed = 0;
  let totalQueued = 0;
  let error: string | undefined;
  const chunks = chunkRecordsByBytes(records);
  for (let i = 0; i < chunks.length; i++) {
    const chunk = chunks[i];
    const res = await deps.dispatchBatch(chunk, chunk.map((r) => r.tweet_id));
    if (res.ok) {
      totalSaved += typeof res.saved === 'number' ? res.saved : chunk.length;
      continue;
    }
    const remaining = chunks.slice(i).reduce((n, c) => n + c.length, 0);
    if (res.queued) {
      totalQueued += remaining;
      error = 'X records are retained in the outbox and not yet acknowledged by Core.';
    } else {
      totalFailed += remaining;
      error = 'X records were rejected by Core during API collection.';
    }
    break;
  }

  return {
    ok: true,
    totalSaved,
    totalFailed,
    totalQueued,
    totalTimelineItems,
    ...(error ? { error } : {}),
  };
}
