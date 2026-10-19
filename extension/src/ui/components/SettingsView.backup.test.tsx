// @vitest-environment jsdom
import React from 'react';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { expect, it, vi } from 'vitest';
import { SettingsView } from './SettingsView';

it('keeps backup disabled until confirmed and labels lost responses as unconfirmed',async()=>{
 let finish:(value:any)=>void=()=>{};
 const api={getSettings:vi.fn(async()=>({ok:true,data:{}})),createBackup:vi.fn(()=>new Promise(resolve=>{finish=resolve;}))} as any;
 const container=document.createElement('div');document.body.append(container);const root=createRoot(container);(globalThis as any).IS_REACT_ACT_ENVIRONMENT=true;
 try{
  await act(async()=>root.render(<SettingsView api={api}/>));
  const button=[...container.querySelectorAll('button')].find(b=>b.textContent==='Create Backup Now')!;
  await act(async()=>button.click());expect(button.disabled).toBe(true);expect(container.textContent).toContain('Backing up...');
  await act(async()=>finish({ok:false,error:{code:'OFFLINE',message:'Connection closed'}}));
  expect(button.disabled).toBe(false);expect(container.textContent).toContain('Could not confirm backup completion');expect(container.textContent).not.toContain('Backup failed:');
  await act(async()=>button.click());expect(button.disabled).toBe(true);
  await act(async()=>finish({ok:false,error:{code:'BACKUP_FAILED',message:'Disk full'}}));
  expect(container.textContent).toContain('Backup failed: Disk full');expect(button.disabled).toBe(false);
  await act(async()=>button.click());
  await act(async()=>finish({ok:true,data:{backup_file:'verified-snapshot.duckdb'}}));
  expect(container.textContent).toContain('Backup created successfully at verified-snapshot.duckdb');expect(button.disabled).toBe(false);
 }finally{act(()=>root.unmount());container.remove();}
});
