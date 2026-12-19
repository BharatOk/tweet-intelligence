import React, { useState } from 'react';
import { ApiClient } from '../../api';
import { readAllChannels } from '../channel-list';

const steps = ['Welcome', 'Core connection', 'X account', 'YouTube channels', 'Schedule and verification'];

// Wave 94/96 (D-130): the dashboard runs standalone at http://127.0.0.1:3011/ where
// `chrome` is undefined. Standalone mode completes setup end-to-end over HTTP without
// blocking on the retired browser extension.
const chromeAvailable = (): boolean =>
  typeof chrome !== 'undefined' && Boolean((chrome as any)?.runtime?.sendMessage);

const persistOnboarding = async (value: Record<string, unknown>): Promise<void> => {
  if (typeof chrome !== 'undefined' && (chrome as any)?.storage?.local) {
    await chrome.storage.local.set(value as any);
    return;
  }
  try {
    localStorage.setItem('onboarding', JSON.stringify(value.onboarding ?? value));
  } catch { /* storage may be unavailable; setup still completes. */ }
};

export const OnboardingWizard: React.FC<{ api: ApiClient; onClose: () => void }> = ({ api, onClose }) => {
  const standalone = !chromeAvailable();
  const [step, setStep] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [coreReady, setCoreReady] = useState(false);
  const [coreNote, setCoreNote] = useState('');
  const [confirmed, setConfirmed] = useState(standalone);
  const [channelCount, setChannelCount] = useState<number | null>(null);
  const [schedule, setSchedule] = useState({
    x_time: '09:00',
    youtube_time: '09:30',
    time_zone: Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC',
  });
  const [verified, setVerified] = useState(false);
  const [collection, setCollection] = useState('');
  const [collectionRequested, setCollectionRequested] = useState(false);

  const perform = async (fn: () => Promise<void>) => {
    setBusy(true); setError('');
    try { await fn(); }
    catch (err) { setError(err instanceof Error ? err.message : String(err)); }
    finally { setBusy(false); }
  };

  const checkCore = async () => {
    setCoreReady(false); setCoreNote('');
    const health = await api.getHealth();
    if (!health.ok) throw new Error(health.error?.message || 'Core is not reachable at http://127.0.0.1:3011.');
    if (!(health.data as any)?.ready) throw new Error('Core answered, but it is not ready yet.');
    const settings = await api.getSettings();
    if (settings.ok && settings.data?.schedule) setSchedule((s) => ({ ...s, ...(settings.data as any).schedule }));
    setCoreReady(true);
    setCoreNote('Core connected and ready.');
  };

  const verify = async () => {
    setVerified(false);
    if (!/^[0-2]\d:[0-5]\d$/.test(schedule.x_time) || !/^[0-2]\d:[0-5]\d$/.test(schedule.youtube_time)) {
      throw new Error('Use HH:MM 24-hour times for the schedule.');
    }
    try { new Intl.DateTimeFormat('en', { timeZone: schedule.time_zone }); }
    catch { throw new Error('Enter a valid time zone, such as America/New_York.'); }
    const saved = await api.putSettings({ schedule } as any);
    if (!saved.ok) throw new Error(saved.error?.message || 'Could not save settings.');
    const health = await api.getHealth();
    if (!health.ok || !(health.data as any)?.ready) throw new Error('Core health check failed.');
    setVerified(true);
    return { core_ready: true, x_handle: 'cloud-actions', schedule };
  };

  return (
    <section className="panel" aria-label="First-run setup">
      <div className="row"><h2>Setup: {steps[step]} ({step + 1}/{steps.length})</h2><button type="button" onClick={onClose}>Close setup</button></div>
      {error && <p className="error">{error}</p>}
      {step === 0 && <p>Tweet Intelligence runs directly on localhost (http://127.0.0.1:3011) with Cloud X, Bookmarks, LinkedIn, and YouTube sync. This setup verifies Core, optional YouTube channels, and your schedule.</p>}
      {step === 1 && <>
        <p>Core runs on demand behind the localhost bridge (http://127.0.0.1:3011 -&gt; 127.0.0.1:3010). Check Core below to verify connectivity.</p>
        <button type="button" disabled={busy} onClick={() => perform(checkCore)}>Check Core</button>
        <button type="button" disabled={busy} onClick={() => perform(checkCore)}>Start backend</button>
        {coreNote && <p>{coreNote}</p>}
      </>}
      {step === 2 && <>
        <p>Cloud X capture and bookmarks sync run automatically via GitHub Actions (browser extension retired per D-130). No local browser X binding is required.</p>
        <button type="button" disabled={busy} onClick={() => { setConfirmed(true); setError(''); }}>Confirm cloud X sync</button>
      </>}
      {step === 3 && <>
        <p>YouTube is optional. Add channels using the channel manager, then return here.</p>
        <button type="button" disabled={busy} onClick={() => { window.location.hash = '#/channels'; onClose(); }}>Open channel manager</button>
        <button type="button" disabled={busy} onClick={() => perform(async () => {
          setChannelCount(null);
          const channels = await readAllChannels(api);
          setChannelCount(channels.length);
        })}>Check added channels</button>
        {channelCount !== null && <p>{channelCount} YouTube channel(s) configured.</p>}
      </>}
      {step === 4 && <>
        <div className="row">
          <label>X time <input value={schedule.x_time} onChange={(e) => { setSchedule({ ...schedule, x_time: e.target.value }); setVerified(false); }} /></label>
          <label>YouTube time <input value={schedule.youtube_time} onChange={(e) => { setSchedule({ ...schedule, youtube_time: e.target.value }); setVerified(false); }} /></label>
          <label>Time zone <input value={schedule.time_zone} onChange={(e) => { setSchedule({ ...schedule, time_zone: e.target.value }); setVerified(false); }} /></label>
        </div>
        <button type="button" disabled={busy} onClick={() => perform(async () => { await verify(); })}>Save and verify</button>
        <button type="button" disabled={busy || !verified || collectionRequested} onClick={() => {
          setCollectionRequested(true); setError('');
          setCollection('Local X collection is retired; cloud collection runs via GitHub Actions.');
          setCollectionRequested(false);
        }}>Run first collection</button>
        {verified && <p>Setup verified.</p>}
        {collection && <p>{collection}</p>}
      </>}
      <div className="row">
        <button type="button" disabled={busy || step === 0} onClick={() => setStep(step - 1)}>Back</button>
        {step < 4 ? <button type="button" disabled={busy || (step === 1 && !coreReady) || (step === 2 && !confirmed)} onClick={() => setStep(step + 1)}>{step === 3 ? 'Continue without adding channels' : 'Next'}</button>
          : <button type="button" disabled={busy || !verified} onClick={() => perform(async () => {
            const checks = await verify();
            await persistOnboarding({ onboarding: { completed_at: new Date().toISOString(), checks } });
            onClose();
          })}>Finish setup</button>}
      </div>
    </section>
  );
};
