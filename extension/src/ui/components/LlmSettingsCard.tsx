/**
 * LlmSettingsCard component (UI-agent brief, FEATURES-1-2.md section B).
 * Settings fields under settings.llm: key (masked), endpoint/model, headers_json,
 * response_text_path, timing fields, per-layer prompts and request JSON bodies,
 * the worker status strip, the failed-calls tail log, a real "Test connection"
 * call, and wipe+rebuild of Topic Boxes behind a confirmation.
 * The key comes back in plain text from GET /v1/settings (local-only surface);
 * the card never logs or displays it unmasked.
 * JSON string fields (headers_json, request_json) are validated before saving.
 */

import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Save, Sparkles, Check, AlertCircle, RotateCcw, FlaskConical } from 'lucide-react';
import { ApiClient, LlmErrorEntry, LlmSettings, LlmStatusData } from '../../api';

interface LlmSettingsCardProps {
  api: ApiClient;
  coreConnected?: boolean;
  /** The `llm` subtree returned by GET /v1/settings, loaded once by SettingsView. */
  llmDoc: LlmSettings | null;
}

const LAYER_LABELS: Array<{ key: 'topic_boxes' | 'short_tweet' | 'detailed_description'; label: string; variables: string }> = [
  { key: 'topic_boxes', label: 'Topic Boxes', variables: '{video_title} {channel} {chunks}' },
  { key: 'short_tweet', label: 'Short posts (<= 380 chars)', variables: '{posts}' },
  { key: 'detailed_description', label: 'Long posts, threads, articles', variables: '{kind} {title} {content}' },
];

type LlmKey = keyof Omit<LlmSettings, 'layers' | 'enabled' | 'api_key'>;

const NUMBER_FIELDS: Array<{ key: LlmKey; label: string; min: number; max: number; help: string }> = [
  { key: 'retry_minutes', label: 'Retry delay (minutes)', min: 0, max: 1440, help: 'Failed calls retry after this delay.' },
  { key: 'seconds_between_calls', label: 'Seconds between calls', min: 0, max: 600, help: 'Pacing between queue calls.' },
  { key: 'box_min_minutes', label: 'Minimum video length (minutes)', min: 0, max: 600, help: 'Shorter videos get no Topic Boxes.' },
  { key: 'max_input_chars', label: 'Max input characters', min: 1000, max: 10000000, help: 'Content sent per call is capped at this.' },
  { key: 'short_tweet_batch', label: 'Short posts per call', min: 1, max: 500, help: 'Standalone posts batched into one classification call.' },
];

const TEXT_FIELDS: Array<{ key: LlmKey; label: string; help: string }> = [
  { key: 'model', label: 'Model', help: 'Model name sent to the endpoint.' },
  { key: 'endpoint', label: 'Endpoint URL', help: 'Supports {model} and {api_key} placeholders.' },
  { key: 'response_text_path', label: 'Response text path', help: 'Dot path to the model text, e.g. candidates.0.content.parts.0.text.' },
];

function parseJsonString(value: string): string | null {
  try {
    JSON.parse(value);
    return null;
  } catch (err: any) {
    return err?.message || 'Invalid JSON.';
  }
}

export const LlmSettingsCard: React.FC<LlmSettingsCardProps> = ({ api, coreConnected = true, llmDoc }) => {
  const [llm, setLlm] = useState<LlmSettings | null>(llmDoc);
  const [showKey, setShowKey] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [saveStatus, setSaveStatus] = useState<{ type: 'success' | 'error'; message: string } | null>(null);
  const [status, setStatus] = useState<LlmStatusData | null>(null);
  const [errors, setErrors] = useState<LlmErrorEntry[]>([]);
  const [isTesting, setIsTesting] = useState(false);
  const [testResult, setTestResult] = useState<{ type: 'success' | 'error'; message: string } | null>(null);
  const [confirmingRebuild, setConfirmingRebuild] = useState(false);
  const [isRebuilding, setIsRebuilding] = useState(false);
  const [rebuildResult, setRebuildResult] = useState<string | null>(null);
  const [requeueing, setRequeueing] = useState(false);
  const [requeueResult, setRequeueResult] = useState<string | null>(null);
  const mounted = useRef(true);
  const statusSeqRef = useRef(0);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
      statusSeqRef.current++;
    };
  }, []);
  useEffect(() => { setLlm(llmDoc); }, [llmDoc]);

  const loadStatus = useCallback(async () => {
    const seq = ++statusSeqRef.current;
    const [statusRes, errorsRes] = await Promise.all([
      api.getLlmStatus(),
      api.getLlmErrors(10),
    ]);
    if (!mounted.current || seq !== statusSeqRef.current) return;
    if (statusRes.ok && statusRes.data) {
      setStatus(statusRes.data);
    } else {
      setStatus(null);
    }
    if (errorsRes.ok && errorsRes.data) setErrors(errorsRes.data.items);
  }, [api]);

  useEffect(() => {
    if (!coreConnected || !llmDoc) return;
    void loadStatus();
  }, [coreConnected, llmDoc, loadStatus]);

  const patch = (updates: Partial<LlmSettings>) => {
    setLlm(previous => previous ? { ...previous, ...updates } : previous);
  };

  const patchLayer = (layer: 'topic_boxes' | 'short_tweet' | 'detailed_description', field: 'prompt' | 'request_json', value: string) => {
    setLlm(previous => previous ? { ...previous, layers: { ...previous.layers, [layer]: { ...previous.layers[layer], [field]: value } } } : previous);
  };

  const validate = (): string | null => {
    if (!llm) return null;
    const jsonChecks: Array<[string, string]> = [
      ['headers_json', llm.headers_json],
      ['topic_boxes request_json', llm.layers.topic_boxes.request_json],
      ['short_tweet request_json', llm.layers.short_tweet.request_json],
      ['detailed_description request_json', llm.layers.detailed_description.request_json],
    ];
    for (const [label, value] of jsonChecks) {
      const failure = parseJsonString(value);
      if (failure) return `${label} is not valid JSON: ${failure}`;
    }
    for (const field of NUMBER_FIELDS) {
      const value = Number(llm[field.key as LlmKey]);
      if (!Number.isFinite(value) || value < field.min || value > field.max) {
        return `${field.label} must be a number between ${field.min} and ${field.max}.`;
      }
    }
    return null;
  };

  const handleSave = async () => {
    if (!llm || isSaving) return;
    const invalid = validate();
    if (invalid) {
      setSaveStatus({ type: 'error', message: invalid });
      return;
    }
    setIsSaving(true);
    setSaveStatus(null);
    try {
      // PUT deep-merges, so only the llm subtree is sent and other settings are untouched.
      const res = await api.putSettings({ llm } as any);
      if (!mounted.current) return;
      if (res.ok) {
        setSaveStatus({ type: 'success', message: 'AI settings saved.' });
        void loadStatus();
      } else {
        setSaveStatus({ type: 'error', message: res.error?.message || 'Could not save AI settings.' });
      }
    } catch (err: any) {
      if (mounted.current) setSaveStatus({ type: 'error', message: err?.message || 'Could not reach Core.' });
    } finally {
      if (mounted.current) setIsSaving(false);
    }
  };

  const handleTest = async () => {
    if (isTesting) return;
    setIsTesting(true);
    setTestResult(null);
    try {
      const res = await api.testLlm();
      if (!mounted.current) return;
      if (res.ok && res.data) {
        setTestResult(res.data.success
          ? { type: 'success', message: `Connected. Model replied: ${res.data.reply || '(empty)'}` }
          : { type: 'error', message: res.data.message || 'The test call failed.' });
      } else if (res.error?.code === 'LLM_NOT_CONFIGURED') {
        setTestResult({ type: 'error', message: 'Add an API key and save before testing.' });
      } else {
        setTestResult({ type: 'error', message: res.error?.message || 'The test call failed.' });
      }
    } catch (err: any) {
      if (mounted.current) setTestResult({ type: 'error', message: err?.message || 'Could not reach Core.' });
    } finally {
      if (mounted.current) setIsTesting(false);
    }
  };

  const handleRebuild = async () => {
    if (isRebuilding) return;
    setIsRebuilding(true);
    setRebuildResult(null);
    try {
      const res = await api.rebuildTopicBoxes();
      if (!mounted.current) return;
      if (res.ok && res.data) {
        setRebuildResult(`Rebuild queued. Topic boxes will be rebuilt from stored chunks (${res.data.boxes_wiped_for_transcripts} transcripts affected).`);
        setConfirmingRebuild(false);
        void loadStatus();
      } else {
        setRebuildResult(res.error?.message || 'Could not start the rebuild.');
      }
    } catch (err: any) {
      if (mounted.current) setRebuildResult(err?.message || 'Could not reach Core.');
    } finally {
      if (mounted.current) setIsRebuilding(false);
    }
  };

  const requeueAllTerminal = async () => {
    if (requeueing) return;
    setRequeueing(true);
    setRequeueResult(null);
    const queue = status?.queue || {};
    const tables: Array<'tweets' | 'threads' | 'articles' | 'transcripts'> = [];
    if ((queue.boxes?.needs_attention ?? 0) > 0) tables.push('transcripts');
    if ((queue.short_posts?.needs_attention ?? 0) > 0 || (queue.long_posts?.needs_attention ?? 0) > 0) tables.push('tweets');
    if ((queue.threads?.needs_attention ?? 0) > 0) tables.push('threads');
    if ((queue.articles?.needs_attention ?? 0) > 0) tables.push('articles');
    let total = 0;
    try {
      for (const table of tables) {
        const res = await api.requeueLlmTerminal(table);
        if (!res.ok) { setRequeueResult(res.error?.message || `Could not requeue ${table}.`); return; }
        total += res.data?.requeued ?? 0;
      }
      if (!mounted.current) return;
      setRequeueResult(total > 0 ? `${total} item(s) requeued; the queue will retry them.` : 'Nothing was terminal.');
      void loadStatus();
    } catch (err: any) {
      if (mounted.current) setRequeueResult(err?.message || 'Could not reach Core.');
    } finally {
      if (mounted.current) setRequeueing(false);
    }
  };

  if (!llm) {
    return (
      <div className="ti-card">
        <h3 style={{ fontSize: '14px', fontWeight: 600 }}>AI Understanding (LLM)</h3>
        <p style={{ fontSize: '13px', color: 'var(--text-muted)' }}>
          {!coreConnected
            ? 'Core is offline. AI settings will load when it reconnects.'
            : 'Core does not expose AI-layer settings yet. Restart Core to activate the AI understanding features, then reload this page.'}
        </p>
      </div>
    );
  }

  const queueSummary = status?.queue || {};

  return (
    <div className="ti-card" style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
        <Sparkles size={16} style={{ color: 'var(--accent-light)' }} />
        <h3 style={{ fontSize: '14px', fontWeight: 600 }}>AI Understanding (LLM)</h3>
      </div>

      {status?.provider_gate?.paused && (
        <div role="status" style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '8px 12px', borderRadius: '6px', fontSize: '13px',
          backgroundColor: 'rgba(245, 158, 11, 0.1)', border: '1px solid #F59E0B', color: '#FCD34D' }}>
          <AlertCircle size={14} />
          <span>
            Provider paused until {status.provider_gate.until ? new Date(status.provider_gate.until).toLocaleString() : 'the retry window ends'}
            {status.provider_gate.status ? ` (HTTP ${status.provider_gate.status})` : ''} - the queue is not asking it for anything until then.
          </span>
        </div>
      )}

      <div role="status" aria-live="polite" style={{ display: 'flex', gap: '14px', flexWrap: 'wrap', fontSize: '12px', color: 'var(--text-muted)' }}>
        {status?.provider === 'agy' ? (
          <span>Provider: <strong style={{ color: 'var(--text-primary)' }}>agy (local CLI)</strong></span>
        ) : (
          <>
            {status?.provider && (
              <span>Provider: <strong style={{ color: 'var(--text-primary)' }}>{status.provider}</strong></span>
            )}
            <span>Key set: <strong style={{ color: 'var(--text-primary)' }}>{status ? (status.api_key_set ? 'yes' : 'no') : 'unknown'}</strong></span>
          </>
        )}
        <span>Worker: <strong style={{ color: 'var(--text-primary)' }}>{status ? (status.worker_alive ? 'running' : status.configured ? 'Scheduled drain' : 'stopped') : 'unknown'}</strong></span>
        {Object.entries(queueSummary)
          // 'transcripts' and 'tweets' were legacy aliases duplicating 'boxes' / 'short_posts'+'long_posts'; never double-count.
          .filter(([layer]) => !(layer === 'transcripts' && queueSummary.boxes))
          .filter(([layer]) => !(layer === 'tweets' && (queueSummary.short_posts || queueSummary.long_posts)))
          .map(([layer, counts]) => (
          <span key={layer}>
            {layer}: <strong style={{ color: 'var(--text-primary)' }}>{counts?.pending ?? 0} pending</strong>
            {typeof counts?.waiting === 'number' && counts.waiting > 0 ? `, ${counts.waiting} waiting` : ''}
            {typeof counts?.needs_attention === 'number' && counts.needs_attention > 0
              ? `, ${counts.needs_attention} needing attention`
              : ''}
            {typeof counts?.done === 'number' ? `, ${counts.done} done` : ''}
          </span>
        ))}
      </div>

      {Object.entries(queueSummary).some(([, counts]) => (counts?.needs_attention ?? 0) > 0) && (
        <button
          type="button"
          onClick={requeueAllTerminal}
          disabled={requeueing}
          style={{ alignSelf: 'flex-start', display: 'flex', alignItems: 'center', gap: '6px', minHeight: '44px', padding: '0 12px',
            borderRadius: '6px', border: '1px solid var(--border-strong)', background: 'transparent', color: 'var(--text-primary)', cursor: 'pointer' }}
        >
          <RotateCcw size={14} /> {requeueing ? 'Requeueing...' : 'Requeue everything needing attention'}
        </button>
      )}
      {requeueResult && <div role="status" style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>{requeueResult}</div>}

      {saveStatus && (
        <div role="alert" style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '8px 12px', borderRadius: '6px', fontSize: '13px',
          backgroundColor: saveStatus.type === 'success' ? 'rgba(16, 185, 129, 0.1)' : 'rgba(239, 68, 68, 0.1)',
          border: `1px solid ${saveStatus.type === 'success' ? '#10B981' : '#EF4444'}`,
          color: saveStatus.type === 'success' ? '#6EE7B7' : '#FCA5A5' }}>
          {saveStatus.type === 'success' ? <Check size={14} /> : <AlertCircle size={14} />}
          <span>{saveStatus.message}</span>
        </div>
      )}

      <label style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '13px', color: 'var(--text-primary)', cursor: 'pointer' }}>
        <input
          type="checkbox"
          aria-label="Enable AI understanding"
          checked={llm.enabled}
          onChange={(e) => patch({ enabled: e.target.checked })}
          style={{ width: '16px', height: '16px', accentColor: 'var(--accent)' }}
        />
        <span>Enable AI understanding (Gemini classification, descriptions, Topic Boxes)</span>
      </label>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
        <div>
          <label htmlFor="llm-api-key" style={{ fontSize: '12px', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>API Key</label>
          <div style={{ display: 'flex', gap: '6px' }}>
            <input
              id="llm-api-key"
              type={showKey ? 'text' : 'password'}
              className="form-input"
              autoComplete="off"
              value={llm.api_key}
              onChange={(e) => patch({ api_key: e.target.value })}
            />
            <button
              type="button"
              className="btn btn-secondary"
              aria-label={showKey ? 'Hide API key' : 'Show API key'}
              onClick={() => setShowKey(previous => !previous)}
            >
              {showKey ? 'Hide' : 'Show'}
            </button>
          </div>
        </div>

        {TEXT_FIELDS.map(field => (
          <div key={field.key}>
            <label htmlFor={`llm-${field.key}`} style={{ fontSize: '12px', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>{field.label}</label>
            <input
              id={`llm-${field.key}`}
              type="text"
              className="form-input"
              value={String(llm[field.key] ?? '')}
              onChange={(e) => patch({ [field.key]: e.target.value } as any)}
            />
            <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '2px' }}>{field.help}</div>
          </div>
        ))}
      </div>

      <div>
        <label htmlFor="llm-headers-json" style={{ fontSize: '12px', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>Request headers (JSON)</label>
        <textarea
          id="llm-headers-json"
          className="form-input"
          rows={4}
          spellCheck={false}
          style={{ fontFamily: 'var(--font-mono)', fontSize: '12px' }}
          value={llm.headers_json}
          onChange={(e) => patch({ headers_json: e.target.value })}
        />
        <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '2px' }}>JSON string; supports {'{api_key}'}. Saved as a string.</div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
        {NUMBER_FIELDS.map(field => (
          <div key={field.key}>
            <label htmlFor={`llm-${field.key}`} style={{ fontSize: '12px', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>{field.label}</label>
            <input
              id={`llm-${field.key}`}
              type="number"
              className="form-input"
              min={field.min}
              max={field.max}
              value={Number(llm[field.key as LlmKey] ?? 0)}
              onChange={(e) => patch({ [field.key]: e.currentTarget.valueAsNumber } as any)}
            />
            <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '2px' }}>{field.help}</div>
          </div>
        ))}
      </div>

      {/* Failed-call tail log lives under the retry setting per the brief. */}
      {errors.length > 0 && (
        <div style={{ border: '1px solid var(--border-subtle)', borderRadius: '6px', padding: '8px 10px' }}>
          <div style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '4px' }}>Recent failed calls</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', maxHeight: '140px', overflowY: 'auto' }}>
            {errors.map((entry, index) => (
              <div key={index} style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>
                <span style={{ fontFamily: 'var(--font-mono)' }}>[{entry.at || '?'}] {entry.layer || '?'} ({entry.ref || '?'})</span>: {entry.message}
              </div>
            ))}
          </div>
        </div>
      )}

      <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
        <div style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)' }}>Layer prompts</div>
        {LAYER_LABELS.map(layer => (
          <div key={layer.key} style={{ border: '1px solid var(--border-subtle)', borderRadius: '6px', padding: '10px 12px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '4px' }}>
              <span style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-primary)' }}>{layer.label}</span>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>Variables: {layer.variables}</span>
            </div>
            <div>
              <label htmlFor={`llm-prompt-${layer.key}`} style={{ fontSize: '12px', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>Prompt</label>
              <textarea
                id={`llm-prompt-${layer.key}`}
                className="form-input"
                rows={5}
                spellCheck={false}
                style={{ fontFamily: 'var(--font-mono)', fontSize: '12px' }}
                value={llm.layers[layer.key].prompt}
                onChange={(e) => patchLayer(layer.key, 'prompt', e.target.value)}
              />
              <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '2px' }}>
                The model must reply with exact JSON; if you edit the prompt, keep that requirement and the variables.
              </div>
            </div>
            <div>
              <label htmlFor={`llm-request-${layer.key}`} style={{ fontSize: '12px', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>Request body (JSON string)</label>
              <textarea
                id={`llm-request-${layer.key}`}
                className="form-input"
                rows={4}
                spellCheck={false}
                style={{ fontFamily: 'var(--font-mono)', fontSize: '12px' }}
                value={llm.layers[layer.key].request_json}
                onChange={(e) => patchLayer(layer.key, 'request_json', e.target.value)}
              />
              <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '2px' }}>{'{prompt}'} is where the filled prompt goes.</div>
            </div>
          </div>
        ))}
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
        <button type="button" className="btn btn-primary" onClick={() => void handleSave()} disabled={isSaving}>
          <Save size={14} />
          <span>{isSaving ? 'Saving…' : 'Save AI settings'}</span>
        </button>
        <button type="button" className="btn btn-secondary" onClick={() => void handleTest()} disabled={isTesting}>
          <FlaskConical size={14} />
          <span>{isTesting ? 'Testing…' : 'Test connection'}</span>
        </button>
        {!confirmingRebuild && (
          <button type="button" className="btn btn-secondary" onClick={() => setConfirmingRebuild(true)} disabled={isRebuilding}>
            <RotateCcw size={14} />
            <span>Rebuild Topic Boxes</span>
          </button>
        )}
      </div>

      {testResult && (
        <div role="alert" style={{ fontSize: '13px', color: testResult.type === 'success' ? '#6EE7B7' : '#FCA5A5' }}>
          {testResult.message}
        </div>
      )}

      {confirmingRebuild && (
        <div role="dialog" aria-label="Confirm Topic Boxes rebuild" style={{ border: '1px solid var(--border-strong)', borderRadius: '6px', padding: '10px 12px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
          <span style={{ fontSize: '13px', color: 'var(--text-primary)' }}>
            Delete all Topic Boxes now? The queue rebuilds them from stored chunks; transcripts are untouched.
          </span>
          <div style={{ display: 'flex', gap: '8px' }}>
            <button type="button" className="btn btn-primary" onClick={() => void handleRebuild()} disabled={isRebuilding}>
              {isRebuilding ? 'Rebuilding…' : 'Confirm rebuild'}
            </button>
            <button type="button" className="btn btn-secondary" onClick={() => setConfirmingRebuild(false)} disabled={isRebuilding}>
              Cancel
            </button>
          </div>
        </div>
      )}

      {rebuildResult && (
        <div role="status" aria-live="polite" style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>
          {rebuildResult}
        </div>
      )}
    </div>
  );
};
