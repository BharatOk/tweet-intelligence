import {afterEach,describe,it,expect,vi} from 'vitest';
import {retrySource} from './retry-source';

afterEach(()=>vi.unstubAllGlobals());
describe('source retry dispatch',()=>{
  it('routes X retry through the Core HTTP API in standalone mode',async()=>{
    const api={retryError:vi.fn().mockResolvedValue({ok:true,data:{run_id:'owned'}})};
    expect(await retrySource(api as any,'x','https://x.com/i/status/123','X_CAPTURE_FAILED')).toEqual({ok:true,data:{run_id:'owned'}});
    expect(api.retryError).toHaveBeenCalledWith('x','https://x.com/i/status/123');
  });
  it('returns the Core rejection without pretending success',async()=>{
    const rejection={ok:false,error:{message:'Account mismatch'}};
    const api={retryError:vi.fn().mockResolvedValue(rejection)};
    expect(await retrySource(api as any,'x')).toBe(rejection);
  });
  it('never invents retry success when the Core call throws',async()=>{
    const api={retryError:vi.fn().mockRejectedValue(new Error('Core unreachable'))};
    await expect(retrySource(api as any,'x')).rejects.toThrow('Core unreachable');
  });
  it('keeps exact YouTube retries on the Core acquisition path',async()=>{
    const api={retryError:vi.fn().mockResolvedValue({ok:true})};await retrySource(api as any,'youtube','https://www.youtube.com/watch?v=video');
    expect(api.retryError).toHaveBeenCalledWith('youtube','https://www.youtube.com/watch?v=video');
  });
});
