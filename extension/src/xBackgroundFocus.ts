/** Native focus emulation is scoped to X tabs for one collection run. */
export class XBackgroundFocus {
  readonly failure: Promise<never>;
  error?: string;
  private rejectFailure!: (error: Error) => void;
  private tabs = new Set<number>();
  private disposed = false;
  private windowId?: number;
  private readonly onBoundsChanged = (window: { id?: number; state?: string }) => {
    if (this.disposed || this.error || window.id !== this.windowId || window.state !== 'minimized') return;
    void this.api.windows.update(this.windowId!, { state: 'normal', focused: false }).catch((error: Error) => {
      if (!this.disposed) this.fail(`Could not restore the X collection window: ${error.message}`);
    });
  };

  keepWindowRendered(windowId: number): void {
    this.windowId = windowId;
    this.api.windows.onBoundsChanged?.addListener(this.onBoundsChanged);
  }

  private readonly onDetach = (source: { tabId?: number }, reason?: string) => {
    if (source.tabId != null && this.tabs.delete(source.tabId)) {
      this.fail(`X background rendering disconnected [tab=${source.tabId}; detach_reason=${reason || 'unknown'}]. Collection stopped.`);
    }
  };
  private readonly onUpdated = (tabId: number, change: { url?: string }) => {
    if (this.tabs.has(tabId) && change.url && !this.isX(change.url)) {
      this.fail('An X collection tab navigated away from X. Collection stopped.');
      void this.release(tabId);
    }
  };

  constructor(private readonly api: typeof chrome, private readonly onFailure: () => void) {
    this.failure = new Promise<never>((_resolve, reject) => { this.rejectFailure = reject; });
    // Attachment can fail before the collection begins awaiting this promise.
    void this.failure.catch(() => {});
    api.debugger?.onDetach.addListener(this.onDetach);
    api.tabs.onUpdated.addListener(this.onUpdated);
  }

  private isX(url: string): boolean { return /^https:\/\/(?:x\.com|twitter\.com)\//.test(url); }
  private fail(message: string): void {
    if (this.error || this.disposed) return;
    this.error = message;
    this.rejectFailure(new Error(message));
    this.onFailure();
  }

  async enable(tabId: number): Promise<void> {
    if (this.disposed || this.error) throw new Error(this.error || 'X collection stopped before background rendering started.');
    if (!this.api.debugger) throw new Error('X background collection requires the extension debugger permission. Reload the updated extension.');
    const tab = await this.api.tabs.get(tabId);
    if (!this.isX(tab.pendingUrl || tab.url || '')) throw new Error('Background rendering can only attach to an X collection tab.');
    await this.api.debugger.attach({ tabId }, '1.3');
    this.tabs.add(tabId);
    try {
      if (this.disposed || this.error) throw new Error(this.error || 'X collection stopped during background rendering setup.');
      const current = await this.api.tabs.get(tabId);
      if (!this.isX(current.pendingUrl || current.url || '')) throw new Error('The collection tab left X during background rendering setup.');
      await this.api.debugger.sendCommand({ tabId }, 'Emulation.setFocusEmulationEnabled', { enabled: true });
      if (this.disposed || this.error) throw new Error(this.error || 'X collection stopped during background rendering setup.');
    } catch (error) {
      await this.release(tabId);
      throw error;
    }
  }

  async release(tabId: number): Promise<void> {
    if (!this.tabs.delete(tabId)) return;
    try { await this.api.debugger.sendCommand({ tabId }, 'Emulation.setFocusEmulationEnabled', { enabled: false }); }
    catch { /* Tab/session may already be closed. Detach still runs. */ }
    try { await this.api.debugger.detach({ tabId }); }
    catch { /* Browser may already have detached it. */ }
  }

  async dispose(): Promise<void> {
    this.disposed = true;
    this.api.windows?.onBoundsChanged?.removeListener(this.onBoundsChanged);
    this.rejectFailure(new Error('X collection stopped; background rendering released.'));
    this.api.debugger?.onDetach.removeListener(this.onDetach);
    this.api.tabs.onUpdated.removeListener(this.onUpdated);
    await Promise.all([...this.tabs].map(tabId => this.release(tabId)));
  }
}
