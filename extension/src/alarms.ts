/**
 * Alarm triggers and scheduling contracts for Tweet Intelligence extension.
 */

export const ALARM_OUTBOX_REPLAY = 'ti_outbox_replay';
export const ALARM_SCHEDULE_CHECK = 'ti_schedule_check';
export const ALARM_STATUS_POLL = 'ti_status_poll';
export const ALARM_PREFLIGHT_RETRY = 'ti_preflight_retry';
export const ALARM_WATCHLIST_SYNC = 'ti_watchlist_sync';

// Local X scheduled/preflight alarms are retired in favor of cloud X collection.
export const LEGACY_LOCAL_X_ALARMS = [
  ALARM_SCHEDULE_CHECK,
  ALARM_PREFLIGHT_RETRY,
] as const;

export const PREFLIGHT_RETRY_INTERVAL_MINUTES = 15;
export const MAX_PREFLIGHT_RETRIES = 5;

export interface AlarmConfig {
  outboxPeriodMinutes: number;
  schedulePeriodMinutes: number;
  pollPeriodMinutes: number;
  watchlistSyncPeriodMinutes?: number;
}

export const DEFAULT_ALARM_CONFIG: AlarmConfig = {
  outboxPeriodMinutes: 2,
  schedulePeriodMinutes: 5,
  pollPeriodMinutes: 1,
  watchlistSyncPeriodMinutes: 360,
};

/**
 * Explicitly clears legacy local-X-run alarms that may still be persisted in
 * Chrome/Brave alarm storage from earlier extension versions.
 */
export async function clearLegacyLocalXAlarms(): Promise<string[]> {
  if (typeof chrome === 'undefined' || !chrome.alarms?.clear) {
    return [];
  }
  const cleared: string[] = [];
  for (const name of LEGACY_LOCAL_X_ALARMS) {
    try {
      await chrome.alarms.clear(name);
      cleared.push(name);
    } catch {
      // Best-effort cleanup of retired local X alarms.
    }
  }
  return cleared;
}

export async function setupAlarms(config: AlarmConfig = DEFAULT_ALARM_CONFIG): Promise<void> {
  if (typeof chrome === 'undefined' || !chrome.alarms) {
    return;
  }

  // Always clear retired local-X scheduled/preflight alarms persisted from prior versions.
  await clearLegacyLocalXAlarms();

  // Outbox retry alarm
  await chrome.alarms.create(ALARM_OUTBOX_REPLAY, {
    periodInMinutes: config.outboxPeriodMinutes,
  });

  // Background status poll alarm (cloud status / YouTube / bridge health)
  await chrome.alarms.create(ALARM_STATUS_POLL, {
    periodInMinutes: config.pollPeriodMinutes,
  });

  // Silent account-level X watchlist sync alarm (every 6 hours, zero-tab cloud sync)
  await chrome.alarms.create(ALARM_WATCHLIST_SYNC, {
    periodInMinutes: config.watchlistSyncPeriodMinutes ?? 360,
  });
}

export async function schedulePreflightRetry(
  _delayInMinutes: number = PREFLIGHT_RETRY_INTERVAL_MINUTES
): Promise<void> {
  // Retired: local X preflight retries must never schedule background X runs.
  await clearLegacyLocalXAlarms();
}

export async function clearPreflightRetry(): Promise<void> {
  if (typeof chrome === 'undefined' || !chrome.alarms) {
    return;
  }
  await chrome.alarms.clear(ALARM_PREFLIGHT_RETRY);
}

export async function clearAlarms(): Promise<void> {
  if (typeof chrome === 'undefined' || !chrome.alarms) {
    return;
  }
  await chrome.alarms.clearAll();
}
