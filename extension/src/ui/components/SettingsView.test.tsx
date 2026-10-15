// @vitest-environment jsdom
import React from 'react';
import { act } from 'react';
import { createRoot, Root } from 'react-dom/client';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { SettingsView } from './SettingsView';

describe('SettingsView background policy', () => {
  let root: Root | undefined;
  let container: HTMLDivElement | undefined;

  afterEach(() => {
    if (root) act(() => root?.unmount());
    root = undefined;
    container?.remove();
    container = undefined;
  });

  it('copies only the mergeable MCP entry and reports clipboard rejection', async () => {
    const writeText = vi.fn().mockRejectedValueOnce(new Error('Denied')).mockResolvedValue(undefined);
    Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText } });
    const api = { getSettings: vi.fn(async () => ({ ok: true, data: {} })) } as any;
    container = document.createElement('div'); document.body.append(container); root = createRoot(container);
    (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
    await act(async () => root?.render(<SettingsView api={api} />));
    const button = [...container.querySelectorAll('button')].find(item => item.textContent === 'Copy MCP configuration')!;
    await act(async () => button.click());
    expect(container.textContent).toContain('Could not copy');
    await act(async () => button.click());
    expect(container.textContent).toContain('Copied MCP entry');
    expect(JSON.parse(writeText.mock.calls[1][0])).toEqual({ mcpServers: { 'tweet-intelligence': {
      command: 'npx', args: ['-y', 'mcp-remote', 'http://127.0.0.1:3010/sse'],
    } } });
  });

  it('shows failed loading with Retry and recovers when Core returns', async () => {
    const api = {getSettings:vi.fn().mockResolvedValueOnce({ok:false,error:{message:'Core unavailable'}}).mockResolvedValue({ok:true,data:{}})} as any;
    container=document.createElement('div');document.body.append(container);root=createRoot(container);
    (globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
    await act(async()=>root?.render(<SettingsView api={api}/>));
    expect(container.textContent).toContain('Core unavailable');
    expect(container.textContent).not.toContain('Loading configuration...');
    const retry=[...container.querySelectorAll('button')].find(b=>b.textContent==='Retry settings');
    await act(async()=>retry?.click());
    expect(container.querySelector('form')).not.toBeNull();
    expect(api.getSettings).toHaveBeenCalledTimes(2);
  });

  it('loads settings on Core recovery without leaving an offline spinner', async () => {
    const api={getSettings:vi.fn(async()=>({ok:true,data:{}}))} as any;
    container=document.createElement('div');document.body.append(container);root=createRoot(container);
    (globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
    await act(async()=>root?.render(<SettingsView api={api} coreConnected={false}/>));
    expect(api.getSettings).not.toHaveBeenCalled();
    expect(container.textContent).toContain('Core is offline');
    await act(async()=>root?.render(<SettingsView api={api} coreConnected={true}/>));
    expect(container.querySelector('form')).not.toBeNull();
    expect(api.getSettings).toHaveBeenCalledOnce();
  });

  it('loads and saves visible_on_demand without changing the persisted policy', async () => {
    const settings = {
      schedule: { automatic_enabled: true, x_time: '07:00', youtube_time: '09:30', timezone: 'America/New_York' },
      x: { expected_account: '@OverTimeBharat', background_policy: 'visible_on_demand', max_posts_per_run: 200 },
      accounts: { expected_x_handle: '@OverTimeBharat', background_policy: 'visible_on_demand', max_posts_per_run: 200 },
      youtube: { default_languages: ['en'], include_shorts: true, include_live: true, max_videos_per_channel: 50 },
      channels: { auto_discovery_days: 7, preferred_languages: ['en'], include_shorts: true, include_live: true, max_videos_per_channel: 50 },
      storage: { data_dir: 'data', max_backups: 7 },
      max_posts_per_run: 200,
      max_videos_per_channel: 50,
    };
    const putSettings = vi.fn(async (payload: any) => ({ ok: true, data: { ...settings, ...payload } }));
    const api = {
      getSettings: vi.fn(async () => ({ ok: true, data: settings })),
      putSettings,
    } as any;

    container = document.createElement('div');
    document.body.append(container);
    root = createRoot(container);
    (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
    await act(async () => root?.render(<SettingsView api={api} />));

    const policySelect = container.querySelector('select');
    expect(policySelect?.value).toBe('visible_on_demand');
    expect(policySelect?.selectedOptions[0]?.textContent).toBe('Visible on demand (mismatches blocked)');

    await act(async () => {
      container?.querySelector<HTMLButtonElement>('button[type="submit"]')?.dispatchEvent(
        new MouseEvent('click', { bubbles: true }),
      );
    });

    expect(putSettings).toHaveBeenCalledOnce();
    expect(putSettings.mock.calls[0][0].accounts.background_policy).toBe('visible_on_demand');
  });

  it('shows and saves independent X and YouTube times with the shared timezone', async () => {
    const settings = {
      schedule: { automatic_enabled: true, x_time: '07:15', youtube_time: '09:30', timezone: 'America/New_York' },
      x: { expected_account: '@OverTimeBharat', background_policy: 'visible_on_demand', max_posts_per_run: 200 },
      accounts: { expected_x_handle: '@OverTimeBharat', background_policy: 'visible_on_demand', max_posts_per_run: 200 },
      youtube: { default_languages: ['en'], include_shorts: true, include_live: true, max_videos_per_channel: 50 },
      channels: { auto_discovery_days: 7, preferred_languages: ['en'], include_shorts: true, include_live: true, max_videos_per_channel: 50 },
      storage: { data_dir: 'data', max_backups: 7 },
      max_posts_per_run: 200,
      max_videos_per_channel: 50,
    };
    const putSettings = vi.fn(async (payload: any) => ({ ok: true, data: { ...settings, ...payload } }));
    const api = {
      getSettings: vi.fn(async () => ({ ok: true, data: settings })),
      putSettings,
    } as any;

    container = document.createElement('div');
    document.body.append(container);
    root = createRoot(container);
    (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
    await act(async () => root?.render(<SettingsView api={api} />));

    const timeInputs = Array.from(container.querySelectorAll<HTMLInputElement>('input[type="time"]'));
    expect(timeInputs.map((input) => input.value)).toEqual(['07:15', '09:30']);
    expect(container.textContent).toContain('X Collection Time');
    expect(container.textContent).toContain('YouTube Collection Time');

    await act(async () => {
      const valueSetter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')?.set;
      valueSetter?.call(timeInputs[0], '08:20');
      timeInputs[0].dispatchEvent(new Event('input', { bubbles: true }));
    });
    expect(timeInputs[0].value).toBe('08:20');

    await act(async () => {
      container?.querySelector<HTMLButtonElement>('button[type="submit"]')?.dispatchEvent(
        new MouseEvent('click', { bubbles: true }),
      );
    });

    const savedSchedule = putSettings.mock.calls[0][0].schedule;
    expect(savedSchedule).toMatchObject({
      x_time: '08:20',
      youtube_time: '09:30',
      time_zone: 'America/New_York',
    });
  });

  it('blocks saving when either schedule time is blank or invalid', async () => {
    const settings = {
      schedule: { automatic_enabled: true, x_time: '07:15', youtube_time: '09:30', timezone: 'America/New_York' },
      x: { expected_account: '@OverTimeBharat', background_policy: 'visible_on_demand', max_posts_per_run: 200 },
      accounts: { expected_x_handle: '@OverTimeBharat', background_policy: 'visible_on_demand', max_posts_per_run: 200 },
      youtube: { default_languages: ['en'], include_shorts: true, include_live: true, max_videos_per_channel: 50 },
      channels: { auto_discovery_days: 7, preferred_languages: ['en'], include_shorts: true, include_live: true, max_videos_per_channel: 50 },
      storage: { data_dir: 'data', max_backups: 7 },
      max_posts_per_run: 200,
      max_videos_per_channel: 50,
    };
    const putSettings = vi.fn(async () => ({ ok: true, data: settings }));
    const api = {
      getSettings: vi.fn(async () => ({ ok: true, data: settings })),
      putSettings,
    } as any;

    container = document.createElement('div');
    document.body.append(container);
    root = createRoot(container);
    (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
    await act(async () => root?.render(<SettingsView api={api} />));

    const xTimeInput = container.querySelector<HTMLInputElement>('input[type="time"]');
    expect(xTimeInput?.value).toBe('07:15');
    await act(async () => {
      const valueSetter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')?.set;
      valueSetter?.call(xTimeInput, '');
      xTimeInput?.dispatchEvent(new Event('input', { bubbles: true }));
    });

    const saveButton = container.querySelector<HTMLButtonElement>('button[type="submit"]');
    expect(xTimeInput?.value).toBe('');
    expect(saveButton?.disabled).toBe(true);
    expect(container.textContent).toContain('Enter valid X and YouTube times in HH:MM format');
    await act(async () => saveButton?.dispatchEvent(new MouseEvent('click', { bubbles: true })));
    expect(putSettings).not.toHaveBeenCalled();
  });
});

it.each(['ti-setting-5','ti-setting-6','ti-setting-8'].flatMap(id=>['0','','1.5','-1','999999'].map(value=>({id,value}))))('preserves invalid numeric draft $id=$value and sends no settings write',async({id,value})=>{
 const api={getSettings:vi.fn(async()=>({ok:true,data:{max_posts_per_run:220,max_videos_per_channel:45,channels:{auto_discovery_days:1}}})),putSettings:vi.fn(async()=>({ok:true,data:{}}))} as any;
 const container=document.createElement('div');document.body.append(container);const root=createRoot(container);(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
 try{
  await act(async()=>root.render(<SettingsView api={api}/>));
  const input=container.querySelector<HTMLInputElement>('#'+id)!;
  await act(async()=>{Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value')!.set!.call(input,value);input.dispatchEvent(new Event('input',{bubbles:true}));});
  expect(input.value).toBe(value);expect(input.checkValidity()).toBe(false);
  await act(async()=>container.querySelector('form')!.dispatchEvent(new Event('submit',{bubbles:true,cancelable:true})));
  expect(api.putSettings).not.toHaveBeenCalled();
 }finally{act(()=>root.unmount());container.remove();}
});
