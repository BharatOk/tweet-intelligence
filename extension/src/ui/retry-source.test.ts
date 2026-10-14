import {afterEach,describe,it,expect,vi} from 'vitest';
import {retrySource} from './retry-source';

afterEach(()=>vi.unstubAllGlobals());
describe('source retry dispatch',()=>{
  it('routes X retry through the installed worker rather than a driverless Core job',async()=>{
    const api={retryError:vi.fn()};const sendMessage=vi.fn().mockResolvedValue({ok:true,data:{run_id:'owned'}});
    vi.stubGlobal('chrome',{runtime:{sendMessage}});
    expect(await retrySource(api as any,'x','https://x.com/i/status/123','X_CAPTURE_FAILED')).toEqual({ok:true,data:{run_id:'owned'}});
    expect(sendMessage).toHaveBeenCalledWith({type:'RUN_NOW',payload:{source:'x',retry:true}});
    expect(api.retryError).not.toHaveBeenCalled();
  });
  it('preserves worker rejection and never falls back to a fake Core start',async()=>{
    const rejection={ok:false,error:{message:'Account mismatch'}};const api={retryError:vi.fn()};
    vi.stubGlobal('chrome',{runtime:{sendMessage:vi.fn().mockResolvedValue(rejection)}});
    expect(await retrySource(api as any,'x')).toBe(rejection);expect(api.retryError).not.toHaveBeenCalled();
  });
  it('reports absent worker without claiming retry success',async()=>{
    vi.stubGlobal('chrome',undefined);const api={retryError:vi.fn()};
    await expect(retrySource(api as any,'x')).rejects.toThrow('Extension worker is unavailable');expect(api.retryError).not.toHaveBeenCalled();
  });
  it('keeps exact YouTube retries on the Core acquisition path',async()=>{
    const api={retryError:vi.fn().mockResolvedValue({ok:true})};await retrySource(api as any,'youtube','https://www.youtube.com/watch?v=video');
    expect(api.retryError).toHaveBeenCalledWith('youtube','https://www.youtube.com/watch?v=video');
  });
});
