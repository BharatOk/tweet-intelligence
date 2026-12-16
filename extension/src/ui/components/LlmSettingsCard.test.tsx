// @vitest-environment jsdom
import React, {act} from 'react';
import {createRoot, Root} from 'react-dom/client';
import {afterEach, expect, it, vi} from 'vitest';
import {LlmSettingsCard} from './LlmSettingsCard';

let root: Root; let container: HTMLDivElement;
const llm = () => ({
  enabled: false, api_key: 'secret-key', model: 'gemini-2.5-flash', endpoint: 'https://example.test/{model}',
  headers_json: '{"Content-Type":"application/json"}', response_text_path: 'candidates.0.content.parts.0.text',
  retry_minutes: 15, seconds_between_calls: 2, box_min_minutes: 15, max_input_chars: 700000, short_tweet_batch: 10,
  layers: {
    topic_boxes: {prompt: 'Topic prompt', request_json: '{"contents":[]}'},
    short_tweet: {prompt: 'Short prompt', request_json: '{"contents":[]}'},
    detailed_description: {prompt: 'Detailed prompt', request_json: '{"contents":[]}'},
  },
} as any);
function apiMock(overrides: Record<string, any> = {}) {
  return {
    putSettings: vi.fn().mockResolvedValue({ok: true, data: {}}),
    getLlmStatus: vi.fn().mockResolvedValue({ok: true, data: {configured: true, worker_alive: true, api_key_set: true, queue: {boxes: {pending: 3, waiting: 2, needs_attention: 1, done: 5}}}}),
    getLlmErrors: vi.fn().mockResolvedValue({ok: true, data: {items: [{at: '2026-11-12', layer: 'topic_boxes', ref: 'video1', message: 'rate limited'}]}}),
    testLlm: vi.fn().mockResolvedValue({ok: true, data: {success: true, reply: 'OK'}}),
    rebuildTopicBoxes: vi.fn().mockResolvedValue({ok: true, data: {boxes_wiped_for_transcripts: 4}}),
    ...overrides,
  } as any;
}
async function render(client: any, llmDoc: any = llm()) {
  container = document.createElement('div'); document.body.append(container);
  root = createRoot(container); (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  await act(async () => root.render(<LlmSettingsCard api={client} coreConnected={true} llmDoc={llmDoc}/>));
}
const input = (id: string) => container.querySelector<HTMLInputElement>(`#${id}`)!;
const buttonByLabel = (label: string) => container.querySelector<HTMLButtonElement>(`[aria-label="${label}"]`)!;
const buttonByText = (text: string) => Array.from(container.querySelectorAll<HTMLButtonElement>('button')).find(b => b.textContent?.includes(text))!;
async function typeValue(id: string, value: string) {
  const el = container.querySelector<HTMLInputElement | HTMLTextAreaElement>(`#${id}`)!;
  const proto = el instanceof HTMLTextAreaElement ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
  await act(async () => {
    Object.getOwnPropertyDescriptor(proto, 'value')!.set!.call(el, value);
    el.dispatchEvent(new Event('input', {bubbles: true}));
  });
}
afterEach(() => {if (root) act(() => root.unmount()); container?.remove();});

it('renders status and masks the API key until shown', async () => {
  await render(apiMock());
  expect(input('llm-api-key').type).toBe('password');
  expect(input('llm-api-key').value).toBe('secret-key');
  expect(container.textContent).toContain('Worker: running');
  expect(container.textContent).toContain('boxes: 3 pending, 2 waiting, 1 needing attention, 5 done');
  await act(async () => buttonByLabel('Show API key').click());
  expect(input('llm-api-key').type).toBe('text');
  expect(buttonByLabel('Hide API key')).not.toBeNull();
});

it('blocks save when a JSON string field is invalid and names the field', async () => {
  const client = apiMock();
  await render(client);
  await typeValue('llm-headers-json', '{oops');
  await act(async () => buttonByText('Save AI settings').click());
  expect(client.putSettings).not.toHaveBeenCalled();
  expect(container.textContent).toContain('headers_json is not valid JSON');
});

it('blocks save when a layer request body is invalid', async () => {
  const client = apiMock();
  await render(client);
  const area = container.querySelector<HTMLTextAreaElement>('#llm-request-topic_boxes')!;
  await act(async () => {
    Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value')!.set!.call(area, 'nope');
    area.dispatchEvent(new Event('input', {bubbles: true}));
  });
  await act(async () => buttonByText('Save AI settings').click());
  expect(client.putSettings).not.toHaveBeenCalled();
  expect(container.textContent).toContain('topic_boxes request_json is not valid JSON');
});

it('saves only the llm subtree and reports success', async () => {
  const client = apiMock();
  await render(client);
  await typeValue('llm-short_tweet_batch', '20');
  await act(async () => buttonByText('Save AI settings').click());
  expect(client.putSettings).toHaveBeenCalledTimes(1);
  const payload = client.putSettings.mock.calls[0][0] as any;
  expect(Object.keys(payload)).toEqual(['llm']);
  expect(payload.llm.short_tweet_batch).toBe(20);
  expect(payload.llm.api_key).toBe('secret-key');
  expect(container.textContent).toContain('AI settings saved.');
});

it('shows the real test-call reply and failure paths', async () => {
  const failing = apiMock({testLlm: vi.fn().mockResolvedValue({ok: true, data: {success: false, status: 429, message: 'rate limited'}})});
  await render(failing);
  await act(async () => buttonByText('Test connection').click());
  expect(failing.testLlm).toHaveBeenCalledTimes(1);
  expect(container.textContent).toContain('rate limited');
  expect(container.textContent).not.toContain('Connected.');
  await act(async () => root.unmount()); container?.remove();
  const ok = apiMock();
  await render(ok);
  await act(async () => buttonByText('Test connection').click());
  expect(container.textContent).toContain('Connected. Model replied: OK');
});

it('runs the Topic Boxes rebuild only behind confirmation', async () => {
  const client = apiMock();
  await render(client);
  await act(async () => buttonByText('Rebuild Topic Boxes').click());
  expect(client.rebuildTopicBoxes).not.toHaveBeenCalled();
  expect(container.querySelector('[role="dialog"]')!.textContent).toContain('Delete all Topic Boxes now?');
  await act(async () => buttonByText('Cancel').click());
  expect(container.querySelector('[role="dialog"]')).toBeNull();
  await act(async () => buttonByText('Rebuild Topic Boxes').click());
  await act(async () => buttonByText('Confirm rebuild').click());
  expect(client.rebuildTopicBoxes).toHaveBeenCalledTimes(1);
  expect(container.textContent).toContain('Rebuild queued. Topic boxes will be rebuilt from stored chunks (4 transcripts affected).');
});

it('shows the restart hint when Core does not expose llm settings yet', async () => {
  await render(apiMock(), null);
  expect(container.textContent).toContain('Restart Core to activate the AI understanding features');
});

it('accepts the batch size Core ships without invalidating the form', async () => {
  // llm.py ships short_tweet_batch = 150. A max below that makes the whole
  // Settings form invalid, and SettingsView.handleSave calls reportValidity()
  // and returns before saving anything - so no setting on the page can be saved.
  await render(apiMock(), {...llm(), short_tweet_batch: 150});
  const field = input('llm-short_tweet_batch');
  expect(field.value).toBe('150');
  expect(field.checkValidity()).toBe(true);
});

it('shows a paused provider as one banner, not as failed rows', async () => {
  await render(apiMock({getLlmStatus: vi.fn().mockResolvedValue({ok: true, data: {
    configured: true, worker_alive: true, api_key_set: true,
    provider_gate: {paused: true, until: '2026-11-19T08:59:59.000Z', seconds_remaining: 46800, reason: 'HTTP 429: quota', status: 429},
    queue: {boxes: {pending: 3, waiting: 0, needs_attention: 0, done: 5}},
  }})}));
  expect(container.textContent).toContain('Provider paused until');
  expect(container.textContent).toContain('HTTP 429');
  expect(container.textContent).not.toContain('needing attention');
});

it('wave58: deduplicates legacy tweets layer and renders agy provider & scheduled drain cleanly', async () => {
  await render(apiMock({
    getLlmStatus: vi.fn().mockResolvedValue({
      ok: true,
      data: {
        enabled: true,
        provider: 'agy',
        api_key_set: false,
        configured: true,
        worker_alive: false,
        queue: {
          boxes: { pending: 1, done: 2 },
          transcripts: { pending: 1, done: 2 },
          tweets: { pending: 99, done: 99 },
          short_posts: { pending: 4, done: 10 },
          long_posts: { pending: 2, done: 3 },
        },
        last_error: null,
      },
    }),
  }));
  expect(container.textContent).toContain('Provider: agy (local CLI)');
  expect(container.textContent).not.toContain('Key set: no');
  expect(container.textContent).toContain('Worker: Scheduled drain');
  expect(container.textContent).toContain('short_posts: 4 pending, 10 done');
  expect(container.textContent).not.toContain('tweets: 99 pending');
  expect(container.textContent).not.toContain('transcripts: 1 pending');
});
