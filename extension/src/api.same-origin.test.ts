import { describe, expect, it } from 'vitest';
import { BRIDGE_BASE_URL, LOOPBACK_BASE_URL, resolveDashboardApi } from './api';

// Mega-Wave 114: the standalone dashboard is served from :3011 (bridge) or
// :3010 (core). Over HTTP it must call its own origin so the bridge can
// auto-wake Core instead of hitting an asleep :3010 (ERR_CONNECTION_REFUSED).
describe('resolveDashboardApi same-origin resolution', () => {
  it('uses the served origin when the dashboard runs on the :3011 bridge', () => {
    expect(
      resolveDashboardApi({ protocol: 'http:', hostname: '127.0.0.1', port: '3011', origin: 'http://127.0.0.1:3011' })
    ).toEqual({ baseUrl: 'http://127.0.0.1:3011', bridgeUrl: 'http://127.0.0.1:3011' });
  });

  it('uses the served origin when the dashboard runs directly on :3010', () => {
    expect(
      resolveDashboardApi({ protocol: 'http:', hostname: 'localhost', port: '3010', origin: 'http://localhost:3010' })
    ).toEqual({ baseUrl: 'http://localhost:3010', bridgeUrl: 'http://localhost:3010' });
  });

  it('keeps explicit loopback defaults for extension and dev-server contexts', () => {
    expect(
      resolveDashboardApi({ protocol: 'chrome-extension:', hostname: '', port: '', origin: 'chrome-extension://abc' })
    ).toEqual({ baseUrl: LOOPBACK_BASE_URL, bridgeUrl: BRIDGE_BASE_URL });
    expect(
      resolveDashboardApi({ protocol: 'http:', hostname: 'localhost', port: '5173', origin: 'http://localhost:5173' })
    ).toEqual({ baseUrl: LOOPBACK_BASE_URL, bridgeUrl: BRIDGE_BASE_URL });
    expect(resolveDashboardApi({})).toEqual({ baseUrl: LOOPBACK_BASE_URL, bridgeUrl: BRIDGE_BASE_URL });
  });
});
