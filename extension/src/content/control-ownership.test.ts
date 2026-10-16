// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import { initializeContentScript } from './x';

describe('X content control ownership', () => {
  afterEach(() => { vi.unstubAllGlobals(); });
  it.each(['START_X_COLLECTION', 'STOP_X_COLLECTION'])(
    'rejects untrusted %s without affecting the coordinator', async type => {
      const page = window as any;
      const priorCoordinator = page.__tweetIntelligenceX;
      const priorListener = page.__tweetIntelligenceXMessageListener;
      const coordinator = {
        executeTimelineScrape: vi.fn().mockResolvedValue({ ok: true }),
        stopRun: vi.fn().mockReturnValue(true), clearRun: vi.fn(),
      };
      let listener: any;
      page.__tweetIntelligenceX = coordinator;
      delete page.__tweetIntelligenceXMessageListener;
      vi.stubGlobal('chrome', { runtime: { id: 'owned-extension', onMessage: {
        addListener: vi.fn(fn => { listener = fn; }), removeListener: vi.fn(),
      } } });
      try {
        initializeContentScript();
        for (const sender of [{}, { id: 'foreign-extension' }]) {
          const response = vi.fn();
          expect(listener({ type, payload: { run_id: 'owned-run' } }, sender, response)).toBe(false);
          expect(response).toHaveBeenCalledWith(expect.objectContaining({
            ok: false, error: expect.objectContaining({ code: 'UNTRUSTED_X_CONTROL' }),
          }));
        }
        expect(coordinator.executeTimelineScrape).not.toHaveBeenCalled();
        expect(coordinator.stopRun).not.toHaveBeenCalled();
        const response = vi.fn();
        listener({ type, payload: { run_id: 'owned-run' } }, { id: 'owned-extension' }, response);
        await vi.waitFor(() => expect(response).toHaveBeenCalledWith(expect.objectContaining({ ok: true })));
        expect(type === 'START_X_COLLECTION' ? coordinator.executeTimelineScrape : coordinator.stopRun).toHaveBeenCalledOnce();
      } finally {
        if (priorCoordinator === undefined) delete page.__tweetIntelligenceX;
        else page.__tweetIntelligenceX = priorCoordinator;
        if (priorListener === undefined) delete page.__tweetIntelligenceXMessageListener;
        else page.__tweetIntelligenceXMessageListener = priorListener;
      }
    },
  );
});
