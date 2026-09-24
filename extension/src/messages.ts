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
  | 'X_BATCH'
  | 'STOP_X_COLLECTION'
  | 'X_CHALLENGE'
  | 'X_STATUS';

export interface XBatchPayload {
  run_id: string;
  records: any[];
}

export interface XChallengePayload {
  status: 'CHALLENGE_REQUIRED' | 'RATE_LIMITED';
  reason?: string;
  blocked_until?: number;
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
    retryable?: boolean;
    action?: string;
  };
}
