// Unit tests for D-121 Silent Account-Level X Watchlist Sync (Wave 68).
// All chrome cookies, fetch, and Core API calls are mocked; zero tabs or real network.

import { describe, expect, it, vi } from 'vitest';
import {
  ACCOUNT_SETTINGS_URL,
  WATCHLIST_SYNC_DEGRADED,
  WATCHLIST_SYNC_SOURCE,
  buildFriendsListUrl,
  syncAccountWatchlist,
} from './xWatchlistSync';
import { X_WEB_BEARER } from './xApiCollector';

const SELF_ID = '1259132411302088704';

function mockChromeCookies(cookies: {
  auth_token?: string | null;
  ct0?: string | null;
  twid?: string | null;
}) {
  return {
    cookies: {
      get: vi.fn(async ({ name }: { url: string; name: string }) => {
        if (name === 'auth_token') {
          return cookies.auth_token ? { value: cookies.auth_token } : null;
        }
        if (name === 'ct0') {
          return cookies.ct0 ? { value: cookies.ct0 } : null;
        }
        if (name === 'twid') {
          return cookies.twid ? { value: cookies.twid } : null;
        }
        return null;
      }),
    },
  };
}

function defaultChrome() {
  return mockChromeCookies({
    auth_token: 'secret-auth-token',
    ct0: 'csrf-token-123',
    twid: `u%3D${SELF_ID}`,
  });
}

function okPage(users: any[], nextCursorStr: string) {
  return {
    ok: true,
    status: 200,
    json: async () => ({
      users,
      next_cursor_str: nextCursorStr,
    }),
  };
}

describe('syncAccountWatchlist (D-121)', () => {
  it('adds a new bell-ON expert and dispatches authoritative payload with full metadata', async () => {
    const fetchFn = vi.fn(async () =>
      okPage(
        [
          { id_str: '101', screen_name: 'ExistingExpert', notifications: true },
          { id_str: '102', screen_name: 'BrandNewExpert', notifications: true },
        ],
        '0',
      ),
    );
    const postWatchlist = vi.fn(async () => ({
      ok: true,
      data: { handles: ['@brandnewexpert', '@existingexpert'], total: 2 },
    }));

    const res = await syncAccountWatchlist({
      chromeApi: defaultChrome(),
      fetchFn,
      postWatchlist,
    });

    expect(res.ok).toBe(true);
    expect(res.aborted).toBe(false);
    expect(res.completePagination).toBe(true);
    expect(res.totalFollowing).toBe(2);
    expect(res.pagesFetched).toBe(1);
    expect(res.handles).toEqual(['@brandnewexpert', '@existingexpert']);

    expect(fetchFn).toHaveBeenCalledTimes(1);
    expect(fetchFn).toHaveBeenCalledWith(
      buildFriendsListUrl(SELF_ID, '-1', 200),
      {
        credentials: 'include',
        headers: {
          Authorization: `Bearer ${X_WEB_BEARER}`,
          'x-csrf-token': 'csrf-token-123',
          'x-twitter-auth-type': 'OAuth2Session',
          'x-twitter-active-user': 'yes',
        },
      },
    );

    expect(postWatchlist).toHaveBeenCalledTimes(1);
    expect(postWatchlist).toHaveBeenCalledWith(
      ['@brandnewexpert', '@existingexpert'],
      {
        mode: 'authoritative',
        source: WATCHLIST_SYNC_SOURCE,
        complete_pagination: true,
        total_following: 2,
      },
    );
  });

  it('removes a bell-OFF expert while still following them', async () => {
    const fetchFn = vi.fn(async () =>
      okPage(
        [
          { id_str: '101', screen_name: 'ActiveBellExpert', notifications: true },
          { id_str: '102', screen_name: 'MutedFollowExpert', notifications: false },
        ],
        '0',
      ),
    );
    const postWatchlist = vi.fn(async () => ({
      ok: true,
      data: { handles: ['@activebellexpert'], total: 1 },
    }));

    const res = await syncAccountWatchlist({
      chromeApi: defaultChrome(),
      fetchFn,
      postWatchlist,
    });

    expect(res.ok).toBe(true);
    expect(res.aborted).toBe(false);
    expect(res.handles).toEqual(['@activebellexpert']);
    expect(res.totalFollowing).toBe(2);
    expect(postWatchlist).toHaveBeenCalledWith(
      ['@activebellexpert'],
      {
        mode: 'authoritative',
        source: WATCHLIST_SYNC_SOURCE,
        complete_pagination: true,
        total_following: 2,
      },
    );
  });

  it('removes an unfollowed expert absent from complete pagination', async () => {
    // Previously watched @unfollowed_expert is no longer in friends/list.json at all.
    const fetchFn = vi.fn(async () =>
      okPage(
        [
          { id_str: '201', screen_name: 'KeptExpertA', notifications: true },
          { id_str: '202', screen_name: 'KeptExpertB', notifications: true },
          { id_str: '203', screen_name: 'CasualFollow', notifications: false },
        ],
        '0',
      ),
    );
    const postWatchlist = vi.fn(async () => ({
      ok: true,
      data: { handles: ['@keptexperta', '@keptexpertb'], total: 2 },
    }));

    const res = await syncAccountWatchlist({
      chromeApi: defaultChrome(),
      fetchFn,
      postWatchlist,
    });

    expect(res.ok).toBe(true);
    expect(res.handles).toEqual(['@keptexperta', '@keptexpertb']);
    expect(res.handles).not.toContain('@unfollowed_expert');
    expect(postWatchlist).toHaveBeenCalledWith(
      ['@keptexperta', '@keptexpertb'],
      expect.objectContaining({
        mode: 'authoritative',
        complete_pagination: true,
        total_following: 3,
      }),
    );
  });

  it('paginates across multiple pages until next_cursor_str === "0"', async () => {
    const pages = [
      okPage(
        [
          { id_str: '1', screen_name: 'ZetaExpert', notifications: true },
          { id_str: '2', screen_name: 'QuietUser1', notifications: false },
        ],
        'cursor_page_2',
      ),
      okPage(
        [
          { id_str: '3', screen_name: 'AlphaExpert', notifications: true },
          { id_str: '4', screen_name: 'QuietUser2', notifications: false },
        ],
        'cursor_page_3',
      ),
      okPage(
        [
          { id_str: '5', screen_name: 'MidExpert', notifications: true },
        ],
        '0',
      ),
    ];
    let idx = 0;
    const fetchFn = vi.fn(async () => pages[idx++]);
    const postWatchlist = vi.fn(async () => ({ ok: true, data: { total: 3 } }));

    const res = await syncAccountWatchlist({
      chromeApi: defaultChrome(),
      fetchFn,
      postWatchlist,
    });

    expect(res.ok).toBe(true);
    expect(res.aborted).toBe(false);
    expect(res.pagesFetched).toBe(3);
    expect(res.totalFollowing).toBe(5);
    expect(res.completePagination).toBe(true);
    expect(res.handles).toEqual(['@alphaexpert', '@midexpert', '@zetaexpert']);

    expect(fetchFn).toHaveBeenNthCalledWith(1, buildFriendsListUrl(SELF_ID, '-1', 200), expect.any(Object));
    expect(fetchFn).toHaveBeenNthCalledWith(2, buildFriendsListUrl(SELF_ID, 'cursor_page_2', 200), expect.any(Object));
    expect(fetchFn).toHaveBeenNthCalledWith(3, buildFriendsListUrl(SELF_ID, 'cursor_page_3', 200), expect.any(Object));

    expect(postWatchlist).toHaveBeenCalledTimes(1);
    expect(postWatchlist).toHaveBeenCalledWith(
      ['@alphaexpert', '@midexpert', '@zetaexpert'],
      {
        mode: 'authoritative',
        source: WATCHLIST_SYNC_SOURCE,
        complete_pagination: true,
        total_following: 5,
      },
    );
  });

  it('aborts without calling POST when HTTP 429 occurs mid-pagination', async () => {
    let call = 0;
    const fetchFn = vi.fn(async () => {
      call += 1;
      if (call === 1) {
        return okPage(
          [{ id_str: '1', screen_name: 'ExpertOne', notifications: true }],
          'cursor_page_2',
        );
      }
      return { ok: false, status: 429, json: async () => ({ errors: [{ code: 88 }] }) };
    });
    const postWatchlist = vi.fn();

    const res = await syncAccountWatchlist({
      chromeApi: defaultChrome(),
      fetchFn,
      postWatchlist,
    });

    expect(res.ok).toBe(false);
    expect(res.aborted).toBe(true);
    expect(res.reason).toBe('rate_limited');
    expect(res.httpStatus).toBe(429);
    expect(res.completePagination).toBe(false);
    expect(postWatchlist).not.toHaveBeenCalled();
  });

  it('aborts without calling POST when fetch throws mid-pagination or hits maxPages before cursor 0', async () => {
    const throwingFetch = vi.fn()
      .mockResolvedValueOnce(
        okPage([{ id_str: '1', screen_name: 'ExpertOne', notifications: true }], 'c2'),
      )
      .mockRejectedValueOnce(new Error('network reset'));
    const postWatchlist = vi.fn();

    const errRes = await syncAccountWatchlist({
      chromeApi: defaultChrome(),
      fetchFn: throwingFetch,
      postWatchlist,
    });
    expect(errRes.ok).toBe(false);
    expect(errRes.aborted).toBe(true);
    expect(errRes.reason).toBe('fetch_error');
    expect(postWatchlist).not.toHaveBeenCalled();

    let n = 0;
    const cappedFetch = vi.fn(async () => {
      n += 1;
      return okPage(
        [{ id_str: String(n), screen_name: `Expert${n}`, notifications: true }],
        `cursor_${n + 1}`,
      );
    });
    const capRes = await syncAccountWatchlist(
      { chromeApi: defaultChrome(), fetchFn: cappedFetch, postWatchlist },
      { maxPages: 3 },
    );
    expect(capRes.ok).toBe(false);
    expect(capRes.aborted).toBe(true);
    expect(capRes.reason).toBe('pagination_incomplete');
    expect(capRes.pagesFetched).toBe(3);
    expect(postWatchlist).not.toHaveBeenCalled();
  });

  it('aborts safely without fetching or calling POST when twid cookie is missing', async () => {
    const fetchFn = vi.fn();
    const postWatchlist = vi.fn();

    const res = await syncAccountWatchlist({
      chromeApi: mockChromeCookies({
        auth_token: 'secret-auth-token',
        ct0: 'csrf-token-123',
        twid: null,
      }),
      fetchFn,
      postWatchlist,
    });

    expect(res.ok).toBe(false);
    expect(res.aborted).toBe(true);
    expect(res.reason).toBe('missing_twid');
    expect(fetchFn).not.toHaveBeenCalled();
    expect(postWatchlist).not.toHaveBeenCalled();
  });

  it('verifies expectedAccount when configured and aborts on wrong account without calling POST', async () => {
    const fetchFn = vi.fn(async (url: string) => {
      if (url === ACCOUNT_SETTINGS_URL) {
        return {
          ok: true,
          status: 200,
          json: async () => ({ screen_name: 'WrongOtherAccount' }),
        };
      }
      return okPage([{ id_str: '1', screen_name: 'ExpertOne', notifications: true }], '0');
    });
    const postWatchlist = vi.fn();

    const res = await syncAccountWatchlist(
      { chromeApi: defaultChrome(), fetchFn, postWatchlist },
      { expectedAccount: '@BharatExpected' },
    );

    expect(res.ok).toBe(false);
    expect(res.aborted).toBe(true);
    expect(res.reason).toBe('wrong_account');
    expect(res.diagnosticCode).toBe(WATCHLIST_SYNC_DEGRADED);
    expect(res.expectedAccount).toBe('bharatexpected');
    expect(res.actualAccount).toBe('wrongotheraccount');
    expect(fetchFn).toHaveBeenCalledTimes(1);
    expect(fetchFn).toHaveBeenCalledWith(ACCOUNT_SETTINGS_URL, expect.any(Object));
    expect(postWatchlist).not.toHaveBeenCalled();
  });

  it('proceeds with pagination when expectedAccount matches signed-in X account', async () => {
    const fetchFn = vi.fn(async (url: string) => {
      if (url === ACCOUNT_SETTINGS_URL) {
        return {
          ok: true,
          status: 200,
          json: async () => ({ screen_name: 'BharatExpected' }),
        };
      }
      return okPage([{ id_str: '1', screen_name: 'ExpertOne', notifications: true }], '0');
    });
    const postWatchlist = vi.fn(async () => ({ ok: true, data: { total: 1 } }));

    const res = await syncAccountWatchlist(
      { chromeApi: defaultChrome(), fetchFn, postWatchlist },
      { expectedAccount: '@bharatexpected' },
    );

    expect(res.ok).toBe(true);
    expect(res.aborted).toBe(false);
    expect(res.diagnosticCode).toBeUndefined();
    expect(res.handles).toEqual(['@expertone']);
    expect(fetchFn).toHaveBeenCalledTimes(2);
    expect(postWatchlist).toHaveBeenCalledTimes(1);
  });

  it('aborts with WATCHLIST_SYNC_DEGRADED when expectedAccount verification fails', async () => {
    const fetchFn = vi.fn(async () => ({ ok: false, status: 401, json: async () => ({}) }));
    const postWatchlist = vi.fn();

    const res = await syncAccountWatchlist(
      { chromeApi: defaultChrome(), fetchFn, postWatchlist },
      { expectedAccount: '@BharatExpected' },
    );

    expect(res.ok).toBe(false);
    expect(res.aborted).toBe(true);
    expect(res.reason).toBe('account_verification_failed');
    expect(res.diagnosticCode).toBe(WATCHLIST_SYNC_DEGRADED);
    expect(res.httpStatus).toBe(401);
    expect(postWatchlist).not.toHaveBeenCalled();
  });

  it('surfaces shrink_guarded responses with WATCHLIST_SYNC_DEGRADED and droppedPrevented', async () => {
    const fetchFn = vi.fn(async () =>
      okPage([{ id_str: '1', screen_name: 'KeptExpert', notifications: true }], '0'),
    );
    const postWatchlist = vi.fn(async () => ({
      ok: true,
      data: {
        handles: ['@keptexpert'],
        total: 30,
        shrink_guarded: true,
        dropped_prevented: 29,
      },
    }));

    const res = await syncAccountWatchlist({
      chromeApi: defaultChrome(),
      fetchFn,
      postWatchlist,
    });

    expect(res.ok).toBe(true);
    expect(res.aborted).toBe(false);
    expect(res.shrinkGuarded).toBe(true);
    expect(res.droppedPrevented).toBe(29);
    expect(res.reason).toBe('shrink_guarded');
    expect(res.diagnosticCode).toBe(WATCHLIST_SYNC_DEGRADED);
  });
});
