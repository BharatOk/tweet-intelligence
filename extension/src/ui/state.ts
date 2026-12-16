/**
 * State priority logic, validation helpers, and formatting utilities for Tweet Intelligence UI.
 */

import { SystemStatusData, ChannelItem } from '../api';

export type MainSystemState = 'blocker' | 'error' | 'partial' | 'paused' | 'running' | 'idle';

export type ConnectionState = 'connected' | 'offline' | 'stale';

/**
 * State priority: blocker > error > partial > paused > running > idle
 */
export function computeMainSystemState(
  status: SystemStatusData | null,
  isOffline: boolean = false
): MainSystemState {
  if (isOffline || !status) {
    return 'error';
  }

  // Blocker checks: account mismatch or DB error
  if (status.accounts && status.accounts.is_matched === false) {
    return 'blocker';
  }

  if (status.db && status.db.status === 'error') {
    return 'blocker';
  }

  // Error checks: any source error or active error
  const xErrors = status.sources?.x?.errors?.length || 0;
  const ytErrors = status.sources?.youtube?.errors?.length || 0;
  const needAttention = status.counters?.need_attention || 0;

  if (xErrors > 0 || ytErrors > 0 || needAttention > 0 || status.sources?.x?.status === 'error' || status.sources?.youtube?.status === 'error') {
    return 'error';
  }

  // Partial checks: partial coverage status
  if (status.sources?.x?.status === 'partial' || status.sources?.youtube?.status === 'partial') {
    return 'partial';
  }

  // Paused checks: active run paused or sources paused
  if (
    status.active_run?.status === 'paused' ||
    status.sources?.x?.status === 'paused' ||
    status.sources?.youtube?.status === 'paused'
  ) {
    return 'paused';
  }

  // Running checks: active run running or sources running
  if (
    status.active_run?.status === 'running' ||
    status.sources?.x?.status === 'running' ||
    status.sources?.youtube?.status === 'running'
  ) {
    return 'running';
  }

  // Default: idle
  return 'idle';
}

/**
 * A control the user just acknowledged (pause/resume), held only until Core's
 * own snapshot agrees. It exists because a busy snapshot retains older counters
 * and must not undo a newer acknowledgement.
 */
export interface RunControlAck {
  runId: string;
  status: 'running' | 'paused';
}

/**
 * Apply a pending control acknowledgement to a status snapshot.
 *
 * Pure, and the only place this rule lives. It returns the *same object* when
 * nothing was applied, which is how the caller knows the acknowledgement has
 * been consumed and can be dropped. Before this, `app.tsx` and `popup.tsx` each
 * re-implemented the rule inline, so the truth about a run's state was split
 * between Core, a `useRef` and a `storage_busy` flag.
 */
export function reconcileBusySnapshot(
  snapshot: SystemStatusData,
  ack: RunControlAck | null
): SystemStatusData {
  if (!ack || !snapshot.storage_busy || snapshot.active_run?.run_id !== ack.runId) {
    return snapshot;
  }
  return { ...snapshot, active_run: { ...snapshot.active_run, status: ack.status } };
}

/**
 * Determine connection status pill state:
 * - 'connected': active snapshot, age <= 15 seconds
 * - 'stale': core responded, but snapshot age > 15 seconds
 * - 'offline': core unreachable or no connection
 */
export function computeConnectionState(
  isOffline: boolean,
  lastSnapshotTimestampMs: number | null,
  nowMs: number = Date.now()
): ConnectionState {
  if (isOffline || lastSnapshotTimestampMs === null) {
    return 'offline';
  }

  const ageMs = nowMs - lastSnapshotTimestampMs;
  if (ageMs > 15000) {
    return 'stale';
  }

  return 'connected';
}

/**
 * Status headline sentence generator.
 * NEVER says "All synced" while gaps or errors exist.
 */
export function getStatusSentence(
  mainState: MainSystemState,
  status: SystemStatusData | null,
  isOffline: boolean
): string {
  if (isOffline) {
    return 'Backend offline — Tweet Intelligence core is not reachable on 127.0.0.1:3010.';
  }

  if (!status) {
    return 'Connecting to Tweet Intelligence...';
  }

  if (mainState === 'blocker') {
    if (status.accounts && status.accounts.is_matched === false) {
      return `Different X account detected (${status.accounts.detected_x_handle || 'None'}). Expected ${status.accounts.expected_x_handle}.`;
    }
    if (status.db?.status === 'error') {
      return 'Database error — unable to verify storage state.';
    }
    return 'Action required — system is blocked.';
  }

  if (status.storage_busy) {
    return 'Storage is busy — displayed counters are from the last verified storage read.';
  }

  if (mainState === 'error') {
    const needAttention = status.counters?.need_attention || 0;
    const llmAttention = status.counters?.llm_needs_attention || 0;
    const totalErrors = (status.sources?.x?.errors?.length || 0) + (status.sources?.youtube?.errors?.length || 0);
    if (llmAttention > 0) {
      const errorsAttention = status.counters?.errors_need_attention ?? Math.max(0, needAttention - llmAttention);
      const errCount = Math.max(errorsAttention, totalErrors);
      return `Attention needed — ${errCount} ${errCount === 1 ? 'error' : 'errors'} · ${llmAttention} LLM.`;
    }
    const count = Math.max(needAttention, totalErrors, 1);
    return `Attention needed — ${count} ${count === 1 ? 'issue needs' : 'issues need'} review.`;
  }

  if (mainState === 'partial') {
    return 'Partial collection — some items or transcripts could not be captured.';
  }

  if (mainState === 'paused') {
    return 'Collection paused by user.';
  }

  if (mainState === 'running') {
    return 'Collection running in background...';
  }

  // Idle state: double check that NO errors or gaps exist
  const hasErrors = (status.counters?.need_attention || 0) > 0 ||
    (status.sources?.x?.errors?.length || 0) > 0 ||
    (status.sources?.youtube?.errors?.length || 0) > 0;

  if (hasErrors) {
    return 'Errors recorded — review required.';
  }

  return 'System ready. No active collection.';
}

export interface ChannelValidationResult {
  isValid: boolean;
  error?: string;
  normalizedInput?: string;
}

/**
 * Channel input validation:
 * - Trims input, max 2048 chars
 * - Rejects video links: "Paste a channel link, not a video link"
 * - Accepts @handle or valid YouTube channel canonical URL
 * - Rejects credentials in URL
 */
export function validateChannelInput(
  rawInput: string,
  existingChannels: ChannelItem[] = []
): ChannelValidationResult {
  if (!rawInput) {
    return { isValid: false, error: 'Please enter a channel @handle or YouTube URL.' };
  }

  const trimmed = rawInput.trim();

  if (trimmed.length > 2048) {
    return { isValid: false, error: 'Channel input must not exceed 2048 characters.' };
  }

  // Check for video link patterns
  const videoPatterns = [
    /youtube\.com\/watch/i,
    /youtu\.be\//i,
    /youtube\.com\/shorts\//i,
    /youtube\.com\/live\//i,
    /[?&]v=[a-zA-Z0-9_-]{11}/i,
  ];

  for (const pattern of videoPatterns) {
    if (pattern.test(trimmed)) {
      return { isValid: false, error: 'Paste a channel link, not a video link' };
    }
  }

  // Check for URL credentials
  if (/^[a-zA-Z]+:\/\/[^@/\s]+:[^@/\s]+@/.test(trimmed)) {
    return { isValid: false, error: 'URL credentials are not permitted.' };
  }

  // If it's a URL, check host
  if (trimmed.startsWith('http://') || trimmed.startsWith('https://')) {
    try {
      const url = new URL(trimmed);
      const host = url.hostname.toLowerCase();
      if (!['youtube.com', 'www.youtube.com', 'm.youtube.com'].includes(host)) {
        return { isValid: false, error: 'Only YouTube channel URLs are supported.' };
      }
    } catch {
      return { isValid: false, error: 'Invalid URL format.' };
    }
  } else {
    // Treat as handle or path
    const cleanHandle = trimmed.startsWith('@') ? trimmed : `@${trimmed}`;
    if (!/^@[a-zA-Z0-9_.\-]{1,100}$/.test(cleanHandle)) {
      return { isValid: false, error: 'Invalid channel handle format.' };
    }
  }

  // Duplicate check
  const isDuplicate = existingChannels.some((c) => {
    const inputLower = trimmed.toLowerCase();
    const handleMatch = c.handle && (
      c.handle.toLowerCase() === inputLower ||
      `@${c.handle.toLowerCase().replace(/^@/, '')}` === inputLower ||
      c.handle.toLowerCase().replace(/^@/, '') === inputLower.replace(/^@/, '')
    );
    const urlMatch = c.channel_url && c.channel_url.toLowerCase() === inputLower;
    const idMatch = c.channel_id && c.channel_id.toLowerCase() === inputLower;
    return Boolean(handleMatch || urlMatch || idMatch);
  });

  if (isDuplicate) {
    return { isValid: false, error: 'Already added' };
  }

  return { isValid: true, normalizedInput: trimmed };
}

/**
 * Generate transcript timestamp link:
 * clicking timestamp opens YouTube at that second.
 */
export function buildTranscriptTimestampUrl(videoId: string, startSeconds: number): string {
  const cleanId = encodeURIComponent(videoId.trim());
  const seconds = Math.max(0, Math.floor(startSeconds));
  return `https://www.youtube.com/watch?v=${cleanId}&t=${seconds}s`;
}

/**
 * Truncate text snippet to max characters (e.g. 150 chars).
 */
export function truncateSnippet(text: string, maxLength: number = 150): string {
  if (!text) return '';
  const trimmed = text.trim();
  if (trimmed.length <= maxLength) return trimmed;
  return `${trimmed.slice(0, maxLength - 1).trimEnd()}…`;
}

/**
 * Format timestamp into readable string.
 */
export function formatFriendlyDate(isoString: string | null | undefined): string {
  if (!isoString) return 'Never';
  try {
    const d = new Date(isoString);
    if (isNaN(d.getTime())) return 'Unknown date';
    return d.toLocaleString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  } catch {
    return 'Unknown date';
  }
}

/**
 * Format seconds into mm:ss or hh:mm:ss
 */
export function formatSeconds(totalSeconds: number): string {
  const s = Math.max(0, Math.floor(totalSeconds));
  const hrs = Math.floor(s / 3600);
  const mins = Math.floor((s % 3600) / 60);
  const secs = s % 60;

  if (hrs > 0) {
    return `${hrs}:${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  }
  return `${mins}:${secs.toString().padStart(2, '0')}`;
}

const HTML_ENTITIES: Record<string, string> = {
  '&amp;': '&',
  '&lt;': '<',
  '&gt;': '>',
  '&quot;': '"',
  '&#39;': "'",
  '&apos;': "'",
  '&#x27;': "'",
  '&#x2F;': '/',
};

/**
 * Decode common HTML entities in a single pass (no double-decoding).
 */
export function decodeHtmlEntities(text: string): string {
  if (!text) return '';
  return text.replace(/&(?:amp|lt|gt|quot|#39|apos|#x27|#x2F);/g, (m) => HTML_ENTITIES[m] ?? m);
}
