/**
 * Typed message contracts for Tweet Intelligence extension.
 */

export type ExtensionMessageType =
  | 'PING'
  | 'GET_STATUS'
  | 'RUN_NOW'
  | 'PAUSE_RUN'
  | 'RESUME_RUN'
  | 'CANCEL_RUN'
  | 'REPLAY_OUTBOX'
  | 'CACHE_EMERGENCY_ERROR'
  | 'GET_EMERGENCY_ERROR'
  | 'CLEAR_EMERGENCY_ERROR'
  | 'PREFLIGHT_CHECK'
  | 'START_BACKEND'
  | 'GET_SETUP_ACCOUNT'
  | 'VERIFY_SETUP'
  | 'X_BATCH'
  | 'X_CAPTURE_ERROR'
  | 'EXTRACT_X_DETAIL'
  | 'NAVIGATE_X_DETAIL'
  | 'SET_X_COLLECTION_PAUSED'
  | 'STOP_X_COLLECTION'
  | 'X_CHALLENGE'
  | 'X_NETWORK_STATE'
  | 'X_ACCOUNT_STATE'
  | 'X_CAPTURE_MISS'
  | 'X_CHECKPOINT_UPDATE'
  | 'X_STATUS';

export const X_LIVE_ACTIVITY_STORAGE_KEY = 'x_live_activity';
/** Misses whose sendMessage died in an MV3 restart; the worker drains this on next contact. */
export const X_PENDING_CAPTURE_MISSES_KEY = 'x_pending_capture_misses';
/**
 * A finished scrape whose reply channel died in an MV3 restart. The content
 * script writes its final result here BEFORE sendResponse, so a worker that
 * restarts between "scrape finished" and "finishXRun" can still terminalise
 * the Core run on its next startup instead of leaving it running forever.
 */
export const X_PENDING_FINAL_RESULTS_KEY = 'x_pending_final_results';
export interface XPendingFinalResult {
  run_id: string;
  result: {
    ok: boolean;
    totalSaved: number;
    totalFailed: number;
    totalQueued: number;
    totalTimelineItems?: number;
    error?: string;
  };
  recorded_at: string;
}
export interface XLiveActivity {run_id: string; stage: string; item_id?: string; updated_at: string}

export interface XBatchPayload {
  run_id: string;
  records: any[];
}

export interface XDetailPayload {
  run_id: string;
  tweet_id: string;
  status_url: string;
  expect_thread: boolean;
  expect_article?: boolean;
  expect_quoted_thread?: boolean;
}

export interface XChallengePayload {
  status: 'CHALLENGE_REQUIRED' | 'RATE_LIMITED';
  reason?: string;
  blocked_until?: number;
}

export interface XCaptureMissPayload {
  run_id: string;
  code: 'X_SHOW_MORE_MISSED' | 'X_SHOW_THREAD_MISSED' | 'X_ARTICLE_EXPANSION_MISSED' | 'X_CAPTURE_WEIRD_ISSUE' | 'X_BATCH_ACK_TIMEOUT';
  message: string;
  item_id?: string;
  url?: string;
  scroll_y?: number;
  pause?: boolean;
}

export interface EmergencyErrorPayload {
  message: string;
  stack?: string;
  source: 'ui' | 'worker' | 'network';
  timestamp: string;
}

export interface ExtensionMessage<T = unknown> {
  type: ExtensionMessageType;
  payload?: T;
}

export interface ExtensionResponse<T = unknown> {
  ok: boolean;
  data?: T;
  error?: {
    code: string;
    message: string;
    technical_context?: string;
    retryable?: boolean;
    action?: string;
  };
}
