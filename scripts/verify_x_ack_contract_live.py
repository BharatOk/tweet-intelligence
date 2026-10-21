"""Execute inside browser-use: real X source, malformed acknowledgement, no fake rows.

New direct runs require cap1; a resumed run keeps its existing cap/prefix and
halts on its first deliberately rejected ACK. VERIFY_STAGED observes
until a natural oversized delivery. RETRY_FROM_RUN_ID uses the existing linked
Retry contract; RESUME_RUN_ID continues a paused observation without restarting.
Follow-up reconciles source, removes the fault and verifies preferences/cleanup.
"""
import datetime
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

root = Path(r'C:\Users\mohit\OneDrive\Documents\Tweet Intelligence')
staged_only = bool(globals().get('VERIFY_STAGED', False))
retry_from = globals().get('RETRY_FROM_RUN_ID')
log = root / ('docs/X-STAGED-ACK-CONTRACT-LIVE-OCT19.jsonl' if staged_only else 'docs/X-ACK-CONTRACT-LIVE-OCT19.jsonl')
state_path = root / ('data/tmp/staged-ack-contract-live-state-oct19.json' if staged_only else 'data/tmp/ack-contract-live-state-oct19.json')
app = current_tab()['targetId']
context = cdp('Target.getTargetInfo', targetId=app)['targetInfo']['browserContextId']
app_sid = cdp('Target.attachToTarget', targetId=app, flatten=True)['sessionId']
run_id = globals().get('RESUME_RUN_ID')
sessions = {}


def emit(event):
    event['time_utc'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    with log.open('a', encoding='utf-8') as stream:
        stream.write(json.dumps(event, ensure_ascii=False) + '\n')


def api(path):
    deadline = time.monotonic() + 8
    while True:
        try:
            with urllib.request.urlopen('http://127.0.0.1:3010' + path, timeout=8) as response:
                return json.load(response)['data']
        except urllib.error.HTTPError as error:
            detail = json.loads(error.read()).get('error', {})
            if (error.code != 503 or not path.startswith('/v1/runs/')
                    or detail.get('code') != 'STORAGE_BUSY' or detail.get('retryable') is not True
                    or time.monotonic() >= deadline):
                raise
            emit({'event': 'receipt_busy', 'path': path, 'code': detail['code']})
            time.sleep(.5)


def evaluate(expression, sid=app_sid):
    response = cdp('Runtime.evaluate', expression=expression, session_id=sid,
                   awaitPromise=True, returnByValue=True, _response_timeout=12)
    if 'exceptionDetails' in response:
        raise RuntimeError(str(response['exceptionDetails']))
    return response['result'].get('value')


def pause():
    global run_id
    if not run_id:
        owned = evaluate('chrome.runtime.sendMessage({type:"GET_STATUS"})')['data']['x_collectors']
        if len(owned) == 1:
            run_id = owned[0]['run_id']
    if run_id and api('/v1/runs/' + run_id)['status'] == 'running':
        response = evaluate('chrome.runtime.sendMessage({type:"PAUSE_RUN",payload:{run_id:' + json.dumps(run_id) + '}})')
        assert response.get('ok'), response
        emit({'event': 'actual_collector_paused', 'run_id': run_id, 'ack': response})


if not staged_only and not run_id and not retry_from:
    assert api('/v1/settings')['max_posts_per_run'] == 1
initial = evaluate('chrome.runtime.sendMessage({type:"GET_STATUS"})')['data']
assert initial['outbox_count'] == 0
if run_id:
    assert api('/v1/runs/' + run_id)['status'] == 'paused'
    held = evaluate('chrome.storage.local.get(["x_owned_run_' + run_id + '","x_resume_' + run_id + '"])')
    assert held.get('x_owned_run_' + run_id) is True
    assert held['x_resume_' + run_id]['run_id'] == run_id
    assert all(r['run_id'] == run_id and r['paused'] for r in initial['x_collectors'])
else:
    assert initial['x_collectors'] == []
    assert initial['core']['data']['active_runs'] == []
if retry_from:
    previous = evaluate('chrome.storage.local.get(["latest_manual_source_runs","x_resume_' + retry_from + '"])')
    assert previous['latest_manual_source_runs']['x']['run_id'] == retry_from
    assert api('/v1/runs/' + retry_from)['status'] in ('failed', 'partial', 'interrupted')
evaluate('chrome.runtime.sendMessage({type:"PING"})')
worker = next(t for t in cdp('Target.getTargets')['targetInfos'] if t['type'] == 'service_worker'
              and t.get('browserContextId') == context and t.get('url', '').endswith('/abcckjflghfoiodbijgppbkfbojalidk/worker.js'))
worker_sid = cdp('Target.attachToTarget', targetId=worker['targetId'], flatten=True)['sessionId']
fault = r'''(()=>{
 const stagedOnly=STAGED_ONLY;
 const observeOnly=OBSERVE_ONLY;
 const original=globalThis.fetch;
 if(globalThis.__ackContract){if(globalThis.__ackContract.stagedOnly!==stagedOnly)throw Error('Different ACK gate still installed');return true;}
 const state=globalThis.__ackContract={stagedOnly,observeOnly,committed:null,blocked:0,checkpointBypass:0};
 globalThis.__ackContractOriginal=original;
 globalThis.fetch=async function(input,init){
  const u=new URL(typeof input==='string'?input:input.url);
  const local=u.origin==='http://127.0.0.1:3010';
  const final=local&&!observeOnly&&((!stagedOnly&&u.pathname==='/v1/x/batches')||(u.pathname==='/v1/x/content-chunks'&&JSON.parse(init.body).final));
  if(final){
   if(state.committed){state.blocked++;return new Response(JSON.stringify({ok:'true',data:{}}),{status:200,headers:{'Content-Type':'application/json'}});}
   const response=await original.call(this,input,init);const receipt=await response.clone().json();
   if(!response.ok||receipt.ok!==true)return response;
   const body=JSON.parse(init.body);
   state.committed={run_id:body.run_id,transport:u.pathname,item_key:body.item_key,receipt,
    bytes:new TextEncoder().encode(init.body).length,records:(body.records||[]).map(r=>({kind:r.kind,id:r.tweet_id||r.article_id||r.thread_id}))};
   return new Response(JSON.stringify({...receipt,ok:'true'}),{status:200,headers:{'Content-Type':'application/json'}});
  }
  const response=await original.call(this,input,init);
  if(local&&u.pathname==='/v1/x/checkpoints'){
   const body=await response.clone().json();if(body.ok&&body.data?.checkpoints){body.data.checkpoints=[];state.checkpointBypass++;
    return new Response(JSON.stringify(body),{status:response.status,headers:response.headers});}
  }
  return response;
 };return true;
})()'''
assert evaluate(fault.replace('STAGED_ONLY', json.dumps(staged_only)).replace('OBSERVE_ONLY', json.dumps(bool(globals().get('OBSERVE_ONLY', False)))), worker_sid) is True
state_path.parent.mkdir(parents=True, exist_ok=True)


def save_state(checkpoint=None, fault_state=None):
    state_path.write_text(json.dumps({'app': app, 'app_sid': app_sid, 'context': context,
        'worker_sid': worker_sid, 'worker_target': worker['targetId'], 'run_id': run_id,
        'checkpoint': checkpoint, 'fault': fault_state, 'staged_only': staged_only,
        'retry_from': retry_from, 'log': str(log)}), encoding='utf-8')


save_state()
emit({'event': 'fault_installed', 'app': app, 'context': context, 'worker': worker['targetId'],
      'scope': 'Real source/commit; malformed final ACK; temporary overlap bypass. Runtime only, no worker Debugger.',
      'staged_only': staged_only, 'retry_from': retry_from, 'configured_cap': api('/v1/settings')['max_posts_per_run']})
evaluate('delete window.__ackContractRunResult;true')
if run_id:
    if globals().get('NATIVE_RESUME', False):
        node = next(n for n in cdp('Accessibility.getFullAXTree')['nodes']
                    if n.get('role', {}).get('value') == 'button' and n.get('name', {}).get('value') == 'Resume')
        box = cdp('DOM.getBoxModel', backendNodeId=node['backendDOMNodeId'])['model']['content']
        x, y = sum(box[0::2]) / 4, sum(box[1::2]) / 4
        assert js(f"document.elementFromPoint({x},{y})?.closest('button')?.innerText") == 'Resume'
        click_at_xy(x, y)
        emit({'event': 'native_resume_clicked', 'run_id': run_id, 'position': [x, y]})
    else:
        evaluate('void chrome.runtime.sendMessage({type:"RESUME_RUN",payload:{run_id:' + json.dumps(run_id) + '}}).then(r=>window.__ackContractRunResult=r);true')
elif globals().get('NATIVE_RETRY', False):
    node = next(n for n in cdp('Accessibility.getFullAXTree')['nodes']
                if n.get('role', {}).get('value') == 'button' and n.get('name', {}).get('value') in ('Retry X (Twitter) error', 'Retry X (Twitter) collection'))
    box = cdp('DOM.getBoxModel', backendNodeId=node['backendDOMNodeId'])['model']['content']
    x, y = sum(box[0::2]) / 4, sum(box[1::2]) / 4
    assert evaluate(f"document.elementFromPoint({x},{y})?.closest('button')?.getAttribute('aria-label')") in ('Retry X (Twitter) error','Retry X (Twitter) collection')
    click_at_xy(x, y)
    emit({'event': 'native_source_retry_clicked', 'position': [x, y]})
else:
    payload = {'source': 'x', **({'retry': True} if retry_from else {})}
    evaluate('void chrome.runtime.sendMessage({type:"RUN_NOW",payload:' + json.dumps(payload) + '}).then(r=>window.__ackContractRunResult=r);true')
end = time.monotonic() + 180
try:
    while time.monotonic() < end:
        tick = time.monotonic()
        status = api('/v1/status')
        storage = evaluate('(async()=>{const s=await chrome.storage.local.get(null);return {owned:Object.keys(s).filter(k=>k.startsWith("x_owned_run_")&&s[k]===true).map(k=>k.slice(12)),checkpoints:Object.fromEntries(Object.entries(s).filter(([k])=>k.startsWith("x_resume_")))}})()')
        active = [r for r in status['active_runs'] if r['source'] == 'x' and r['run_id'] in storage['owned']]
        fault_state = evaluate('globalThis.__ackContract', worker_sid)
        if active:
            run_id = active[0]['run_id']
        if not run_id and fault_state.get('committed'):
            run_id = fault_state['committed']['run_id']
        checkpoint = storage['checkpoints'].get('x_resume_' + str(run_id))
        if retry_from and checkpoint:
            assert checkpoint.get('continued_from_run_id') == retry_from, 'Retry did not link the expected prior checkpoint; hold before further capture'
        targets = evaluate('(async()=>{const cp=' + json.dumps(checkpoint) + ';return cp?(await chrome.debugger.getTargets()).filter(t=>Number.isInteger(t.tabId)&&[cp.tab_id,cp.detail_tab_id].includes(t.tabId)).map(t=>t.id):[]})()')
        pages = []
        current_targets = {t['targetId']: t for t in cdp('Target.getTargets')['targetInfos']}
        for target in targets:
            if target not in current_targets:
                continue
            if current_targets[target]['type'] != 'page' or current_targets[target].get('browserContextId') != context:
                continue
            if target not in sessions:
                sessions[target] = cdp('Target.attachToTarget', targetId=target, flatten=True)['sessionId']
            try:
                page = evaluate(r'''({url:location.href,visible:document.visibilityState,focus:document.hasFocus(),
 attrs:Object.fromEntries([...document.documentElement.attributes].filter(a=>a.name.startsWith('data-ti')).map(a=>[a.name,a.value])),
 text:document.body.innerText.slice(0,4000),cards:[...document.querySelectorAll('article')].map(e=>({
  ids:[...e.querySelectorAll('a[href*="/status/"]')].map(a=>a.getAttribute('href')),
  controls:[...e.querySelectorAll('button,[role=button],a')].filter(a=>/show more|show this thread/i.test(a.innerText)).map(a=>a.innerText),
  articles:[...e.querySelectorAll('a[href*="/article/"]')].map(a=>a.getAttribute('href'))})),alerts:[...document.querySelectorAll('[role=alert]')].map(e=>e.innerText)})''', sessions[target])
                pages.append({'target': target, **page})
            except Exception:
                if any(t['targetId'] == target for t in cdp('Target.getTargets')['targetInfos']):
                    raise
        retry_controls = evaluate('[...document.querySelectorAll("button")].filter(b=>b.getAttribute("aria-label")==="Retry X (Twitter) error").map(b=>({label:b.getAttribute("aria-label"),disabled:b.disabled}))')
        emit({'event': 'observation', 'run_id': run_id, 'active': active, 'checkpoint': checkpoint, 'pages': pages, 'fault': fault_state, 'retry_controls': retry_controls})
        print(json.dumps({'run_id': run_id, 'states': [r['status'] for r in active],
            'pages': [{'url': p['url'], 'chars': len(p['text']), 'alerts': p['alerts']} for p in pages],
            'committed': bool(fault_state.get('committed'))}), flush=True)
        save_state(checkpoint, fault_state)
        if run_id and not active:
            verified = api('/v1/runs/' + run_id)
            if verified['status'] not in ('running', 'paused'):
                emit({'event': 'terminal', 'run': verified, 'fault': fault_state, 'checkpoint': checkpoint})
                print('TERMINAL', run_id, flush=True)
                break
        result = evaluate('window.__ackContractRunResult')
        if not run_id and result is not None:
            raise RuntimeError('No owned run: ' + str(result))
        time.sleep(max(0, 2 - (time.monotonic() - tick)))
    else:
        pause()
        emit({'event': 'observation_budget_hold', 'run_id': run_id})
except Exception as error:
    emit({'event': 'observer_error', 'run_id': run_id, 'error': str(error)})
    pause()
    raise
