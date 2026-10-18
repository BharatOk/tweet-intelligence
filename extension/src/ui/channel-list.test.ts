import { expect, it, vi } from 'vitest';
import { readAllChannels } from './channel-list';

const rows=(count:number)=>Array.from({length:count},(_,i)=>({channel_id:`UC_${i}`,enabled:i%2===0,preferred_languages:['es','en']}));
it('preserves all fields and disabled channels through complete legacy pages',async()=>{
  const all=rows(100);
  const getChannels=vi.fn(async(limit:number,offset:number)=>({ok:true,data:all.slice(offset,offset+limit)}));
  await expect(readAllChannels({getChannels} as any)).resolves.toEqual(all);
  expect(getChannels.mock.calls.map(call=>call[1])).toEqual([0,50,100]);
});
it('rejects a later page failure instead of returning a partial archive list',async()=>{
  const getChannels=vi.fn().mockResolvedValueOnce({ok:true,data:{channels:rows(50),total:75}})
    .mockResolvedValueOnce({ok:false,error:{message:'Second page unavailable'}});
  await expect(readAllChannels({getChannels} as any)).rejects.toThrow('Second page unavailable');
});
it('refuses repeated pages without looping or treating duplicate rows as a complete list',async()=>{
  const getChannels=vi.fn().mockResolvedValue({ok:true,data:{channels:rows(50),total:100}});
  await expect(readAllChannels({getChannels} as any)).rejects.toThrow('changed while loading');
  expect(getChannels).toHaveBeenCalledTimes(2);
});
it('rejects an empty page that contradicts an advertised remaining count',async()=>{
  const getChannels=vi.fn().mockResolvedValue({ok:true,data:{channels:[],total:75}});
  await expect(readAllChannels({getChannels} as any)).rejects.toThrow('incomplete');
});
