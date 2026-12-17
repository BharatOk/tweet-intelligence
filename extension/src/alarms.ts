/**
 * Alarm triggers and scheduling contracts for Tweet Intelligence extension.
 */

export const ALARM_OUTBOX_REPLAY = 'ti_outbox_replay';
export const ALARM_SCHEDULE_CHECK = 'ti_schedule_check';
export const ALARM_STATUS_POLL = 'ti_status_poll';
export const ALARM_PREFLIGHT_RETRY = 'ti_preflight_retry';
export const ALARM_WATCHLIST_SYNC = 'ti_watchlist_sync';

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

export async function setupAlarms(config: AlarmConfig = DEFAULT_ALARM_CONFIG): Promise<void> {
  if (typeof chrome === 'undefined' || !chrome.alarms) {
    return;
  }

  // Outbox retry alarm
  await chrome.alarms.create(ALARM_OUTBOX_REPLAY, {
    periodInMinutes: config.outboxPeriodMinutes,
  });

  // Daily schedule check alarm
  await chrome.alarms.create(ALARM_SCHEDULE_CHECK, {
    periodInMinutes: config.schedulePeriodMinutes,
  });

  // Background status poll alarm
  await chrome.alarms.create(ALARM_STATUS_POLL, {
    periodInMinutes: config.pollPeriodMinutes,
  });

  // Silent account-level X watchlist sync alarm (every 6 hours)
  await chrome.alarms.create(ALARM_WATCHLIST_SYNC, {
    periodInMinutes: config.watchlistSyncPeriodMinutes ?? 360,
  });
}

export async function schedulePreflightRetry(
  delayInMinutes: number = PREFLIGHT_RETRY_INTERVAL_MINUTES
): Promise<void> {
  if (typeof chrome === 'undefined' || !chrome.alarms) {
    return;
  }
  await chrome.alarms.create(ALARM_PREFLIGHT_RETRY, {
    delayInMinutes,
  });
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
