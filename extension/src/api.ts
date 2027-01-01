/**
 * Typed client calling loopback http://127.0.0.1:3010.
 * Conforms to success { ok: true, data: T } and failure { ok: false, error: ... } envelopes.
 */

export const LOOPBACK_BASE_URL = 'http://127.0.0.1:3010';
export const BRIDGE_BASE_URL = 'http://127.0.0.1:3011';
export const BRIDGE_TOKEN_STORAGE_KEY = 'ti_bridge_token';

export interface DashboardApiTargets {
  baseUrl: string;
  bridgeUrl: string;
}

/**
 * Mega-Wave 114: when the dashboard is served over loopback HTTP (:3011 bridge
 * or :3010 core), talk to that same origin so requests go through the bridge's
 * auto-wake instead of hitting an asleep Core directly (ERR_CONNECTION_REFUSED).
 * Extension/file contexts keep the explicit loopback defaults.
 */
export function resolveDashboardApi(
  loc?: { protocol?: string; hostname?: string; port?: string; origin?: string }
): DashboardApiTargets {
  const l = loc ?? (typeof window !== 'undefined' ? window.location : undefined);
  const protocol = (l?.protocol || '').toLowerCase();
  const host = (l?.hostname || '').toLowerCase();
  const port = l?.port || '';
  if (
    (protocol === 'http:' || protocol === 'https:') &&
    (host === '127.0.0.1' || host === 'localhost') &&
    (port === '3011' || port === '3010') &&
    l?.origin
  ) {
    return { baseUrl: l.origin, bridgeUrl: l.origin };
  }
  return { baseUrl: LOOPBACK_BASE_URL, bridgeUrl: BRIDGE_BASE_URL };
}

export interface ApiErrorDetail {
  code: string;
  message: string;
  retryable?: boolean;
  action?: string;
  details?: Record<string, unknown>;
}

export interface ApiResponse<T = unknown> {
  ok: boolean;
  data?: T;
  error?: ApiErrorDetail;
}

export interface SystemStatusActiveRun {
  run_id: string;
  source: string;
  status: 'running' | 'paused' | 'completed' | 'failed' | 'interrupted';
  created_at: string;
  items_total: number;
  items_saved: number;
  items_updated: number;
  items_failed: number;
}

export interface SystemStatusData {
  disk_space?: { free_bytes?: number; target_dir?: string; status: string; ingestion_paused: boolean; message?: string | null };
  storage_busy?: boolean;
  status_observed_at?: string;
  core_available?: boolean;
  storage_state?: string;
  x_state?: string;
  youtube_state?: string;
  error_counts?: Record<string, number>;
  index_chunks?: number;
  service: string;
  version: string;
  timestamp: string;
  db: {
    status: 'connected' | 'error' | 'uninitialized';
    path: string;
  };
  active_run: SystemStatusActiveRun | null;
  active_runs?: Array<SystemStatusActiveRun | DiagnosticActiveRun>;
  sources: {
    x: {
      status: 'idle' | 'running' | 'paused' | 'error' | 'partial' | 'needs_user';
      last_attempt_at?: string | null;
      last_attempted_at?: string | null;
      last_complete_at?: string | null;
      last_completed_at?: string | null;
      items_count: number | null;
      coverage_until?: string | null;
      coverage_label?: string | null;
      errors: Array<{ code: string; message: string; action?: string; retryable?: boolean }>;
    };
    youtube: {
      status: 'idle' | 'running' | 'paused' | 'error' | 'partial' | 'needs_user';
      last_attempt_at?: string | null;
      last_attempted_at?: string | null;
      last_complete_at?: string | null;
      last_completed_at?: string | null;
      items_count: number | null;
      coverage_until?: string | null;
      coverage_label?: string | null;
      errors: Array<{ code: string; message: string; action?: string; retryable?: boolean }>;
    };
  };
  accounts: {
    expected_x_handle: string;
    detected_x_handle: string | null;
    is_matched: boolean | null;
  };
  counters: {
    new_saved: number | null;
    need_attention: number | null;
    errors_need_attention?: number;
    llm_needs_attention?: number;
    pending: number;
  };
  bookmarks_count?: number;
  bookmarks_status?: string;
  bookmarks_auth_expired?: boolean;
  schedule: {
    next_due_time: string | null;
    time_zone: string;
  };
  storage: {
    data_folder: string;
    free_disk_bytes: number;
    last_backup_at: string | null;
    backup_age_hours?: number | null;
    backup_stale?: boolean;
  };
  media?: {
    total: number;
    downloaded: number;
    processed: number;
    pending_download: number;
    pending_vision: number;
    failed: number;
    unregistered_media_tweets?: number;
  };
}

export interface DiagnosticActiveRun {
  run_id: string;
  source: 'x' | 'youtube' | 'all' | string;
  relevant_date: string;
  status: string;
  started_at: string | null;
  finished_at: string | null;
}

export interface DiagnosticsData {
  engine?: string;
  uptime_s?: number;
  tables?: Record<string, number>;
  index_chunks?: number;
  embed_ready?: boolean;
  data_dir?: string;
  error_counts?: Record<string, number>;
  counters?: {
    need_attention?: number;
    errors_need_attention?: number;
    llm_needs_attention?: number;
  };
  llm?: any;
  media?: SystemStatusData['media'];
  recent_errors?: { from_errors_log?: string[]; errors_log_stale?: boolean; errors_log_age_hours?: number | null; stale_errors_log_lines?: number };
  disk_space?: { free_bytes?: number; target_dir?: string; status?: string; ingestion_paused?: boolean; message?: string | null };
  backup?: {
    last_verified_at?: string | null;
    path?: string | null;
    stale?: boolean;
    age_hours?: number | null;
    lineage_drift?: boolean;
    [key: string]: unknown;
  };
  active_runs: DiagnosticActiveRun[];
  latest_runs?: DiagnosticActiveRun[];
  [key: string]: unknown;
}

export interface ErrorLog {
  code?: string;
  message?: string;
  source?: string;
  facet?: string;
  system_error?: boolean;
  item_id?: string;
  item_url?: string;
  run_id?: string;
  stage?: string;
  action?: string;
  retryable?: boolean;
  resolved?: boolean;
  /** Derived read-only flag: unresolved and not on an active/latest run. */
  stale?: boolean;
  resolved_at?: string;
  first_seen_at?: string;
  last_seen_at?: string;
  timestamp?: string;
  technical_context?: string;
  [key: string]: unknown;
}

/**
 * A bounded, source-filtered page of /v1/errors. The backend has no source
 * filter and its envelope `total` is all-sources, so totals here are counted
 * from the matching items actually seen and never mislabel all-source totals
 * as the source-specific count.
 */
export interface ErrorLogPage {
  items: ErrorLog[];
  total: number;
  has_more: boolean;
  source?: string;
  facet?: string;
  unresolved_only?: boolean;
  total_stale?: number;
  total_historical?: number;
}

export interface PulseData {
  days: number;
  limit: number;
  experts: Array<{ handle: string; posts: number; snippet: string }>;
  articles: Array<{ id: string; title: string; handle: string; ref: string }>;
  visuals: Array<{ tweet_id: string; handle: string; summary: string; serve_url?: string; ref: string }>;
  videos: Array<{ id: string; title: string; channel: string; duration_ms: number; duration: string; boxes: number; ref: string }>;
}

export interface DailyStatsPoint {
  date: string;
  x: number;
  youtube: number;
}

export interface DailyStatsData {
  days: DailyStatsPoint[];
}

export interface ChannelItem {
  channel_id: string;
  channel_url?: string;
  title?: string;
  name?: string;
  handle: string | null;
  rss_url: string;
  enabled: boolean;
  preferred_languages: string[];
  last_checked_at: string | null;
  status: 'active' | 'idle' | 'running' | 'partial' | 'failed' | 'needs_user' | 'error' | 'paused';
  last_error?: string | null;
  retry_after?: string | null;
  last_attempt_at?: string | null;
  last_full_success_at?: string | null;
}

export interface ChannelVideoTrack {
  language?: string;
  is_generated?: boolean;
  content_sha256?: string;
  fetched_at?: string;
  source_cue_count?: number | null;
  cue_count?: number;
  last_cue_end_ms?: number | null;
  content_state?: string;
  completion_error?: string | null;
  has_parent_text?: boolean;
  parent_text_chars?: number;
  has_cues?: boolean;
  chunk_count?: number;
  has_embeddings?: boolean;
  embedding_count?: number;
  embedding_dimensions?: number | null;
  chunks_match_embeddings?: boolean;
  model_name?: string | null;
}

export interface ChannelVideoItem {
  video_id: string;
  title: string;
  url: string;
  published_at: string | null;
  transcript_status: string;
  transcript_error: string | null;
  retry_after?: string | null;
  transcripts?: ChannelVideoTrack[];
}

export interface ChannelVideosResponse {
  channel_id: string;
  items: ChannelVideoItem[];
  total: number;
  limit: number;
  offset: number;
  stored_count?: number;
  pending_count?: number;
  attention_count?: number;
}

export interface ChannelResolveResponse {
  channel_id: string;
  canonical_url: string;
  title: string;
  handle: string | null;
  rss_url: string;
  verified_at: string;
  avatar_url?: string | null;
}

export interface StoredItem {
  id: string;
  kind: 'tweet' | 'thread' | 'article' | 'video';
  author_id?: string;
  author_handle?: string;
  author_name?: string;
  title?: string;
  content_text: string;
  source_url: string;
  published_at?: string;
  collected_at: string;
  content_state: 'complete' | 'partial' | 'preview' | 'unavailable' | 'failed';
  has_unread_media?: boolean;
  thread_coverage_state?: 'unknown' | 'partial' | 'complete';
  thread_nodes?: Array<{
    id: string;
    ordinal: number;
    parent_id?: string;
    author_handle: string;
    text: string;
  }>;
  article_blocks?: Array<{
    id: string;
    block_type: string;
    content: string;
  }>;
  cues?: Array<{
    id: string;
    start_seconds: number;
    duration_seconds: number;
    text: string;
  }>;
  transcript_language?: string;
  transcript_is_generated?: boolean;
  media?: Array<{
    media_index: number;
    media_url: string;
    remote_url?: string;
    local_path?: string;
    serve_url?: string;
    vision_summary?: string;
    status?: string;
  }>;
}

export interface SearchParams {
  query: string;
  kind?: 'all' | 'tweet' | 'thread' | 'article' | 'video';
  author?: string;
  days?: number;
  capture_status?: 'complete' | 'partial' | 'preview' | 'unavailable' | 'failed';
  has_media?: boolean;
  historical?: boolean;
  limit?: number;
  offset?: number;
}

export interface LlmLayerSettings {
  prompt: string;
  request_json: string;
}

export interface LlmSettings {
  enabled: boolean;
  api_key: string;
  model: string;
  endpoint: string;
  headers_json: string;
  response_text_path: string;
  retry_minutes: number;
  seconds_between_calls: number;
  box_min_minutes: number;
  max_input_chars: number;
  short_tweet_batch: number;
  layers: {
    topic_boxes: LlmLayerSettings;
    short_tweet: LlmLayerSettings;
    detailed_description: LlmLayerSettings;
  };
}

export interface LlmErrorEntry {
  at?: string;
  layer?: string;
  ref?: string;
  status?: number | string | null;
  message?: string;
}

export interface LlmQueueBuckets {
  pending?: number;
  waiting?: number;
  needs_attention?: number;
  done?: number;
  ad?: number;
  story?: number;
}

export interface LlmProviderGate {
  paused: boolean;
  until: string | null;
  seconds_remaining: number;
  reason: string;
  status: number | null;
}

export interface LlmStatusData {
  enabled: boolean;
  provider?: string;
  api_key_set: boolean;
  configured: boolean;
  worker_alive: boolean;
  provider_gate?: LlmProviderGate;
  queue: Record<string, LlmQueueBuckets>;
  last_error: LlmErrorEntry | null;
}

export interface RejectedPostItem {
  tweet_id: string;
  url: string;
  author_handle: string | null;
  author_name: string | null;
  posted_at: string | null;
  verdict: string;
  reason: string | null;
  text: string | null;
}

export interface TopicBoxSummary {
  id: string;
  description: string;
  unclassified: boolean;
  chunk_ids: number[];
  est_tokens: number;
  ranges_ms: Array<[number | null, number | null]>;
}

export interface VideoTopicBoxesData {
  video_id: string;
  tracks: Array<{
    language: string | null;
    is_generated: boolean | null;
    status: string;
    chunk_count: number;
    boxes: TopicBoxSummary[];
  }>;
}

export interface LinkedInExpert {
  handle: string;
  slug?: string;
  profile_url: string;
  display_name?: string;
  headline?: string;
  enabled?: boolean;
  status?: string;
  post_count: number;
  media_count: number;
  last_synced_at?: string | null;
  last_post_ts?: number;
  last_error?: string | null;
  created_at?: string;
  updated_at?: string;
}

export interface LinkedInSyncResult {
  status?: string;
  experts_polled?: number;
  posts_fetched?: number;
  fetched?: number;
  saved?: number;
  updated?: number;
  media_upserted?: number;
  missing_optional?: boolean;
  linkedin_feed_missing?: boolean;
  source_url?: string;
  message?: string;
  [key: string]: unknown;
}

export interface LinkedInStatusData {
  expert_count?: number;
  enabled_experts?: number;
  post_count?: number;
  media_count?: number;
  pending_media?: number;
  pending_vision?: number;
  experts_total?: number;
  experts_enabled?: number;
  posts_total?: number;
  media_total?: number;
  last_synced_at?: string | null;
  last_error?: string | null;
  missing_optional?: boolean;
  linkedin_feed_missing?: boolean;
  [key: string]: unknown;
}

export interface SettingsDoc {
  schedule: {
    enabled: boolean;
    x_time: string;
    youtube_time: string;
    time_zone: string;
  };
  accounts: {
    expected_x_handle: string;
    background_policy: 'strict_match' | 'warn_only' | 'visible_on_demand';
    max_posts_per_run?: number;
  };
  channels: {
    auto_discovery_days: number;
    preferred_languages: string[];
    include_shorts: boolean;
    include_live: boolean;
    max_videos_per_channel?: number;
  };
  storage: {
    data_dir: string;
    backup_retention_days: number;
  };
  max_posts_per_run?: number;
  max_videos_per_channel?: number;
}

export class ApiClient {
  baseUrl: string;
  bridgeUrl: string;
  private timeoutMs: number;

  constructor(
    baseUrl: string = LOOPBACK_BASE_URL,
    timeoutMs: number = 8000,
    bridgeUrl: string = BRIDGE_BASE_URL
  ) {
    this.baseUrl = baseUrl.replace(/\/+$/, '');
    this.bridgeUrl = bridgeUrl.replace(/\/+$/, '');
    this.timeoutMs = timeoutMs;
  }

  private shouldAttemptBridgeWake(): boolean {
    return /^http:\/\/(127\.0\.0\.1|localhost):3010$/i.test(this.baseUrl) && this.bridgeUrl.length > 0;
  }

  // Wave 73 Area A P1-1 + Wave 74 Area F P2-2: when ti-core.exe (:3010) has
  // auto-exited after 60s idle, call ti-bridge.exe's loopback-only
  // unauthenticated POST /v1/wake endpoint on :3011 so it auto-spawns Core
  // before we retry the original request once (12s budget for cold wakes
  // under concurrent load).
  private async wakeCoreViaBridge(): Promise<boolean> {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 12000);
    try {
      const res = await fetch(`${this.bridgeUrl}/v1/wake`, {
        method: 'POST',
        signal: controller.signal,
      });
      return res.ok;
    } catch {
      return false;
    } finally {
      clearTimeout(timer);
    }
  }

  // Cold-open bridge wake (Wave 32 + Wave 72 Area A P1-2): when Core (:3010)
  // is not listening (genuine network rejection / TypeError before any bytes
  // reach Core), attempt to wake Core via ti-bridge (:3011) and retry the
  // original request once. Read-only requests also retry non-structured HTTP
  // 503s up to 2 times. Structured backend rejections, HTTP error codes on
  // mutations, malformed envelopes, and deliberate timeouts are NEVER retried.
  private async request<T>(
    path: string,
    options: RequestInit = {},
    timeoutMs: number | null = this.timeoutMs
  ): Promise<ApiResponse<T>> {
    let last = await this.requestOnce<T>(path, options, timeoutMs);
    if (!last.res.ok && last.offline && this.shouldAttemptBridgeWake()) {
      const woken = await this.wakeCoreViaBridge();
      await new Promise((resolve) => setTimeout(resolve, woken ? 250 : 800));
      last = await this.requestOnce<T>(path, options, timeoutMs);
      return last.res;
    }
    // Read-only requests only: GET/HEAD plus the read-only POST /v1/search.
    // Mutations (batches, settings writes, run control) are never replayed
    // when Core already answered with an HTTP response.
    const method = ((options.method || 'GET') as string).toUpperCase();
    const retryableMethod = method === 'GET' || method === 'HEAD' || path.startsWith('/v1/search');
    for (let attempt = 0; attempt < 2 && !last.res.ok; attempt++) {
      const transient = retryableMethod && (last.offline || (last.httpStatus === 503 && !last.structured));
      if (!transient) break;
      await new Promise((resolve) => setTimeout(resolve, 800));
      last = await this.requestOnce<T>(path, options, timeoutMs);
    }
    return last.res;
  }

  private async requestOnce<T>(
    path: string,
    options: RequestInit = {},
    timeoutMs: number | null = this.timeoutMs
  ): Promise<{ res: ApiResponse<T>; offline: boolean; structured: boolean; httpStatus?: number }> {
    const done = (res: ApiResponse<T>, offline = false, structured = false, httpStatus?: number) =>
      ({ res, offline, structured, httpStatus });
    const url = `${this.baseUrl}${path}`;
    const controller = new AbortController();
    const timer = timeoutMs === null ? undefined : setTimeout(() => controller.abort(), timeoutMs);

    try {
      const headers: Record<string, string> = {
        'Content-Type': 'application/json',
        ...((options.headers || {}) as Record<string, string>),
      };
      if (!('Authorization' in headers)) {
        const inj = (globalThis as unknown as { __TI_BRIDGE_TOKEN__?: string }).__TI_BRIDGE_TOKEN__;
        let tok = typeof inj === 'string' && inj ? inj : '';
        if (!tok) {
          try { tok = localStorage.getItem(BRIDGE_TOKEN_STORAGE_KEY) || ''; } catch { tok = ''; }
        }
        if (tok) headers['Authorization'] = 'Bearer ' + tok;
      }

      const res = await fetch(url, {
        ...options,
        headers,
        signal: controller.signal,
      });

      let json: unknown;
      try {
        json = await res.json();
      } catch {
        return done({
          ok: false,
          error: {
            code: 'INVALID_JSON',
            message: `Server returned non-JSON response with HTTP ${res.status}`,
            retryable: true,
          },
        }, false, true, res.status);
      }

      const envelope = json as ApiResponse<T> | null;
      const validObject = envelope !== null && typeof envelope === 'object' && !Array.isArray(envelope);
      const validFailure = validObject && envelope.ok === false && envelope.error
        && typeof envelope.error.code === 'string' && envelope.error.code.trim().length > 0
        && typeof envelope.error.message === 'string' && envelope.error.message.trim().length > 0;
      // Preserve Core's explicit rejection, including retryability and recovery details.
      if (validFailure) return done(envelope, false, true, res.status);

      // HTTP rejection can never acknowledge stored source or a completed action.
      if (res.ok === false) {
        return done({ ok: false, error: {
          code: 'HTTP_ERROR', message: `Server rejected the request with HTTP ${res.status}`,
          retryable: true, details: { http_status: res.status },
        } }, false, false, res.status);
      }
      if (!validObject || envelope.ok !== true
        || !Object.prototype.hasOwnProperty.call(envelope, 'data')
        || Object.prototype.hasOwnProperty.call(envelope, 'error')) {
        return done({ ok: false, error: {
          code: 'INVALID_RESPONSE', message: 'Server returned an invalid API response envelope.', retryable: true,
        } }, false, true, res.status);
      }

      return done(json as ApiResponse<T>, false, false, res.status);
    } catch (err: any) {
      const isAbort = err?.name === 'AbortError';
      return done({
        ok: false,
        error: {
          code: isAbort ? 'TIMEOUT' : 'OFFLINE',
          message: isAbort
            ? `Connection to ${this.baseUrl} timed out after ${timeoutMs}ms`
            : `Cannot reach Tweet Intelligence core at ${this.baseUrl}. Please verify the daemon is running.`,
          retryable: true,
          action: 'Start or check the backend core service on 127.0.0.1:3010.',
        },
      }, !isAbort, false);
    } finally {
      if (timer !== undefined) clearTimeout(timer);
    }
  }

  async getHealth(): Promise<ApiResponse<{ status: string; timestamp: string }>> {
    return this.request<{ status: string; timestamp: string }>('/health');
  }

  async verifySetup(): Promise<ApiResponse<{ database_write_read: boolean; test_row_removed: boolean }>> {
    return this.request('/v1/setup/check', { method: 'POST' });
  }

  async getStatus(): Promise<ApiResponse<SystemStatusData>> {
    return this.request<SystemStatusData>('/v1/status');
  }

  async getDiagnostics(): Promise<ApiResponse<DiagnosticsData>> {
    return this.request<DiagnosticsData>('/v1/diagnostics');
  }

  async getPulse(days: number = 7, limit: number = 10): Promise<ApiResponse<PulseData>> {
    return this.request<PulseData>(`/v1/pulse?days=${days}&limit=${limit}`);
  }

  async getDailyStats(days: number = 30): Promise<ApiResponse<DailyStatsData>> {
    return this.request<DailyStatsData>(`/v1/stats/daily?days=${encodeURIComponent(String(days))}`);
  }

  async getWatchlist(): Promise<ApiResponse<{ handles: string[]; total: number }>> {
    return this.request<{ handles: string[]; total: number }>('/v1/x/watchlist');
  }

  async retryMissingEmbeddings(): Promise<ApiResponse<{ total_backfilled: number; errors: string[] }>> {
    return this.request('/v1/maintenance/backfill-embeddings', { method: 'POST' }, 120000);
  }

  async startRun(
    source: 'all' | 'x' | 'youtube' = 'all',
    trigger: 'manual' | 'scheduled' | 'resume' = 'manual'
  ): Promise<ApiResponse<{ run_id: string; status: string }>> {
    return this.request<{ run_id: string; status: string }>('/v1/runs', {
      method: 'POST',
      body: JSON.stringify({ source, scope: source, trigger }),
    });
  }

  async getRun(runId: string): Promise<ApiResponse<any>> {
    return this.request(`/v1/runs/${encodeURIComponent(runId)}`);
  }

  async reportXCaptureError(runId: string, error: { code: string; message: string; item_id?: string; url?: string; scroll_y?: number }): Promise<ApiResponse<any>> {
    return this.request(`/v1/runs/${encodeURIComponent(runId)}/capture-errors`, {
      method: 'POST', body: JSON.stringify(error),
    });
  }

  async reportXNetwork(runId: string, waiting: boolean): Promise<ApiResponse<any>> {
    return this.request(`/v1/runs/${encodeURIComponent(runId)}/x-network`, {
      method: 'POST', body: JSON.stringify({ waiting }),
    });
  }

  async finishXRun(
    runId: string,
    result: { status: 'completed' | 'partial' | 'failed'; counts: { saved: number; failed: number; queued_at_finish?: number }; error?: string }
  ): Promise<ApiResponse<any>> {
    return this.request(`/v1/runs/${encodeURIComponent(runId)}/finish`, {
      method: 'POST',
      body: JSON.stringify(result),
    });
  }

  async pauseRun(runId: string): Promise<ApiResponse<{ run_id: string; status: string }>> {
    return this.request<{ run_id: string; status: string }>(`/v1/runs/${runId}/pause`, {
      method: 'POST',
    });
  }

  async resumeRun(runId: string, recovery: boolean = false): Promise<ApiResponse<{ run_id: string; status: string }>> {
    return this.request<{ run_id: string; status: string }>(`/v1/runs/${runId}/resume${recovery ? "?recovery=true" : ""}`, {
      method: 'POST',
    });
  }

  async cancelRun(runId: string): Promise<ApiResponse<{ run_id: string; status: string }>> {
    return this.request<{ run_id: string; status: string }>(`/v1/runs/${runId}/cancel`, {
      method: 'POST',
    });
  }

  async postBatches(batch: { run_id: string; source?: string; items?: any[]; records?: any[]; manual_retry?: boolean }): Promise<ApiResponse<any>> {
    // Cold rich-source encoding/writes measured28.4s before response overhead.
    // Allow bounded ingestion headroom; ordinary health/status reads stay at8s.
    const body = JSON.stringify({run_id: batch.run_id, records: batch.records || batch.items || [], ...(batch.manual_retry ? {manual_retry: true} : {})});
    let bytes = new TextEncoder().encode(body);
    if (bytes.length <= 131072) {
      return this.request('/v1/x/batches', {method: 'POST', body}, Math.max(this.timeoutMs, 120000));
    }
    // Consent travels on the final chunk; source bytes/key stay identical on manual retry.
    if (batch.manual_retry) bytes = new TextEncoder().encode(JSON.stringify({run_id: batch.run_id, records: batch.records || batch.items || []}));
    // Stage the whole envelope, including capture metadata and relationships.
    const digest = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes)))
      .map(value => value.toString(16).padStart(2, '0')).join('');
    for (let start = 0, ordinal = 0; start < bytes.length; start += 65536, ordinal++) {
      const part = bytes.subarray(start, start + 65536);
      const final = start + part.length === bytes.length;
      let binary = '';
      for (const value of part) binary += String.fromCharCode(value);
      const response = await this.postChunk({run_id: batch.run_id, item_key: `batch_${digest}`,
        kind: 'batch', ordinal, final, bytes_b64: btoa(binary), ...(final ? {final_sha256: digest, ...(batch.manual_retry ? {manual_retry: true} : {})} : {})});
      if (!response.ok || final) return response;
    }
    throw new Error('Oversized batch contains no transport bytes');
  }

  async postChunk(chunk: {
    run_id?: string;
    item_key: string;
    kind: string;
    source_url?: string;
    ordinal: number;
    final: boolean;
    bytes_b64: string;
    final_sha256?: string;
    manual_retry?: boolean;
  }): Promise<ApiResponse<any>> {
    return this.request('/v1/x/content-chunks', {
      method: 'POST',
      body: JSON.stringify(chunk),
    }, Math.max(this.timeoutMs, 120000));
  }

  async getXCheckpoints(limit: number = 100): Promise<ApiResponse<{ checkpoints: string[]; total: number }>> {
    return this.request<{ checkpoints: string[]; total: number }>(`/v1/x/checkpoints?limit=${limit}`);
  }

  async getXCapturedIds(): Promise<ApiResponse<{ ids: string[]; total: number }>> {
    return this.request<{ ids: string[]; total: number }>('/v1/x/captured-ids', {}, 30000);
  }

  async postXWatchlist(
    handles: string[],
    options?: {
      mode?: 'merge' | 'authoritative';
      force?: boolean;
      source?: string;
      complete_pagination?: boolean;
      total_following?: number;
    }
  ): Promise<ApiResponse<{
    handles: string[];
    total: number;
    mode?: 'merge' | 'authoritative';
    added?: string[];
    removed?: string[];
    shrink_guarded?: boolean;
    dropped?: number;
    dropped_prevented?: number;
  }>> {
    const payload: {
      handles: string[];
      mode?: 'merge' | 'authoritative';
      force?: boolean;
      source?: string;
      complete_pagination?: boolean;
      total_following?: number;
    } = { handles };
    if (options?.mode) payload.mode = options.mode;
    if (options?.force !== undefined) payload.force = options.force;
    if (options?.source) payload.source = options.source;
    if (options?.complete_pagination !== undefined) payload.complete_pagination = options.complete_pagination;
    if (options?.total_following !== undefined) payload.total_following = options.total_following;
    return this.request<{
      handles: string[];
      total: number;
      mode?: 'merge' | 'authoritative';
      added?: string[];
      removed?: string[];
      shrink_guarded?: boolean;
      dropped?: number;
      dropped_prevented?: number;
    }>('/v1/x/watchlist', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }

  async resolveChannel(input: string): Promise<ApiResponse<ChannelResolveResponse>> {
    return this.request<ChannelResolveResponse>('/v1/channels/resolve', {
      method: 'POST',
      body: JSON.stringify({ input }),
    });
  }

  async addChannel(
    channelData: string | { channel_id: string; name?: string; handle?: string; rss_url?: string; preferred_languages?: string[] },
    preferredLanguages?: string[]
  ): Promise<ApiResponse<ChannelItem>> {
    const payload = typeof channelData === 'string'
      ? { channel_id: channelData, preferred_languages: preferredLanguages }
      : {
          channel_id: channelData.channel_id,
          name: channelData.name,
          handle: channelData.handle,
          rss_url: channelData.rss_url,
          preferred_languages: channelData.preferred_languages || preferredLanguages,
        };
    return this.request<ChannelItem>('/v1/channels', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }

  async getChannels(limit: number = 50, offset: number = 0): Promise<ApiResponse<{ channels: ChannelItem[]; total: number }>> {
    const res = await this.request<any>(`/v1/channels?limit=${limit}&offset=${offset}`);
    if (res.ok && res.data) {
      let list: any[] = [];
      let total = 0;
      if (Array.isArray(res.data)) {
        list = res.data;
        total = list.length;
      } else if (res.data.channels && Array.isArray(res.data.channels)) {
        list = res.data.channels;
        total = res.data.total ?? list.length;
      }
      const normalized = list.map((c: any) => ({
        ...c,
        title: c.title || c.name || c.handle || c.channel_id,
        name: c.name || c.title || c.channel_id,
      }));
      return {
        ok: true,
        data: { channels: normalized, total },
      };
    }
    return res as ApiResponse<{ channels: ChannelItem[]; total: number }>;
  }

  async updateChannel(
    channelId: string,
    patch: { enabled?: boolean; preferred_languages?: string[] }
  ): Promise<ApiResponse<ChannelItem>> {
    return this.request<ChannelItem>(`/v1/channels/${channelId}`, {
      method: 'PATCH',
      body: JSON.stringify(patch),
    });
  }

  async deleteChannel(channelId: string): Promise<ApiResponse<{ success: boolean; channel_id: string }>> {
    return this.request<{ success: boolean; channel_id: string }>(`/v1/channels/${channelId}`, {
      method: 'DELETE',
    });
  }

  async getChannelVideos(
    channelId: string,
    limit: number = 100,
    offset: number = 0
  ): Promise<ApiResponse<ChannelVideosResponse>> {
    // The videos endpoint decodes nested transcript artifacts. A large channel
    // (~68 videos) took over 30s under soak load; shorter budgets produced a
    // false "0 of 0". Give the heaviest decode room to finish.
    return this.request<ChannelVideosResponse>(
      `/v1/channels/${encodeURIComponent(channelId)}/videos?limit=${limit}&offset=${offset}`,
      {}, 60000
    );
  }

  async search(params: SearchParams): Promise<ApiResponse<{ items: StoredItem[]; results?: StoredItem[]; total: number; degraded?: boolean }>> {
    return this.request<{ items: StoredItem[]; results?: StoredItem[]; total: number; degraded?: boolean }>('/v1/search', {
      method: 'POST',
      body: JSON.stringify(params),
    }, 30000); // The installed cold-model query took 11s; ordinary API reads remain bounded at 8s.
  }

  async getAuthor(authorId: string): Promise<ApiResponse<{author_id: string; name: string | null; handle: string | null; aliases: string[]}>> {
    return this.request(`/v1/authors/${encodeURIComponent(authorId)}`);
  }

  async updateAuthorAliases(authorId: string, aliases: string[]): Promise<ApiResponse<{aliases: string[]}>> {
    return this.request(`/v1/authors/${encodeURIComponent(authorId)}/aliases`, {
      method: 'PATCH', body: JSON.stringify({aliases}),
    });
  }

  async getTweet(tweetId: string): Promise<ApiResponse<StoredItem>> {
    return this.request<StoredItem>(`/v1/tweets/${tweetId}`);
  }

  async getThread(threadId: string): Promise<ApiResponse<any>> {
    return this.request<any>(`/v1/threads/${threadId}`);
  }

  async getArticle(articleId: string): Promise<ApiResponse<StoredItem>> {
    return this.request<StoredItem>(`/v1/articles/${articleId}`);
  }

  async getTranscript(
    videoId: string,
    language?: string,
    isGenerated?: boolean,
    includeEmbeddings: boolean = true
  ): Promise<ApiResponse<any>> {
    let q = '';
    const parts = [];
    if (language) parts.push(`language=${encodeURIComponent(language)}`);
    if (isGenerated !== undefined) parts.push(`is_generated=${isGenerated}`);
    if (!includeEmbeddings) parts.push('include_embeddings=false');
    if (parts.length > 0) q = `?${parts.join('&')}`;
    return this.request<any>(`/v1/transcripts/${videoId}${q}`);
  }

  /**
   * Bounded, source/facet-filtered read of the error ledger. Passes server-side
   * filters to /v1/errors and uses the authoritative server `total` when the
   * backend sets `filtered: true`, while retaining client-side fallback filtering
   * for legacy/mock responses without `filtered: true`.
   */
  async getErrors(limit: number = 20, offset: number = 0): Promise<ApiResponse<{ items: ErrorLog[]; total: number; has_more?: boolean; total_stale?: number; total_historical?: number }>> {
    return this.request<{ items: ErrorLog[]; total: number; has_more?: boolean; total_stale?: number; total_historical?: number }>(`/v1/errors?limit=${limit}&offset=${offset}`);
  }

  async getErrorLog(
    source?: string,
    cap: number = 100,
    maxPages: number = 20,
    opts?: { facet?: string; unresolvedOnly?: boolean; includeStale?: boolean }
  ): Promise<ApiResponse<ErrorLogPage>> {
    const matched: ErrorLog[] = [];
    let offset = 0;
    let pages = 0;
    let exhausted = false;
    let totalStale: number | undefined;
    let totalHistorical: number | undefined;
    let serverFilteredTotal: number | undefined;
    const facet = opts?.facet;
    const unresolvedOnly = opts?.unresolvedOnly === true;
    const extraQS = [
      opts?.includeStale ? 'include_stale=true' : '',
      source ? `source=${encodeURIComponent(source)}` : '',
      facet ? `facet=${encodeURIComponent(facet)}` : '',
      unresolvedOnly ? 'unresolved_only=true' : '',
    ].filter(Boolean).join('&');
    const qsSuffix = extraQS ? `&${extraQS}` : '';
    while (matched.length < cap && pages < maxPages) {
      const res = await this.request<{ items: ErrorLog[]; total: number; filtered?: boolean; has_more: boolean; total_stale?: number; total_historical?: number }>(
        `/v1/errors?limit=100&offset=${offset}${qsSuffix}`, {}, 30000
      );
      if (!res.ok || !res.data) {
        return { ok: false, error: res.error };
      }
      if (totalStale === undefined) totalStale = res.data.total_stale;
      if (totalHistorical === undefined) totalHistorical = res.data.total_historical;
      if (serverFilteredTotal === undefined && res.data.filtered === true && typeof res.data.total === 'number') {
        serverFilteredTotal = res.data.total;
      }
      const pageItems = res.data.items || [];
      for (const item of pageItems) {
        if (source && item.source !== source) continue;
        if (facet) {
          const itemFacet = String(item.facet || (String(item.source || '').startsWith('system:') ? String(item.source).split(':')[1] : item.source) || '');
          if (itemFacet.toLowerCase() !== facet.toLowerCase()) continue;
        }
        if (unresolvedOnly && item.resolved) continue;
        matched.push(item);
        if (matched.length >= cap) break;
      }
      pages += 1;
      if (!res.data.has_more || pageItems.length === 0) {
        exhausted = true;
        break;
      }
      offset += 100;
    }
    return {
      ok: true,
      data: {
        items: matched,
        total: serverFilteredTotal !== undefined ? serverFilteredTotal : matched.length,
        has_more: !exhausted && matched.length >= cap,
        source,
        facet,
        unresolved_only: unresolvedOnly,
        total_stale: totalStale,
        total_historical: totalHistorical,
      },
    };
  }

  async getYoutubeErrors(cap: number = 100): Promise<ApiResponse<ErrorLogPage>> {
    return this.getErrorLog('youtube', cap);
  }

  async retryError(source: string, itemUrl?: string): Promise<ApiResponse<any>> {
    return this.request('/v1/errors/retry', {
      method: 'POST',
      body: JSON.stringify({ source, item_url: itemUrl }),
    });
  }

  async getSettings(): Promise<ApiResponse<SettingsDoc>> {
    return this.request<SettingsDoc>('/v1/settings');
  }

  async putSettings(settings: SettingsDoc): Promise<ApiResponse<SettingsDoc>> {
    return this.request<SettingsDoc>('/v1/settings', {
      method: 'PUT',
      body: JSON.stringify(settings),
    });
  }

  async getLlmStatus(): Promise<ApiResponse<LlmStatusData>> {
    return this.request<LlmStatusData>('/v1/llm/status');
  }

  async getLlmErrors(limit: number = 10): Promise<ApiResponse<{ items: LlmErrorEntry[] }>> {
    return this.request<{ items: LlmErrorEntry[] }>(`/v1/llm/errors?limit=${limit}`);
  }

  /** Operator's way back from terminal: 'stopped asking until told otherwise', not deleted. */
  async requeueLlmTerminal(table: 'tweets' | 'threads' | 'articles' | 'transcripts', key?: string): Promise<ApiResponse<{ table: string; requeued: number }>> {
    return this.request<{ table: string; requeued: number }>('/v1/llm/requeue', {
      method: 'POST',
      body: JSON.stringify(key ? { table, key } : { table }),
    });
  }

  async testLlm(): Promise<ApiResponse<{ success: boolean; reply?: string; status?: number | null; message?: string }>> {
    // One real model call can outlast ordinary API reads; await its real outcome.
    return this.request('/v1/llm/test', { method: 'POST' }, null);
  }

  async rebuildTopicBoxes(): Promise<ApiResponse<{ boxes_wiped_for_transcripts: number }>> {
    return this.request('/v1/topic-boxes/rebuild', { method: 'POST' }, 60000);
  }

  async getRejectedPosts(
    verdict: 'all' | 'ad' | 'story' = 'all',
    limit: number = 50,
    offset: number = 0
  ): Promise<ApiResponse<{ total: number; items: RejectedPostItem[] }>> {
    return this.request(`/v1/rejected-posts?verdict=${verdict}&limit=${limit}&offset=${offset}`);
  }

  async restoreRejectedPost(tweetId: string): Promise<ApiResponse<{ restored: boolean }>> {
    return this.request(`/v1/rejected-posts/${encodeURIComponent(tweetId)}/restore`, { method: 'POST' });
  }

  async getVideoTopicBoxes(videoId: string): Promise<ApiResponse<VideoTopicBoxesData>> {
    return this.request<VideoTopicBoxesData>(`/v1/videos/${encodeURIComponent(videoId)}/topic-boxes`);
  }

  async createBackup(): Promise<ApiResponse<{ backup_file: string; created_at: string }>> {
    // A full verified snapshot can outlast ordinary API reads. Await its real
    // response or connection failure; an expired read timer cannot cancel it.
    return this.request<{ backup_file: string; created_at: string }>('/v1/backups', {
      method: 'POST',
    }, null);
  }

  async getPins(tag?: string, limit: number = 50): Promise<ApiResponse<{ pins: Array<{ ref: string; kind: string; title: string; author: string; note: string; tag: string; pinned_at: string; pinned_ts: number }>; count: number }>> {
    const qs = new URLSearchParams({ limit: String(limit) });
    if (tag) qs.set('tag', tag);
    return this.request(`/v1/pins?${qs.toString()}`);
  }

  async pinItem(ref: string, note: string = '', tag: string = 'playbook'): Promise<ApiResponse<{ pin: { ref: string; kind: string; title: string; author: string; note: string; tag: string; pinned_at: string; pinned_ts: number } }>> {
    return this.request('/v1/pins', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ref, note, tag }),
    });
  }

  async unpinItem(ref: string): Promise<ApiResponse<{ ref: string; removed: boolean }>> {
    return this.request(`/v1/pins?ref=${encodeURIComponent(ref)}`, { method: 'DELETE' });
  }

  async getLinkedInExperts(): Promise<ApiResponse<{ experts: LinkedInExpert[]; total: number }>> {
    const res = await this.request<any>('/v1/linkedin/experts');
    if (res.ok && res.data) {
      let list: any[] = [];
      let total = 0;
      if (Array.isArray(res.data)) {
        list = res.data;
        total = list.length;
      } else if (Array.isArray(res.data.experts)) {
        list = res.data.experts;
        total = res.data.total ?? list.length;
      }
      const normalized: LinkedInExpert[] = list.map((item: any) => {
        const handle = String(item.handle || item.slug || '').replace(/^@/, '').trim();
        return {
          ...item,
          handle,
          slug: item.slug || handle,
          profile_url: item.profile_url || (handle ? `https://www.linkedin.com/in/${handle}/` : ''),
          display_name: item.display_name || item.name || handle,
          enabled: item.enabled !== undefined ? Boolean(item.enabled) : true,
          post_count: typeof item.post_count === 'number' ? item.post_count : 0,
          media_count: typeof item.media_count === 'number' ? item.media_count : 0,
        };
      });
      return {
        ok: true,
        data: { experts: normalized, total },
      };
    }
    return res as ApiResponse<{ experts: LinkedInExpert[]; total: number }>;
  }

  async addLinkedInExpert(profileUrl: string): Promise<ApiResponse<LinkedInExpert>> {
    return this.request<LinkedInExpert>('/v1/linkedin/experts', {
      method: 'POST',
      body: JSON.stringify({ profile_url: profileUrl }),
    });
  }

  async toggleLinkedInExpert(
    handle: string,
    enabled: boolean
  ): Promise<ApiResponse<LinkedInExpert | { expert?: LinkedInExpert; handle?: string; enabled?: boolean }>> {
    const cleanHandle = handle.replace(/^@/, '').trim();
    return this.request<LinkedInExpert | { expert?: LinkedInExpert; handle?: string; enabled?: boolean }>(
      `/v1/linkedin/experts/${encodeURIComponent(cleanHandle)}`,
      {
        method: 'PATCH',
        body: JSON.stringify({ enabled }),
      }
    );
  }

  async getLinkedInStatus(): Promise<ApiResponse<LinkedInStatusData>> {
    return this.request<LinkedInStatusData>('/v1/linkedin/status');
  }

  async deleteLinkedInExpert(handle: string): Promise<ApiResponse<{ success?: boolean; removed?: boolean; handle?: string }>> {
    const cleanHandle = handle.replace(/^@/, '').trim();
    return this.request<{ success?: boolean; removed?: boolean; handle?: string }>(
      `/v1/linkedin/experts/${encodeURIComponent(cleanHandle)}`,
      { method: 'DELETE' }
    );
  }

  async syncLinkedInNow(): Promise<ApiResponse<LinkedInSyncResult>> {
    return this.request<LinkedInSyncResult>('/v1/linkedin/sync', { method: 'POST' }, 60000);
  }

  async wakeBackend(): Promise<boolean> {
    return this.wakeCoreViaBridge();
  }

  async syncXCloud(): Promise<ApiResponse<any>> {
    return this.request<any>('/v1/x/sync-cloud', { method: 'POST' }, 60000);
  }

  async syncYoutubeNow(): Promise<ApiResponse<any>> {
    return this.request<any>('/v1/youtube/sync', { method: 'POST' }, 60000);
  }
}

const dashboardApi = resolveDashboardApi();
export const defaultApiClient = new ApiClient(dashboardApi.baseUrl, 8000, dashboardApi.bridgeUrl);
