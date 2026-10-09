import { describe, expect, it, vi } from 'vitest';
import { XBackgroundFocus } from './xBackgroundFocus';

function fixture() {
  let detached: (source: any, reason?: string) => void = () => {};
  let updated: (id: number, change: any) => void = () => {};
  let bounds: (window: any) => void = () => {};
  const api = {
    windows: { update: vi.fn().mockResolvedValue({}), onBoundsChanged: { addListener: vi.fn(fn => { bounds = fn; }), removeListener: vi.fn() } },
    tabs: {
      get: vi.fn().mockResolvedValue({ url: 'https://x.com/author/status/101' }),
      onUpdated: { addListener: vi.fn(fn => { updated = fn; }), removeListener: vi.fn() },
    },
    debugger: {
      attach: vi.fn().mockResolvedValue(undefined),
      sendCommand: vi.fn().mockResolvedValue(undefined),
      detach: vi.fn().mockImplementation(async target => { detached(target); }),
      onDetach: { addListener: vi.fn(fn => { detached = fn; }), removeListener: vi.fn() },
    },
  };
  const onFailure = vi.fn();
  const focus = new XBackgroundFocus(api as any, onFailure);
  return { api, focus, onFailure, bounds: (id: number, state: string) => bounds({ id, state }), detach: (id: number, reason?: string) => detached({ tabId: id }, reason), navigate: (id: number, url: string) => updated(id, { url }) };
}

describe('X native background rendering lifecycle', () => {
  it('restores only its minimized collection window without focusing it and stops restoring after cleanup', async () => {
    const { api, focus, bounds } = fixture();
    focus.keepWindowRendered(900);
    bounds(901, 'minimized'); bounds(900, 'normal');
    expect(api.windows.update).not.toHaveBeenCalled();
    bounds(900, 'minimized');
    await vi.waitFor(() => expect(api.windows.update).toHaveBeenCalledWith(900, { state: 'normal', focused: false }));
    await focus.dispose();
    bounds(900, 'minimized');
    expect(api.windows.update).toHaveBeenCalledOnce();
    expect(api.windows.onBoundsChanged.removeListener).toHaveBeenCalledOnce();
  });
  it('fails collection when restoring its minimized window fails', async () => {
    const { api, focus, bounds, onFailure } = fixture();
    api.windows.update.mockRejectedValue(new Error('Restore denied'));
    focus.keepWindowRendered(900); bounds(900, 'minimized');
    await expect(focus.failure).rejects.toThrow('Could not restore the X collection window: Restore denied');
    expect(onFailure).toHaveBeenCalledOnce();
    await focus.dispose();
  });
  it('releases both collection tabs without treating deliberate detach as failure', async () => {
    const { api, focus, onFailure } = fixture();
    await focus.enable(1); await focus.enable(2); await focus.dispose();
    expect(api.debugger.detach.mock.calls.map(call => call[0].tabId)).toEqual([1, 2]);
    expect(api.debugger.sendCommand.mock.calls.map(call => call[2].enabled)).toEqual([true, true, false, false]);
    expect(onFailure).not.toHaveBeenCalled();
    expect(api.debugger.onDetach.removeListener).toHaveBeenCalledOnce();
    expect(api.tabs.onUpdated.removeListener).toHaveBeenCalledOnce();
  });
  it('refuses an unrelated page without attaching', async () => {
    const { api, focus } = fixture();
    api.tabs.get.mockResolvedValue({ url: 'https://youtube.com/watch?v=1' });
    await expect(focus.enable(1)).rejects.toThrow('only attach to an X');
    expect(api.debugger.attach).not.toHaveBeenCalled(); await focus.dispose();
  });
  it('reports denied permission without leaving a session', async () => {
    const { api, focus } = fixture();
    api.debugger.attach.mockRejectedValue(new Error('Permission denied'));
    await expect(focus.enable(1)).rejects.toThrow('Permission denied');
    expect(api.debugger.sendCommand).not.toHaveBeenCalled(); await focus.dispose();
  });
  it('detaches if the emulation command fails', async () => {
    const { api, focus } = fixture();
    api.debugger.sendCommand.mockRejectedValueOnce(new Error('Unsupported command'));
    await expect(focus.enable(1)).rejects.toThrow('Unsupported command');
    expect(api.debugger.detach).toHaveBeenCalledWith({ tabId: 1 }); await focus.dispose();
  });
  it('fails the run when its rendering session is canceled by the browser', async () => {
    const { focus, detach, onFailure } = fixture();
    await focus.enable(1); detach(9); expect(onFailure).not.toHaveBeenCalled();
    detach(1); await expect(focus.failure).rejects.toThrow('disconnected');
    expect(onFailure).toHaveBeenCalledOnce(); await focus.dispose();
  });
  it.each(['target_closed','canceled_by_user'])('preserves the browser detach reason and affected tab (%s)',async(reason)=>{
    const {focus,detach,onFailure}=fixture();
    await focus.enable(42);
    detach(42,reason);
    await expect(focus.failure).rejects.toThrow(`tab=42; detach_reason=${reason}`);
    expect(onFailure).toHaveBeenCalledOnce();
    await focus.dispose();
  });
  it('detaches and stops collection if its tab leaves X', async () => {
    const { api, focus, navigate } = fixture();
    await focus.enable(1); navigate(1, 'https://youtube.com/');
    await expect(focus.failure).rejects.toThrow('navigated away');
    await vi.waitFor(() => expect(api.debugger.detach).toHaveBeenCalledWith({ tabId: 1 }));
    await focus.dispose();
  });
  it('cleans up an attachment that finishes after Stop', async () => {
    const { api, focus } = fixture();
    let finishAttach!: () => void;
    api.debugger.attach.mockImplementation(() => new Promise<void>(resolve => { finishAttach = resolve; }));
    const pending = focus.enable(1);
    await vi.waitFor(() => expect(api.debugger.attach).toHaveBeenCalledOnce());
    await focus.dispose(); finishAttach();
    await expect(pending).rejects.toThrow('stopped');
    expect(api.debugger.detach).toHaveBeenCalledWith({ tabId: 1 });
    expect(api.debugger.sendCommand).not.toHaveBeenCalledWith({ tabId: 1 }, 'Emulation.setFocusEmulationEnabled', { enabled: true });
  });
});
