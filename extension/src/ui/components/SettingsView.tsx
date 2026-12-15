/**
 * SettingsView component.
 * Allows configuration of schedule/timezone, X account binding, channel defaults,
 * and storage info. Implements atomic save with rollback on failure.
 */

import React, { useState, useEffect, useRef } from 'react';
import { Save, Database, Shield, Clock, Check, AlertCircle, Tv } from 'lucide-react';
import { ApiClient, LlmSettings, SettingsDoc } from '../../api';
import { OnboardingWizard } from './OnboardingWizard';
import { LlmSettingsCard } from './LlmSettingsCard';

interface SettingsViewProps {
  api: ApiClient;
  coreConnected?: boolean;
  onSaved?: () => Promise<void>;
}

function normalizeSettings(raw: any): SettingsDoc {
  const xTime = raw?.schedule?.x_time || '09:00';
  const [hourStr, minStr] = String(xTime).split(':');
  const legacyHour = raw?.schedule?.local_hour ?? (parseInt(hourStr, 10) || 9);
  const legacyMinute = raw?.schedule?.local_minute ?? (parseInt(minStr, 10) || 0);
  const legacyXTime = `${String(legacyHour).padStart(2, '0')}:${String(legacyMinute).padStart(2, '0')}`;
  const maxPosts = raw?.max_posts_per_run ?? raw?.accounts?.max_posts_per_run ?? raw?.x?.max_posts_per_run ?? 200;
  const maxVideos = raw?.max_videos_per_channel ?? raw?.channels?.max_videos_per_channel ?? raw?.youtube?.max_videos_per_channel ?? 50;

  return {
    schedule: {
      enabled: raw?.schedule?.automatic_enabled ?? raw?.schedule?.enabled ?? true,
      x_time: raw?.schedule?.x_time ?? legacyXTime,
      youtube_time: raw?.schedule?.youtube_time ?? '09:30',
      time_zone: raw?.schedule?.time_zone ?? raw?.schedule?.timezone ?? (Intl.DateTimeFormat().resolvedOptions().timeZone || 'Asia/Kolkata'),
    },
    accounts: {
      expected_x_handle: raw?.accounts?.expected_x_handle ?? raw?.x?.expected_account ?? '@OverTimeBharat',
      background_policy: raw?.accounts?.background_policy ?? raw?.x?.background_policy ?? 'strict_match',
      max_posts_per_run: maxPosts,
    },
    channels: {
      auto_discovery_days: raw?.channels?.auto_discovery_days ?? 7,
      preferred_languages: raw?.channels?.preferred_languages ?? raw?.youtube?.default_languages ?? ['en'],
      include_shorts: raw?.channels?.include_shorts ?? raw?.youtube?.include_shorts ?? true,
      include_live: raw?.channels?.include_live ?? raw?.youtube?.include_live ?? true,
      max_videos_per_channel: maxVideos,
    },
    storage: {
      data_dir: raw?.storage?.data_dir ?? 'data',
      backup_retention_days: raw?.storage?.backup_retention_days ?? raw?.storage?.max_backups ?? 7,
    },
    max_posts_per_run: maxPosts,
    max_videos_per_channel: maxVideos,
  };
}

function isValidScheduleTime(value: string): boolean {
  return /^(?:[01]\d|2[0-3]):[0-5]\d$/.test(value);
}

export const SettingsView: React.FC<SettingsViewProps> = ({ api, coreConnected = true, onSaved }) => {
  const [showSetup, setShowSetup] = useState(() => new URLSearchParams(window.location.search).has('setup'));
  const [copyStatus, setCopyStatus] = useState('');
  const [settings, setSettings] = useState<SettingsDoc | null>(null);
  const [originalSettings, setOriginalSettings] = useState<SettingsDoc | null>(null);
  const [languagesDraft, setLanguagesDraft] = useState<string>('');
  const parseLanguages = (raw: string) => raw.split(',').map((s) => s.trim()).filter(Boolean);
  // Raw `llm` subtree straight from GET /v1/settings (not normalized), passed to LlmSettingsCard.
  const [rawLlm, setRawLlm] = useState<LlmSettings | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [loadRetry, setLoadRetry] = useState(0);
  const [isSaving, setIsSaving] = useState(false);
  const [saveStatus, setSaveStatus] = useState<{ type: 'success' | 'error'; message: string } | null>(null);
  const [isBackingUp, setIsBackingUp] = useState(false);
  const [backupMsg, setBackupMsg] = useState<string | null>(null);
  const mountedRef = useRef(true);
  useEffect(() => {
    mountedRef.current = true;
    return () => { mountedRef.current = false; };
  }, []);
  const scheduleTimesValid = settings !== null &&
    isValidScheduleTime(settings.schedule.x_time) &&
    isValidScheduleTime(settings.schedule.youtube_time);

  useEffect(() => {
    if (settings) return; // Keep unsaved edits through a connection transition.
    if (!coreConnected && loadRetry === 0) {
      setIsLoading(false);
      setLoadError('Core is offline. Settings will load when it reconnects.');
      return;
    }
    let mounted = true;
    setIsLoading(true);
    setLoadError(null);
    api.getSettings().then((res: any) => {
      if (!mounted) return;
      if (res.ok && res.data) {
        const norm = normalizeSettings(res.data);
        setSettings(norm);
        setOriginalSettings(JSON.parse(JSON.stringify(norm)));
        setLanguagesDraft(norm.channels.preferred_languages.join(', '));
        setRawLlm((res.data as any).llm || null);
      } else {
        setLoadError(res.error?.message || 'Could not load settings. Retry when Core is available.');
      }
      setIsLoading(false);
    }).catch((err) => {
      if (mounted) {
        setLoadError(err?.message || 'Could not reach Core.');
        setIsLoading(false);
      }
    });

    return () => {
      mounted = false;
    };
  }, [api, coreConnected, loadRetry]);

  const handleSave = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!settings || isSaving) return;
    if (!e.currentTarget.checkValidity()) { e.currentTarget.reportValidity(); return; }
    if (!isValidScheduleTime(settings.schedule.x_time) || !isValidScheduleTime(settings.schedule.youtube_time)) {
      setSaveStatus({
        type: 'error',
        message: 'Enter valid X and YouTube times in HH:MM format (00:00–23:59) before saving.',
      });
      return;
    }

    setIsSaving(true);
    setSaveStatus(null);

    try {
      const parsedLangs = parseLanguages(languagesDraft);
      const effectiveSettings: SettingsDoc = {
        ...settings,
        channels: {
          ...settings.channels,
          preferred_languages: parsedLangs.length > 0 ? parsedLangs : settings.channels.preferred_languages,
        },
      };
      const payload = {
        ...effectiveSettings,
        max_posts_per_run: effectiveSettings.max_posts_per_run ?? effectiveSettings.accounts?.max_posts_per_run ?? 200,
        max_videos_per_channel: settings.max_videos_per_channel ?? settings.channels?.max_videos_per_channel ?? 50,
        x: {
          max_posts_per_run: settings.max_posts_per_run ?? settings.accounts?.max_posts_per_run ?? 200,
        },
        youtube: {
          max_videos_per_channel: settings.max_videos_per_channel ?? settings.channels?.max_videos_per_channel ?? 50,
        },
      };
      const res = await api.putSettings(payload as any);
      if (!mountedRef.current) return;
      if (res.ok && res.data) {
        const norm = normalizeSettings(res.data);
        setSettings(norm);
        setOriginalSettings(JSON.parse(JSON.stringify(norm)));
        setLanguagesDraft(norm.channels.preferred_languages.join(', '));
        setRawLlm((res.data as any)?.llm ?? rawLlm);
        setSaveStatus({ type: 'success', message: 'Settings saved successfully.' });
        await onSaved?.();
      } else {
        // Rollback on failure
        if (originalSettings) {
          setSettings(JSON.parse(JSON.stringify(originalSettings)));
          setLanguagesDraft(originalSettings.channels.preferred_languages.join(', '));
        }
        setSaveStatus({
          type: 'error',
          message: res.error?.message || 'Failed to save settings. Reverted to previous state.',
        });
      }
    } catch (err: any) {
      if (!mountedRef.current) return;
      if (originalSettings) {
        setSettings(JSON.parse(JSON.stringify(originalSettings)));
        setLanguagesDraft(originalSettings.channels.preferred_languages.join(', '));
      }
      setSaveStatus({
        type: 'error',
        message: err?.message || 'Network exception. Reverted settings to previous state.',
      });
    } finally {
      if (mountedRef.current) setIsSaving(false);
    }
  };

  const handleBackupNow = async () => {
    if (isBackingUp) return;
    setIsBackingUp(true);
    setBackupMsg(null);
    try {
      const res = await api.createBackup();
      if (!mountedRef.current) return;
      if (res.ok) {
        setBackupMsg(`Backup created successfully at ${res.data?.backup_file || 'data/backups'}`);
      } else {
        setBackupMsg(['OFFLINE', 'TIMEOUT'].includes(res.error?.code || '')
          ? `Could not confirm backup completion: ${res.error?.message}. Check Diagnostics for the latest verified backup before retrying.`
          : `Backup failed: ${res.error?.message}`);
      }
    } catch (err: any) {
      if (!mountedRef.current) return;
      setBackupMsg(`Could not confirm backup completion: ${err?.message}. Check Diagnostics for the latest verified backup before retrying.`);
    } finally {
      if (mountedRef.current) setIsBackingUp(false);
    }
  };

  if (showSetup) return <OnboardingWizard api={api} onClose={() => {
    setShowSetup(false); setSettings(null); setLoadRetry(count => count + 1);
    const url = new URL(window.location.href); url.searchParams.delete('setup');
    window.history.replaceState(null, '', url);
  }} />;

  if (isLoading) {
    return (
      <div className="ti-card" style={{ textAlign: 'center', padding: '32px 16px', color: 'var(--text-muted)', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '10px' }}>
        <span>Loading configuration...</span>
        <button type="button" className="btn btn-secondary" onClick={() => setShowSetup(true)}>Run setup</button>
      </div>
    );
  }

  if (!settings) {
    return <div className="ti-card" role="alert" style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
      <p>{loadError || 'Could not load settings.'}</p>
      <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
        <button type="button" className="btn btn-secondary" onClick={() => setLoadRetry((count) => count + 1)}>Retry settings</button>
        <button type="button" className="btn btn-secondary" onClick={() => setShowSetup(true)}>Run setup</button>
      </div>
    </div>;
  }

  return (
    <form onSubmit={handleSave} style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '12px', flexWrap: 'wrap' }}>
        <h2 style={{ fontSize: '18px', fontWeight: 600 }}>Settings & Configuration</h2>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <button type="button" className="btn btn-secondary" onClick={() => setShowSetup(true)}>Run setup</button>
          <button
            type="submit"
            className="btn btn-primary"
            disabled={isSaving || !scheduleTimesValid}
          >
            <Save size={14} />
            <span>{isSaving ? 'Saving...' : 'Save Settings'}</span>
          </button>
        </div>
      </div>

      {saveStatus && (
        <div
          role="alert"
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            padding: '10px 14px',
            borderRadius: '6px',
            backgroundColor: saveStatus.type === 'success' ? 'rgba(16, 185, 129, 0.1)' : 'rgba(239, 68, 68, 0.1)',
            border: `1px solid ${saveStatus.type === 'success' ? '#10B981' : '#EF4444'}`,
            color: saveStatus.type === 'success' ? '#6EE7B7' : '#FCA5A5',
            fontSize: '13px',
          }}
        >
          {saveStatus.type === 'success' ? <Check size={16} /> : <AlertCircle size={16} />}
          <span>{saveStatus.message}</span>
        </div>
      )}

      {!scheduleTimesValid && (
        <div role="alert" style={{ color: '#FCA5A5', fontSize: '13px' }}>
          Enter valid X and YouTube times in HH:MM format (00:00–23:59) before saving.
        </div>
      )}

      {/* Schedule Section */}
      <div className="ti-card">
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
          <Clock size={16} style={{ color: 'var(--accent-light)' }} />
          <h3 style={{ fontSize: '14px', fontWeight: 600 }}>Daily Ingestion Schedule</h3>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
          <div>
            <label htmlFor="ti-setting-0" style={{ fontSize: '12px', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>
              X Collection Time
            </label>
            <input
              id="ti-setting-0"
              type="time"
              className="form-input"
              value={settings.schedule.x_time}
              onChange={(e) =>
                setSettings({
                  ...settings,
                  schedule: { ...settings.schedule, x_time: e.target.value },
                })
              }
            />
          </div>

          <div>
            <label htmlFor="ti-setting-1" style={{ fontSize: '12px', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>
              YouTube Collection Time
            </label>
            <input
              id="ti-setting-1"
              type="time"
              className="form-input"
              value={settings.schedule.youtube_time}
              onChange={(e) =>
                setSettings({
                  ...settings,
                  schedule: { ...settings.schedule, youtube_time: e.target.value },
                })
              }
            />
          </div>

          <div style={{ gridColumn: 'span 2' }}>
            <label htmlFor="ti-setting-2" style={{ fontSize: '12px', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>
              Time Zone
            </label>
            <input
              id="ti-setting-2"
              type="text"
              className="form-input"
              value={settings.schedule.time_zone}
              onChange={(e) =>
                setSettings({
                  ...settings,
                  schedule: { ...settings.schedule, time_zone: e.target.value },
                })
              }
            />
          </div>
        </div>
      </div>

      {/* Accounts Policy Section */}
      <div className="ti-card">
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
          <Shield size={16} style={{ color: 'var(--accent-light)' }} />
          <h3 style={{ fontSize: '14px', fontWeight: 600 }}>X Account Binding</h3>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
          <div>
            <label htmlFor="ti-setting-3" style={{ fontSize: '12px', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>
              Expected X Handle
            </label>
            <input
              id="ti-setting-3"
              type="text"
              className="form-input"
              value={settings.accounts.expected_x_handle}
              onChange={(e) =>
                setSettings({
                  ...settings,
                  accounts: { ...settings.accounts, expected_x_handle: e.target.value },
                })
              }
            />
          </div>

          <div>
            <label htmlFor="ti-setting-4" style={{ fontSize: '12px', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>
              Account Mismatch Policy
            </label>
            <select
              id="ti-setting-4"
              className="form-input"
              value={settings.accounts.background_policy}
              onChange={(e) =>
                setSettings({
                  ...settings,
                  accounts: {
                    ...settings.accounts,
                    background_policy: e.target.value as SettingsDoc['accounts']['background_policy'],
                  },
                })
              }
            >
              <option value="strict_match">Strict Match (Block collection on mismatch)</option>
              <option value="warn_only">Legacy warn-only setting (mismatches blocked)</option>
              <option value="visible_on_demand">Visible on demand (mismatches blocked)</option>
            </select>
          </div>

          <div>
            <label htmlFor="ti-setting-5" style={{ fontSize: '12px', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>
              Max Posts Per Run
            </label>
            <input
              id="ti-setting-5"
              type="number"
              required
              min={1}
              max={5000}
              className="form-input"
              value={Number.isNaN(settings.max_posts_per_run) ? '' : settings.max_posts_per_run ?? settings.accounts.max_posts_per_run ?? 200}
              onChange={(e) => {
                const val = e.currentTarget.valueAsNumber;
                setSettings({
                  ...settings,
                  max_posts_per_run: val,
                  accounts: {
                    ...settings.accounts,
                    max_posts_per_run: val,
                  },
                });
              }}
            />
          </div>
        </div>
      </div>

      {/* Channel Defaults Section */}
      <div className="ti-card">
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
          <Tv size={16} style={{ color: 'var(--accent-light)' }} />
          <h3 style={{ fontSize: '14px', fontWeight: 600 }}>YouTube Channel Defaults</h3>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
          <div>
            <label htmlFor="ti-setting-6" style={{ fontSize: '12px', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>
              Auto-Discovery Window (Days)
            </label>
            <input
              id="ti-setting-6"
              type="number"
              required
              min={1}
              max={90}
              className="form-input"
              value={Number.isNaN(settings.channels.auto_discovery_days) ? '' : settings.channels.auto_discovery_days}
              onChange={(e) =>
                setSettings({
                  ...settings,
                  channels: {
                    ...settings.channels,
                    auto_discovery_days: e.currentTarget.valueAsNumber,
                  },
                })
              }
            />
          </div>

          <div>
            <label htmlFor="ti-setting-7" style={{ fontSize: '12px', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>
              Preferred Languages (comma-separated)
            </label>
            <input
              id="ti-setting-7"
              type="text"
              className="form-input"
              value={languagesDraft}
              onChange={(e) => setLanguagesDraft(e.target.value)}
              onBlur={() => {
                const parsed = parseLanguages(languagesDraft);
                setSettings({
                  ...settings,
                  channels: {
                    ...settings.channels,
                    preferred_languages: parsed,
                  },
                });
                setLanguagesDraft(parsed.join(', '));
              }}
            />
          </div>

          <div style={{ gridColumn: 'span 2' }}>
            <label htmlFor="ti-setting-8" style={{ fontSize: '12px', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>
              Max Videos Per Channel Sync
            </label>
            <input
              id="ti-setting-8"
              type="number"
              required
              min={1}
              max={500}
              className="form-input"
              value={Number.isNaN(settings.max_videos_per_channel) ? '' : settings.max_videos_per_channel ?? settings.channels.max_videos_per_channel ?? 50}
              onChange={(e) => {
                const val = e.currentTarget.valueAsNumber;
                setSettings({
                  ...settings,
                  max_videos_per_channel: val,
                  channels: {
                    ...settings.channels,
                    max_videos_per_channel: val,
                  },
                });
              }}
            />
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <label style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '12px', color: 'var(--text-primary)', cursor: 'pointer' }}>
              <input
                type="checkbox"
                checked={settings.channels.include_shorts}
                onChange={(e) =>
                  setSettings({
                    ...settings,
                    channels: {
                      ...settings.channels,
                      include_shorts: e.target.checked,
                    },
                  })
                }
                style={{ width: '16px', height: '16px', accentColor: 'var(--accent)' }}
              />
              <span>Include YouTube Shorts</span>
            </label>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <label style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '12px', color: 'var(--text-primary)', cursor: 'pointer' }}>
              <input
                type="checkbox"
                checked={settings.channels.include_live}
                onChange={(e) =>
                  setSettings({
                    ...settings,
                    channels: {
                      ...settings.channels,
                      include_live: e.target.checked,
                    },
                  })
                }
                style={{ width: '16px', height: '16px', accentColor: 'var(--accent)' }}
              />
              <span>Include Archived Live Streams</span>
            </label>
          </div>
        </div>
      </div>

      {/* AI Understanding (LLM) — own save/status/test/rebuild per the section-B brief */}
      <LlmSettingsCard api={api} coreConnected={coreConnected} llmDoc={rawLlm} />

      <div className="ti-card">
        <h3>Assistant connection</h3>
        <p>Merge this native stdio MCP entry into your assistant configuration. Preserve existing entries, including YourMemory. Uses the local <code>ti-mcp.exe</code> stdio server. A cloud assistant may send selected archive results outside this computer.</p>
        <div>
          <button type="button" className="btn btn-secondary" onClick={async () => {
            try {
              await navigator.clipboard.writeText(JSON.stringify({ mcpServers: { 'tweet-intelligence': {
                command: 'ti-mcp.exe', args: [],
              } } }, null, 2));
              setCopyStatus('Copied MCP entry. Merge it into your existing configuration; do not replace other entries.');
            } catch { setCopyStatus('Could not copy. Allow clipboard access and retry.'); }
          }}>Copy MCP configuration</button>
        </div>
        {copyStatus && <p role="status">{copyStatus}</p>}
      </div>

      {/* Storage & Maintenance */}
      <div className="ti-card">
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
          <Database size={16} style={{ color: 'var(--accent-light)' }} />
          <h3 style={{ fontSize: '14px', fontWeight: 600 }}>Storage & Maintenance</h3>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
          <div>
            <label htmlFor="ti-setting-9" style={{ fontSize: '12px', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>
              Data Directory (Read-only)
            </label>
            <input
              id="ti-setting-9"
              type="text"
              className="form-input"
              value={settings.storage.data_dir}
              readOnly
              style={{ opacity: 0.7, cursor: 'not-allowed' }}
            />
          </div>

          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', paddingTop: '8px' }}>
            <div>
              <div style={{ fontSize: '13px', fontWeight: 500 }}>Database Backups</div>
              <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                Safe snapshot verification before pruning old copies
              </div>
            </div>

            <button
              type="button"
              className="btn btn-secondary"
              onClick={handleBackupNow}
              disabled={isBackingUp}
            >
              {isBackingUp ? 'Backing up...' : 'Create Backup Now'}
            </button>
          </div>

          {backupMsg && (
            <div style={{ fontSize: '12px', color: 'var(--accent-light)', marginTop: '4px' }}>
              {backupMsg}
            </div>
          )}
        </div>
      </div>
    </form>
  );
};
