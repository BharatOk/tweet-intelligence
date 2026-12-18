import React, { useEffect, useRef, useState } from 'react';
import { ApiClient } from '../../api';
import { ExtensionResponse } from '../../messages';
import { readAllChannels } from '../channel-list';

const steps = ['Welcome', 'Core connection', 'X account', 'YouTube channels', 'Schedule and verification'];

// Wave 94: the dashboard also runs standalone at http://127.0.0.1:3011/ where
// `chrome` is undefined - never reference it unguarded.
const chromeAvailable = (): boolean =>
  typeof chrome !== 'undefined' && Boolean((chrome as any)?.runtime?.sendMessage);

const openTab = (url: string): void => {
  if (typeof chrome !== 'undefined' && (chrome as any)?.tabs?.create) {
    void chrome.tabs.create({ url });
    return;
  }
  window.open(url, '_blank', 'noopener,noreferrer');
};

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
  const [step, setStep] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [coreReady, setCoreReady] = useState(false);
  const [handle, setHandle] = useState('');
  const [confirmed, setConfirmed] = useState(false);
  const [channelCount, setChannelCount] = useState<number | null>(null);
  const [schedule, setSchedule] = useState({ enabled: true, x_time: '09:00', youtube_time: '09:30', time_zone: Intl.DateTimeFormat().resolvedOptions().timeZone });
  const [verified, setVerified] = useState(false);
  const [collection, setCollection] = useState('First collection not yet verified.');
  const [collectionRequested, setCollectionRequested] = useState(false);
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => { heading.current?.focus(); setError(''); }, [step]);

  const perform = async (action: () => Promise<void>) => {
    setBusy(true); setError('');
    try { await action(); } catch (err: any) { setError(err?.message || 'Could not complete this step. Retry.'); }
    finally { setBusy(false); }
  };
  const checkCore = async () => {
    setCoreReady(false); setVerified(false);
    const health = await api.getHealth();
    if (!health.ok || !(health.data as any)?.ready) throw new Error(health.error?.message || 'Core is not ready.');
    const config = await api.getSettings();
    if (!config.ok || !config.data) throw new Error(config.error?.message || 'Could not read Core settings.');
    const raw = config.data as any;
    setSchedule({ enabled: raw.schedule?.automatic_enabled ?? raw.schedule?.enabled ?? true,
      x_time: raw.schedule?.x_time ?? '09:00', youtube_time: raw.schedule?.youtube_time ?? '09:30',
      time_zone: raw.schedule?.time_zone ?? raw.schedule?.timezone ?? Intl.DateTimeFormat().resolvedOptions().timeZone });
    setCoreReady(true);
  };
  const verify = async () => {
    setVerified(false);
    if (!confirmed || !handle) throw new Error('Check and confirm your signed-in X account first.');
    if (![schedule.x_time, schedule.youtube_time].every(value => /^(?:[01]\d|2[0-3]):[0-5]\d$/.test(value))) throw new Error('Enter valid daily collection times.');
    try { new Intl.DateTimeFormat('en', { timeZone: schedule.time_zone }); }
    catch { throw new Error('Enter a valid time zone, such as America/New_York.'); }
    // Recheck the current identity before changing the binding.
    if (!chromeAvailable()) throw new Error('X account checks need the browser extension; open the dashboard from the extension.');
    const observed = await chrome.runtime.sendMessage({ type: 'GET_SETUP_ACCOUNT' });
    if (!observed?.ok || observed.data?.handle?.toLowerCase() !== handle.toLowerCase()) throw new Error(observed?.error?.message || 'X account changed. Go back and confirm it again.');
    const saved = await api.putSettings({ schedule, accounts: { expected_x_handle: handle } } as any);
    if (!saved.ok) throw new Error(saved.error?.message || 'Could not save setup settings.');
    const result = await chrome.runtime.sendMessage({ type: 'VERIFY_SETUP', payload: { expected_handle: handle } });
    if (!result?.ok || !result.data?.core_ready || !result.data?.database_write_read || !result.data?.worker_loopback || !result.data?.test_row_removed) throw new Error(result?.error?.message || 'Setup checks did not all pass.');
    setVerified(true);
    return result.data;
  };

  return <section className="ti-card" aria-labelledby="setup-title" style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
    <p>Setup · Step {step + 1} of 5</p>
    <h2 id="setup-title" ref={heading} tabIndex={-1}>{steps[step]}</h2>
    {step === 0 && <>
      <p>Your archive and embeddings stay on this computer. This extension uses the browser profile where it is installed; sign in to X in this same profile.</p>
      <p>If you connect a cloud assistant through MCP, selected search results may leave this computer.</p>
      <p>Loading the unpacked extension and approving browser permissions require your action. Setup does not perform those steps for you.</p>
    </>}
    {step === 1 && <>
      <p>Core runs locally at http://127.0.0.1:3010. Install it using scripts/install-startup.ps1 from the project folder. To start it manually, run scripts/start.ps1 -Background.</p>
      <button type="button" disabled={busy} onClick={() => perform(checkCore)}>Check Core</button>
      <button type="button" disabled={busy} onClick={() => perform(async () => {
        if (!chromeAvailable()) {
          // Standalone localhost UI: Core is reached over HTTP directly.
          await checkCore();
          return;
        }
        const result = await chrome.runtime.sendMessage({ type: 'START_BACKEND' });
        if (!result?.ok) throw new Error(result?.error?.message || 'Could not start Core. Use the installation instructions above.');
        await checkCore();
      })}>Start backend</button>
      <p role="status">{coreReady ? 'Core ready; settings loaded.' : 'Core not yet verified.'}</p>
    </>}
    {step === 2 && <>
      <p>Open a signed-in X tab in this browser profile. Collection always blocks an account mismatch.</p>
      <button type="button" disabled={busy} onClick={() => perform(async () => {
        openTab('https://x.com/home');
      })}>Open X for setup</button>
      <button type="button" disabled={busy} onClick={() => perform(async () => {
        setConfirmed(false); setHandle(''); setVerified(false);
        if (!chromeAvailable()) throw new Error('X account checks need the browser extension; open the dashboard from the extension.');
        const result = await chrome.runtime.sendMessage({ type: 'GET_SETUP_ACCOUNT' });
        if (!result?.ok || !result.data?.handle) throw new Error(result?.error?.message || 'No signed-in X account detected.');
        setHandle(result.data.handle);
      })}>Check signed-in X account</button>
      <p role="status">{handle ? `Detected ${handle}` : 'No account confirmed.'}</p>
      <label><input type="checkbox" disabled={!handle || busy} checked={confirmed} onChange={event => { setConfirmed(event.target.checked); setVerified(false); }} /> Use this X account for collection</label>
    </>}
    {step === 3 && <>
      <p>YouTube is optional. Add channels using the existing channel manager, then return here. Adding a channel starts discovery; unavailable captions or source blocks remain visible in Diagnostics.</p>
      <button type="button" disabled={busy} onClick={() => perform(async () => {
        if (chromeAvailable() && chrome.tabs?.create) {
          await chrome.tabs.create({ url: chrome.runtime.getURL('app.html#/channels') });
        } else {
          window.location.hash = '#/channels';
        }
      })}>Open channel manager</button>
      <button type="button" disabled={busy} onClick={() => perform(async () => {
        setChannelCount(null);
        const channels = await readAllChannels(api);
        setChannelCount(channels.length);
      })}>Check tracked channels</button>
      <p role="status">{channelCount === null ? 'You may skip channels and add them later.' : `${channelCount} channels stored in Core.`}</p>
    </>}
    {step === 4 && <>
      <label><input type="checkbox" checked={schedule.enabled} disabled={busy} onChange={event => { setSchedule({ ...schedule, enabled: event.target.checked }); setVerified(false); }} /> Automatic daily collection</label>
      <label>X collection time<input aria-label="Setup X collection time" type="time" value={schedule.x_time} disabled={busy} onChange={event => { setSchedule({ ...schedule, x_time: event.target.value }); setVerified(false); }} /></label>
      <label>YouTube collection time<input aria-label="Setup YouTube collection time" type="time" value={schedule.youtube_time} disabled={busy} onChange={event => { setSchedule({ ...schedule, youtube_time: event.target.value }); setVerified(false); }} /></label>
      <label>Time zone<input aria-label="Setup time zone" value={schedule.time_zone} disabled={busy} onChange={event => { setSchedule({ ...schedule, time_zone: event.target.value }); setVerified(false); }} /></label>
      <button type="button" disabled={busy} onClick={() => perform(async () => { await verify(); })}>Save and verify setup</button>
      <p role="status">{verified ? 'PASS: Core ready, database write/read and rollback, worker-to-Core connection, confirmed X account.' : 'Setup checks not yet passed.'}</p>
      <p role="status">{collection}</p>
      <button type="button" disabled={busy || !verified || collectionRequested} onClick={() => {
        setCollectionRequested(true); setError('');
        setCollection('X collection requested. Open Overview to observe progress; extraction is not yet verified.');
        if (!chromeAvailable()) {
          setCollection('Local X collection is retired; cloud collection runs via GitHub Actions.');
          setCollectionRequested(false);
          return;
        }
        // RUN_NOW resolves when collection ends; keep setup navigation responsive meanwhile.
        chrome.runtime.sendMessage({ type: 'RUN_NOW', payload: { source: 'x' } }).then((result: ExtensionResponse) => {
          if (!result?.ok) { setError(result?.error?.message || 'Could not start first collection.'); setCollectionRequested(false); }
        }).catch((error: Error) => { setError(error?.message || 'Could not start first collection.'); setCollectionRequested(false); });
      }}>Run first X collection</button>
    </>}
    {error && <p role="alert">{error}</p>}
    <div style={{ display: 'flex', gap: 10 }}>
      <button type="button" disabled={busy} onClick={onClose}>Exit setup</button>
      {step > 0 && <button type="button" disabled={busy} onClick={() => setStep(step - 1)}>Back</button>}
      {step < 4 ? <button type="button" disabled={busy || (step === 1 && !coreReady) || (step === 2 && !confirmed)} onClick={() => setStep(step + 1)}>{step === 3 ? 'Continue without adding channels' : 'Next'}</button>
        : <button type="button" disabled={busy || !verified} onClick={() => perform(async () => {
          const checks = await verify();
          await persistOnboarding({ onboarding: { completed_at: new Date().toISOString(), checks } });
          onClose();
        })}>Finish setup</button>}
    </div>
  </section>;
};
