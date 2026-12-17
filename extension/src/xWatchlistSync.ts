// D-121: Silent Account-Level X Watchlist Sync (Wave 68).
//
// Zero-tab, zero-DOM, zero-debugger Manifest V3 Service Worker sync that reads
// X's server-side Following list (friends/list.json) using the signed-in web
// session cookies (`auth_token`, `ct0`, `twid`) and extracts every account with
// post notifications enabled (`user.notifications === true`).
//
// Strict Safety Gate:
//   - Any missing/invalid session cookie (`auth_token`, `ct0`, `twid`) aborts.
//   - Any non-200 HTTP response (401/403/429/5xx) or thrown fetch/JSON error
//     on ANY page aborts immediately without calling POST /v1/x/watchlist.
//   - Pagination MUST terminate naturally at `next_cursor_str === "0"` within
//     the safety cap (default 25 pages / 5,000 follows); otherwise aborts so
//     partial data can NEVER drop watched experts.
//   - Cookie values are never logged or returned.

import { defaultApiClient, type ApiResponse } from './api';
import { X_WEB_BEARER, parseTwidUserId } from './xApiCollector';

const FRIENDS_LIST_URL = 'https://x.com/i/api/1.1/friends/list.json';
export const ACCOUNT_SETTINGS_URL = 'https://x.com/i/api/1.1/account/settings.json';
const DEFAULT_PAGE_COUNT = 200;
const DEFAULT_MAX_PAGES = 25;
export const WATCHLIST_SYNC_SOURCE = 'x_friends_notifications_sync';
export const WATCHLIST_SYNC_DEGRADED = 'WATCHLIST_SYNC_DEGRADED';
export const WATCHLIST_SYNC_STATUS_KEY = 'ti_watchlist_sync_status';

export interface WatchlistSyncPayloadOptions {
  mode: 'authoritative';
  source: string;
  complete_pagination: boolean;
  total_following: number;
}

export interface WatchlistSyncDeps {
  chromeApi?: any;
  fetchFn?: (input: any, init?: any) => Promise<any>;
  postWatchlist?: (
    handles: string[],
    options: WatchlistSyncPayloadOptions,
  ) => Promise<ApiResponse<any>>;
}

export interface WatchlistSyncOptions {
  maxPages?: number;
  pageCount?: number;
  expectedAccount?: string;
}

export interface WatchlistSyncResult {
  ok: boolean;
  aborted: boolean;
  reason?: string;
  diagnosticCode?: typeof WATCHLIST_SYNC_DEGRADED;
  httpStatus?: number;
  expectedAccount?: string;
  actualAccount?: string;
  shrinkGuarded?: boolean;
  droppedPrevented?: number;
  handles: string[];
  totalFollowing: number;
  pagesFetched: number;
  completePagination: boolean;
  timestamp?: string;
  response?: ApiResponse<any>;
}

function normalizeHandle(value: unknown): string {
  return String(value || '').trim().replace(/^@+/, '').toLowerCase();
}

export function buildFriendsListUrl(
  selfUserId: string,
  cursor: string = '-1',
  count: number = DEFAULT_PAGE_COUNT,
): string {
  const params = new URLSearchParams({
    user_id: selfUserId,
    count: String(count),
    skip_status: 'true',
    include_user_entities: 'false',
    cursor,
  });
  return `${FRIENDS_LIST_URL}?${params.toString()}`;
}

export async function syncAccountWatchlist(
  deps: WatchlistSyncDeps = {},
  opts: WatchlistSyncOptions = {},
): Promise<WatchlistSyncResult> {
  const chromeApi = deps.chromeApi ?? (typeof chrome !== 'undefined' ? chrome : undefined);
  const cookiesApi = chromeApi?.cookies;
  if (!cookiesApi?.get) {
    return {
      ok: false,
      aborted: true,
      reason: 'cookies_api_unavailable',
      diagnosticCode: WATCHLIST_SYNC_DEGRADED,
      handles: [],
      totalFollowing: 0,
      pagesFetched: 0,
      completePagination: false,
    };
  }

  const [authTokenCookie, ct0Cookie, twidCookie] = await Promise.all([
    cookiesApi.get({ url: 'https://x.com', name: 'auth_token' }).catch(() => null),
    cookiesApi.get({ url: 'https://x.com', name: 'ct0' }).catch(() => null),
    cookiesApi.get({ url: 'https://x.com', name: 'twid' }).catch(() => null),
  ]);

  const selfUserId = parseTwidUserId(twidCookie?.value);
  if (!selfUserId) {
    return {
      ok: false,
      aborted: true,
      reason: 'missing_twid',
      diagnosticCode: WATCHLIST_SYNC_DEGRADED,
      handles: [],
      totalFollowing: 0,
      pagesFetched: 0,
      completePagination: false,
    };
  }

  const authToken = typeof authTokenCookie?.value === 'string' ? authTokenCookie.value : '';
  const csrf = typeof ct0Cookie?.value === 'string' ? ct0Cookie.value : '';
  if (!authToken || !csrf) {
    return {
      ok: false,
      aborted: true,
      reason: 'missing_cookies',
      diagnosticCode: WATCHLIST_SYNC_DEGRADED,
      handles: [],
      totalFollowing: 0,
      pagesFetched: 0,
      completePagination: false,
    };
  }

  const fetchFn: (input: any, init?: any) => Promise<any> = deps.fetchFn || fetch;
  const maxPages = Math.max(1, opts.maxPages ?? DEFAULT_MAX_PAGES);
  const pageCount = Math.max(1, Math.min(200, opts.pageCount ?? DEFAULT_PAGE_COUNT));

  const headers = {
    Authorization: `Bearer ${X_WEB_BEARER}`,
    'x-csrf-token': csrf,
    'x-twitter-auth-type': 'OAuth2Session',
    'x-twitter-active-user': 'yes',
  };

  // Verify signed-in X account matches expectedAccount when configured, preventing wrong-account wipe.
  const expectedHandle = normalizeHandle(opts.expectedAccount);
  if (expectedHandle) {
    let acctRes: any;
    try {
      acctRes = await fetchFn(ACCOUNT_SETTINGS_URL, {
        headers,
        credentials: 'include',
      });
    } catch {
      return {
        ok: false,
        aborted: true,
        reason: 'account_verification_failed',
        diagnosticCode: WATCHLIST_SYNC_DEGRADED,
        expectedAccount: expectedHandle,
        handles: [],
        totalFollowing: 0,
        pagesFetched: 0,
        completePagination: false,
        timestamp: new Date().toISOString(),
      };
    }
    const acctStatus = typeof acctRes?.status === 'number' ? acctRes.status : (acctRes?.ok ? 200 : 0);
    if (!acctRes?.ok || acctStatus !== 200) {
      return {
        ok: false,
        aborted: true,
        reason: 'account_verification_failed',
        diagnosticCode: WATCHLIST_SYNC_DEGRADED,
        httpStatus: acctStatus || undefined,
        expectedAccount: expectedHandle,
        handles: [],
        totalFollowing: 0,
        pagesFetched: 0,
        completePagination: false,
        timestamp: new Date().toISOString(),
      };
    }
    let acctPayload: any;
    try {
      acctPayload = await acctRes.json();
    } catch {
      return {
        ok: false,
        aborted: true,
        reason: 'account_verification_failed',
        diagnosticCode: WATCHLIST_SYNC_DEGRADED,
        expectedAccount: expectedHandle,
        handles: [],
        totalFollowing: 0,
        pagesFetched: 0,
        completePagination: false,
        timestamp: new Date().toISOString(),
      };
    }
    const actualHandle = normalizeHandle(acctPayload?.screen_name);
    if (!actualHandle) {
      return {
        ok: false,
        aborted: true,
        reason: 'account_verification_failed',
        diagnosticCode: WATCHLIST_SYNC_DEGRADED,
        expectedAccount: expectedHandle,
        handles: [],
        totalFollowing: 0,
        pagesFetched: 0,
        completePagination: false,
        timestamp: new Date().toISOString(),
      };
    }
    if (actualHandle !== expectedHandle) {
      return {
        ok: false,
        aborted: true,
        reason: 'wrong_account',
        diagnosticCode: WATCHLIST_SYNC_DEGRADED,
        expectedAccount: expectedHandle,
        actualAccount: actualHandle,
        handles: [],
        totalFollowing: 0,
        pagesFetched: 0,
        completePagination: false,
        timestamp: new Date().toISOString(),
      };
    }
  }

  const bellOnHandles = new Set<string>();
  const seenFollowingKeys = new Set<string>();
  const seenCursors = new Set<string>();
  let cursor = '-1';
  let pagesFetched = 0;
  let completePagination = false;

  for (let page = 0; page < maxPages; page++) {
    if (seenCursors.has(cursor)) {
      return {
        ok: false,
        aborted: true,
        reason: 'cursor_loop',
        diagnosticCode: WATCHLIST_SYNC_DEGRADED,
        handles: [],
        totalFollowing: seenFollowingKeys.size,
        pagesFetched,
        completePagination: false,
      };
    }
    seenCursors.add(cursor);

    let res: any;
    try {
      res = await fetchFn(buildFriendsListUrl(selfUserId, cursor, pageCount), {
        headers,
        credentials: 'include',
      });
    } catch {
      return {
        ok: false,
        aborted: true,
        reason: 'fetch_error',
        diagnosticCode: WATCHLIST_SYNC_DEGRADED,
        handles: [],
        totalFollowing: seenFollowingKeys.size,
        pagesFetched,
        completePagination: false,
      };
    }

    const status = typeof res?.status === 'number' ? res.status : (res?.ok ? 200 : 0);
    if (!res?.ok || status !== 200) {
      return {
        ok: false,
        aborted: true,
        reason: status === 429 ? 'rate_limited' : 'http_error',
        diagnosticCode: WATCHLIST_SYNC_DEGRADED,
        httpStatus: status || undefined,
        handles: [],
        totalFollowing: seenFollowingKeys.size,
        pagesFetched,
        completePagination: false,
      };
    }

    let payload: any;
    try {
      payload = await res.json();
    } catch {
      return {
        ok: false,
        aborted: true,
        reason: 'invalid_json',
        diagnosticCode: WATCHLIST_SYNC_DEGRADED,
        handles: [],
        totalFollowing: seenFollowingKeys.size,
        pagesFetched,
        completePagination: false,
      };
    }

    if (!Array.isArray(payload?.users)) {
      return {
        ok: false,
        aborted: true,
        reason: 'invalid_payload',
        diagnosticCode: WATCHLIST_SYNC_DEGRADED,
        handles: [],
        totalFollowing: seenFollowingKeys.size,
        pagesFetched,
        completePagination: false,
      };
    }

    pagesFetched += 1;

    for (const user of payload.users) {
      const normalized = normalizeHandle(user?.screen_name);
      const key = user?.id_str ? String(user.id_str) : normalized;
      if (key) {
        seenFollowingKeys.add(key);
      }
      if (user?.notifications === true && normalized) {
        bellOnHandles.add(normalized);
      }
    }

    const nextCursor =
      typeof payload.next_cursor_str === 'string'
        ? payload.next_cursor_str
        : (typeof payload.next_cursor === 'number' ? String(payload.next_cursor) : '');

    if (nextCursor === '0') {
      completePagination = true;
      break;
    }
    if (!nextCursor) {
      return {
        ok: false,
        aborted: true,
        reason: 'missing_next_cursor',
        diagnosticCode: WATCHLIST_SYNC_DEGRADED,
        handles: [],
        totalFollowing: seenFollowingKeys.size,
        pagesFetched,
        completePagination: false,
      };
    }
    cursor = nextCursor;
  }

  if (!completePagination) {
    return {
      ok: false,
      aborted: true,
      reason: 'pagination_incomplete',
      diagnosticCode: WATCHLIST_SYNC_DEGRADED,
      handles: [],
      totalFollowing: seenFollowingKeys.size,
      pagesFetched,
      completePagination: false,
    };
  }

  const handles = [...bellOnHandles].sort().map((h) => `@${h}`);
  const totalFollowing = seenFollowingKeys.size;

  if (handles.length === 0) {
    return {
      ok: false,
      aborted: true,
      reason: 'empty_notified_handles',
      diagnosticCode: WATCHLIST_SYNC_DEGRADED,
      handles: [],
      totalFollowing,
      pagesFetched,
      completePagination: true,
    };
  }

  const postWatchlist =
    deps.postWatchlist ||
    ((list: string[], options: WatchlistSyncPayloadOptions) =>
      defaultApiClient.postXWatchlist(list, options));

  const response = await postWatchlist(handles, {
    mode: 'authoritative',
    source: WATCHLIST_SYNC_SOURCE,
    complete_pagination: true,
    total_following: totalFollowing,
  });

  const shrinkGuarded = Boolean(response?.data?.shrink_guarded);
  const droppedPrevented =
    typeof response?.data?.dropped_prevented === 'number'
      ? response.data.dropped_prevented
      : undefined;
  const ok = Boolean(response?.ok);

  return {
    ok,
    aborted: false,
    ...(!ok
      ? {
          reason: response?.error?.code || 'post_failed',
          diagnosticCode: WATCHLIST_SYNC_DEGRADED,
        }
      : shrinkGuarded
        ? {
            reason: 'shrink_guarded',
            diagnosticCode: WATCHLIST_SYNC_DEGRADED,
          }
        : {}),
    ...(shrinkGuarded ? { shrinkGuarded: true } : {}),
    ...(droppedPrevented !== undefined ? { droppedPrevented } : {}),
    handles,
    totalFollowing,
    pagesFetched,
    completePagination: true,
    timestamp: new Date().toISOString(),
    response,
  };
}
