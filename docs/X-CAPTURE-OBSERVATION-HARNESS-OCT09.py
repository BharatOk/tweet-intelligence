import json,time,urllib.request,urllib.error,hashlib,os,threading,subprocess
from pathlib import Path
APP=os.environ['TI_X_APP_TARGET']
HOME=os.environ['TI_X_HOME_TARGET']
OUT=Path(os.environ.get('TI_X_OBSERVER_OUTPUT',r'C:\Users\mohit\OneDrive\Documents\Gemini CLI\docs\X-CAPTURE-OCT09.jsonl'))
sid=cdp('Target.attachToTarget',targetId=APP,flatten=True)['sessionId']
def ev(expr,target=None):
    ds=sid if target is None else cdp('Target.attachToTarget',targetId=target,flatten=True,_response_timeout=2)['sessionId']
    try:
        began=time.monotonic()
        r=cdp('Runtime.evaluate',session_id=ds,expression=expr,returnByValue=True,awaitPromise=True,_response_timeout=5 if target is not None else 8)
        elapsed=time.monotonic()-began
        if target is not None and elapsed>=2:
            emit({'case':'slow_browser_read','target':target,'elapsed_seconds':elapsed,'returned_url':r['result'].get('value',{}).get('url')})
        if r.get('exceptionDetails'):raise RuntimeError(str(r['exceptionDetails']))
        return r['result'].get('value')
    finally:
        if target is not None:
            try:cdp('Target.detachFromTarget',sessionId=ds,_response_timeout=2)
            except RuntimeError as e:
                if 'No session with given id' not in str(e):raise
def api(path,allow_storage_busy=False):
    began=time.time()
    def profile_slow_read():
        pid=int(os.environ.get('TI_CORE_PROFILE_PID','0'))
        if not pid:return
        try:
            probe=subprocess.run([r'C:\Users\mohit\OneDrive\Documents\Gemini CLI\.venv\Scripts\py-spy.exe','dump','--pid',str(pid)],capture_output=True,text=True,timeout=4)
            emit({'case':'slow_core_stack','path':path,'pid':pid,'at':time.time(),'returncode':probe.returncode,'stack':probe.stdout,'error':probe.stderr})
        except Exception as error:emit({'case':'slow_core_stack_error','error':str(error),'path':path})
    timer=threading.Timer(2,profile_slow_read)
    timer.daemon=True
    timer.start()
    try:
        with urllib.request.urlopen('http://127.0.0.1:3010'+path,timeout=8) as r:data=json.load(r)['data']
        if time.time()-began>=2:emit({'case':'slow_core_read','path':path,'elapsed_seconds':time.time()-began})
        return data
    except urllib.error.HTTPError as error:
        body=json.loads(error.read())
        if allow_storage_busy and error.code==503 and body.get('error',{}).get('code')=='STORAGE_BUSY' and body['error'].get('retryable'):
            emit({'case':'receipt_storage_busy','path':path,'elapsed_seconds':time.time()-began,'response':body})
            return None
        emit({'case':'failed_core_read','path':path,'elapsed_seconds':time.time()-began,'exception':type(error).__name__,'response':body})
        raise
    except Exception as error:
        emit({'case':'failed_core_read','path':path,'elapsed_seconds':time.time()-began,'exception':type(error).__name__,'error':str(error)})
        raise
    finally:
        timer.cancel()


def emit(data):
    with OUT.open('a',encoding='utf-8') as f:f.write(json.dumps(data,ensure_ascii=True)+'\n')
def held_read(expr):
    """Recover a read-only ownership check while retaining this observer's buffers."""
    global observer_paused
    for attempt in range(4):
        try:return ev(expr)
        except Exception as error:
            if 'timed out' not in str(error) or not run_id:raise
            emit({'case':'ownership_read_timeout','run_id':run_id,'attempt':attempt+1,'expression':expr,'error':str(error)})
            if not observer_paused:
                acknowledgment=ev('chrome.runtime.sendMessage({type:"PAUSE_RUN",payload:{run_id:'+json.dumps(run_id)+'}})')
                emit({'case':'ownership_read_pause','run_id':run_id,'ack':acknowledgment})
                if not acknowledgment.get('ok') or not acknowledgment.get('data',{}).get('collector_pause_acknowledged'):raise
                observer_paused=True
            if attempt==3:raise RuntimeError('Four ownership reads failed; collector remains paused, no fifth retry.')
            time.sleep(2)
def stop(reason):
    emit({'stop_reason':reason,'at':time.time()})
    return ev('chrome.runtime.sendMessage({type:"CANCEL_RUN",payload:{run_id:'+json.dumps(run_id)+'}})') if run_id else None
DOM=r'''(()=>{if(!window.__tiObservedErrors){window.__tiObservedErrors=[];window.addEventListener('unhandledrejection',e=>window.__tiObservedErrors.push({at:Date.now(),name:e.reason?.name,message:String(e.reason?.message||e.reason).slice(0,800),status:e.reason?.status}));}if(!window.__tiObservedClickListener){window.__tiObservedClicks=[];window.__tiObservedClickListener=e=>{const t=e.target instanceof Element?e.target:null;if(!t)return;const c=t.closest('button,a,[role="button"],[role="link"]')||t;const text=(c.textContent||'').replace(/\s+/g,' ').trim();const article=t.closest('article[data-testid="tweet"]');if(/^(show more|show this thread|show thread|retry|refresh)$/i.test(text)||c.querySelector('[data-testid="article-cover-image"]')||(c.getAttribute('href')||'').includes('/article/'))window.__tiObservedClicks.push({at:Date.now(),text:text.slice(0,200),href:c.getAttribute('href'),post:[...article?.querySelectorAll('a[href]')||[]].find(a=>a.querySelector('time'))?.getAttribute('href')});};document.addEventListener('click',window.__tiObservedClickListener,true);}const primary=document.querySelector('[data-testid="primaryColumn"]')||document.body;const boundary=[...primary.querySelectorAll('h1,h2,h3,[role="heading"]')].find(e=>/^(discover more|sourced from across x)$/i.test((e.textContent||'').replace(/\s+/g,' ').trim()));const recommendationIds=boundary?[...primary.querySelectorAll('article[data-testid="tweet"]')].filter(e=>Boolean(boundary.compareDocumentPosition(e)&Node.DOCUMENT_POSITION_FOLLOWING)).map(e=>[...e.querySelectorAll('a[href]')].find(a=>a.querySelector('time'))?.getAttribute('href')?.split('/status/')[1]?.split('?')[0]).filter(Boolean):[];return ({paused:document.documentElement.getAttribute("data-ti-paused"),retryControls:[...primary.querySelectorAll('button,a,[role="button"]')].filter(e=>!e.closest('article[data-testid="tweet"]')&&/^(retry|refresh)$/i.test(e.textContent.trim())).map(e=>e.textContent.trim()),online:navigator.onLine,networkState:document.documentElement.getAttribute("data-ti-network"),sourceErrors:window.__tiObservedErrors.slice(-5),loading:[...document.querySelectorAll('[role="progressbar"]')].filter(e=>{const s=getComputedStyle(e);return e.getClientRects().length&&s.display!=="none"&&s.visibility!=="hidden"&&s.opacity!=="0"}).map(e=>({label:e.getAttribute("aria-label"),ancestors:[e,...function*(p){while(p){yield p;p=p.parentElement}}(e.parentElement)].map(p=>p.getAttribute("data-testid")).filter(Boolean).slice(0,8)})),recommendationIds,clicks:window.__tiObservedClicks.splice(0),url:location.href,timeOrigin:performance.timeOrigin,readyState:document.readyState,nav:performance.getEntriesByType("navigation").map(e=>({responseStart:e.responseStart,responseEnd:e.responseEnd,domInteractive:e.domInteractive,domComplete:e.domComplete})),visibility:document.visibilityState,focus:document.hasFocus(),v:innerHeight,y:Math.round(scrollY),headings:[...document.querySelectorAll("h2,[role=heading]")].map(e=>e.textContent),notificationCells:[...document.querySelectorAll("[data-testid=cellInnerDiv]")].map(e=>e.innerText.slice(0,700)).slice(0,12),bodyText:document.body.innerText.slice(0,500),cards:[...document.querySelectorAll('article[data-testid=tweet]')].map(a=>({id:[...a.querySelectorAll('a[href]')].find(e=>e.querySelector('time'))?.getAttribute('href'),chars:a.querySelector('[data-testid=tweetText]')?.textContent.length,showMore:[...a.querySelectorAll('button,a,[role=button],span')].some(e=>/^show more$/i.test(e.textContent.replace(/\s+/g,' ').trim())),article:!!a.querySelector('[data-testid=article-cover-image],a[href*="/article/"]:not([href*="/media/"])'),thread:[...a.querySelectorAll('span')].some(e=>/^show (this )?thread$/i.test(e.textContent.trim())),bodyChars:a.querySelector('[data-testid=longformRichTextComponent]')?.textContent.length})),articleBodyChars:document.querySelector('[data-testid=longformRichTextComponent]')?.textContent.length,alerts:[...document.querySelectorAll('[role=alert]')].map(e=>e.innerText)})})()'''
def verified_quote_chain(records, quote_id):
    # Thread membership may sit behind several canonically verified quoted posts.
    tweets={r.get('tweet_id'):r for r in records if r.get('kind')=='tweet'}
    chain=[]
    while quote_id and quote_id not in chain:
        chain.append(quote_id)
        thread=next((r for r in records if r.get('kind')=='thread' and
                     r.get('coverage_state')=='complete' and
                     r.get('coverage',{}).get('member_detail_verified') is True and
                     quote_id in r.get('tweet_ids',[])),None)
        if thread:return {'chain':chain,'thread':thread['thread_id'],'members':thread['tweet_ids']}
        quoted=tweets.get(quote_id,{})
        if quoted.get('content_state')!='complete':return None
        quote_id=quoted.get('quote_tweet_id')
    return None

observer_fault_injected=False
def native_dom(tab_id):
    global observer_fault_injected
    if os.environ.get('TI_X_OBSERVER_FAULT')=='1' and not observer_fault_injected and len(set(stored)&set(expected))>=2:
        observer_fault_injected=True
        raise RuntimeError('Controlled observer read loss; verify pause/resume of same collector.')
    # Same DOM through the pinned app; slow reads are recorded, ten-second timeout remains fatal.
    # Avoid attach/detach of a second page-debugging session on every observation.
    began=time.monotonic()
    result=cdp('Runtime.evaluate',session_id=sid,
        expression='chrome.scripting.executeScript({target:{tabId:'+str(tab_id)+'},world:"MAIN",func:'+DOM[:-2]+'}).then(rs=>rs[0]?.result)',
        returnByValue=True,awaitPromise=True,_response_timeout=10)
    if result.get('exceptionDetails'):raise RuntimeError(str(result['exceptionDetails']))
    value=result['result'].get('value')
    if not value:raise RuntimeError('Owned X page did not return an observation.')
    if time.monotonic()-began>=2:emit({'case':'slow_native_browser_read','tab_id':tab_id,'elapsed_seconds':time.monotonic()-began,'returned_url':value['url']})
    return value

network_cases=[float(x) for x in os.environ.get('TI_X_NETWORK_FAULT_SECONDS','').split(',') if x]
network_stop=os.environ.get('TI_X_NETWORK_STOP')=='1'
observer_paused=False;collector_request_rejected=False
network_phase=0;network_active=None;network_sessions={};network_next_roots=1
run_id=None;step=-1;blank_since={};thread_members={};recommendations={};stored={};pending_batches={};expected={};seen_features={};last_progress=time.time();last_signature=None;stopped=False;minimized_once=False;collection_window=None
try:
    assert cdp('Target.getTargetInfo',targetId=APP)['targetInfo']['browserContextId']==cdp('Target.getTargetInfo',targetId=HOME)['targetInfo']['browserContextId']
    checkpoint_path=os.environ.get('TI_X_RESUME_CHECKPOINT')
    checkpoint=json.loads(Path(checkpoint_path).read_text(encoding='utf-8')) if checkpoint_path else None
    active_runs=api('/v1/status')['active_runs']
    assert not any(r['status']=='running' and r.get('source')=='x' for r in active_runs)
    initial=ev('chrome.windows.getAll().then(ws=>ws.map(w=>({id:w.id,state:w.state})))')
    windows={w['id'] for w in initial}
    resumed_prefix=set()
    if checkpoint:
        run_id=checkpoint['run_id']
        assert api('/v1/runs/'+run_id)['status']=='paused','Resume must preserve a paused run, never revive a terminal row.'
        expected=checkpoint['observer_state']['expected'];stored=checkpoint['observer_state']['stored'];seen_features=checkpoint['observer_state']['features']
        resumed_prefix=set(checkpoint['captured_root_ids'])
        collection_window=checkpoint.get('window_id')
        if collection_window not in windows:collection_window=None
        windows.discard(collection_window)
        minimized_once=any(w['id']==collection_window and w['state']=='minimized' for w in initial)
        # Journal is the durable observer checkpoint; only the vanished document is replaced.
        emit({'case':'resume_initial','run_id':run_id,'at':time.time(),'checkpoint_path':checkpoint_path,'restored_verified_roots':len(resumed_prefix),'anchor':checkpoint['after_tweet_id'],'windows':initial,'trigger':'RESUME_RUN same Core run; no RUN_NOW; timeline seeks without extracting verified prefix'})
        trigger={ 'type':'RESUME_RUN','payload':{'run_id':run_id} }
    else:
        bypass=os.environ.get('TI_X_ACCEPTANCE_BYPASS')=='1'
        emit({'case':'initial','at':time.time(),'windows':initial,'source':'installed-X-worker','observation_route':'browser-use pinned app/native scripting DOM;10sdeadline;all reads>=2s logged','trigger':'actual RUN_NOW X worker message; UI button gate not tested','checkpoint_bypass':bypass})
        trigger={'type':'RUN_NOW','payload':{'source':'x'}}
    listener="window.__caseEvents=window.__caseEvents||[];if(window.__caseListener)chrome.runtime.onMessage.removeListener(window.__caseListener);window.__caseListener=(m)=>{if(['EXTRACT_X_DETAIL','X_BATCH','X_CAPTURE_ERROR'].includes(m.type))window.__caseEvents.push(m);};chrome.runtime.onMessage.addListener(window.__caseListener);window.__caseRun={pending:true};"
    if os.environ.get('TI_X_UI_RETRY')=='1':
        ev(listener+'true')
        nodes=[n for n in cdp('Accessibility.getFullAXTree',session_id=sid)['nodes'] if n.get('role',{}).get('value')=='button' and n.get('name',{}).get('value')=='Retry X (Twitter) error']
        assert len(nodes)==1,'Exactly one native X Retry control required'
        q=cdp('DOM.getBoxModel',session_id=sid,backendNodeId=nodes[0]['backendDOMNodeId'])['model']['content'];x=sum(q[0::2])/4;y=sum(q[1::2])/4
        emit({'case':'native_x_retry','before':ev('document.body.innerText')})
        ev('window.__caseOriginalSend=chrome.runtime.sendMessage;{const original=window.__caseOriginalSend;chrome.runtime.sendMessage=function(message,...args){const result=original.call(chrome.runtime,message,...args);if(message.type==="RUN_NOW")return result.then(r=>{window.__caseRun={pending:false,result:r};return r;});return result;};}true')
        for event_type in ('mousePressed','mouseReleased'):cdp('Input.dispatchMouseEvent',session_id=sid,type=event_type,x=x,y=y,button='left',clickCount=1)
    elif os.environ.get('TI_X_UI_RESUME')=='1':
        assert checkpoint,'UI Resume must use the preserved checkpoint'
        ev(listener+'if(window.__caseOriginalSend)chrome.runtime.sendMessage=window.__caseOriginalSend;window.__caseOriginalSend=chrome.runtime.sendMessage;{const original=window.__caseOriginalSend;chrome.runtime.sendMessage=function(message,...args){const result=original.call(chrome.runtime,message,...args);if(message.type==="RESUME_RUN")return result.then(r=>{window.__caseRun={pending:false,result:r};return r;});return result;};}true')
        nodes=[n for n in cdp('Accessibility.getFullAXTree',session_id=sid)['nodes'] if n.get('role',{}).get('value')=='button' and n.get('name',{}).get('value')=='Resume']
        assert len(nodes)==1,'Exactly one live Resume control required'
        q=cdp('DOM.getBoxModel',session_id=sid,backendNodeId=nodes[0]['backendDOMNodeId'])['model']['content'];x=sum(q[0::2])/4;y=sum(q[1::2])/4
        emit({'case':'overview_resume_ui_click','run_id':run_id,'before':ev('document.body.innerText')})
        for event_type in ('mousePressed','mouseReleased'):cdp('Input.dispatchMouseEvent',session_id=sid,type=event_type,x=x,y=y,button='left',clickCount=1)
    else:
        ev(listener+"chrome.runtime.sendMessage("+json.dumps(trigger)+",r=>window.__caseRun={pending:false,result:r,error:chrome.runtime.lastError?.message});true")
    start_step=checkpoint['observer_state']['step']+1 if checkpoint else 0
    for step in range(start_step,start_step+300):
        started=time.time();p={'step':step,'at':started,'pages':[]};fault=None
        state=ev('({events:window.__caseEvents.splice(0),callback:window.__caseRun})')
        p['callback']=state['callback'];p['events']=[]
        if state['callback'].get('pending') is False and state['callback'].get('result',{}).get('ok') is False:
            # A rejected request never created a collector; do not cancel its held Core row.
            collector_request_rejected=True
            raise RuntimeError('Collector request rejected: '+json.dumps(state['callback']['result']))
        core=api('/v1/status');runs=[r for r in core.get('active_runs',[]) if r.get('source')=='x' and (r['run_id']==run_id if run_id else r['status']=='running')]
        if runs:run_id=runs[0]['run_id']
        p['runs']=[{k:r.get(k) for k in ('run_id','status','counts','errors')} for r in runs]
        for event in state['events']:
            data=event.get('payload',{});run_id=run_id or data.get('run_id')
            if event['type']=='EXTRACT_X_DETAIL':
                if data['tweet_id'] in resumed_prefix:fault='Resumed collector re-extracted a verified timeline root: '+data['tweet_id']
                expected[data['tweet_id']]=data;p['events'].append(event)
            if event['type']=='X_CAPTURE_ERROR':fault='Capture error: '+data.get('message','');p['events'].append(event)
            if event['type']=='X_BATCH':
                records=data.get('records',[])
                batch_key=hashlib.sha256(json.dumps(records,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
                pending_batches[batch_key]=records
                for r in records:
                    kind=r.get('kind');identity=r.get('tweet_id') or r.get('thread_id') or r.get('article_id')
                    vectors=r.get('embeddings') or []
                    p['events'].append({'type':'batch_record','kind':kind,'id':identity,'state':r.get('content_state',r.get('coverage_state')),'chars':len(r.get('clean_text',r.get('content_text',''))),'vector_count':len(vectors),'delivered_text_sha256':hashlib.sha256(r.get('clean_text',r.get('content_text','')).encode()).hexdigest()})
                    if kind=='thread':
                        root=r.get('root_tweet_id',identity);thread_members[root]=set(r.get('tweet_ids',[]))
                        excluded=thread_members[root]&recommendations.get(root,set())
                        if excluded:fault='Thread contains observed recommendation: '+root+' '+','.join(sorted(excluded))
                    if kind=='tweet' and expected.get(identity,{}).get('expect_quoted_thread'):
                        quote_id=r.get('quote_tweet_id') or r.get('quote_id')
                        chain=verified_quote_chain(records,quote_id)
                        if not chain:fault='Required quoted thread missing from delivered parent: '+identity
                        else:p.setdefault('quote_checks',[]).append({'parent':identity,'quote':quote_id,**chain})
                    if kind=='tweet' and seen_features.get(identity,{}).get('article') and not any(a.get('kind')=='article' for a in records):fault='Observed article not delivered: '+identity
        if core.get('storage_busy'):
            p['storage_busy']={'status_observed_at':core.get('status_observed_at'),'activity':core.get('x_batch_activity')}
            p['storage_busy']['ui_text']=ev('document.body.innerText.slice(0,1200)')
        if run_id and pending_batches and not core.get('storage_busy'):
            committed=((api('/v1/runs/'+run_id,allow_storage_busy=True) or {}).get('coverage') or {}).get('x_batch_receipts',{})
            for key in list(pending_batches):
                if key not in committed:continue
                for record in pending_batches.pop(key):
                    if record.get('kind')=='article':
                        if not record.get('full_body_source_end_observed'):fault='Article lacks source-end proof: '+record['article_id']
                        article=api('/v1/articles/'+record['article_id'])
                        actual_article=article['raw_text']
                        if actual_article!=record['content_text'] or article['text']!=record['content_text']:fault='Committed article text differs: '+record['article_id']
                        if article['blocks']!=record['blocks']:fault='Committed article blocks differ: '+record['article_id']
                        stored['article:'+record['article_id']]={'chars':len(actual_article),'sha256':hashlib.sha256(actual_article.encode()).hexdigest(),'source_end':record.get('full_body_source_end_observed'),'exact_delivered_text_match':actual_article==record['content_text'],'exact_delivered_blocks_match':article['blocks']==record['blocks'],'block_count':len(article['blocks'])}
                        p.setdefault('article_readbacks',[]).append({'id':record['article_id'],**stored['article:'+record['article_id']]})
                    if record.get('kind')!='tweet':continue
                    persisted=api('/v1/tweets/'+record['tweet_id'])
                    actual=persisted.get('clean_text',persisted.get('raw_text',''))
                    if actual!=record.get('clean_text',record.get('raw_text','')):fault='Committed stored text differs: '+record['tweet_id']
                    stored[record['tweet_id']]={'chars':len(actual),'sha256':hashlib.sha256(actual.encode()).hexdigest()}
                    p.setdefault('readbacks',[]).append({'id':record['tweet_id'],**stored[record['tweet_id']],'exact_delivered_text_match':actual==record.get('clean_text',record.get('raw_text',''))})
                p.setdefault('commit_receipts',[]).append(key)
        ownership=held_read('Promise.all([chrome.tabs.query({}),chrome.debugger.getTargets(),chrome.runtime.sendMessage({type:"GET_STATUS"})]).then(([tabs,targets,status])=>({tabs,targets,collectors:status.data?.x_collectors||[]}))')
        p['windows']=held_read('chrome.windows.getAll().then(ws=>ws.map(w=>({id:w.id,state:w.state,focused:w.focused})))')
        collector=next((c for c in ownership['collectors'] if c['run_id']==run_id),None)
        owned=set()
        if collector:
            checkpoint=held_read('chrome.storage.local.get("x_resume_'+run_id+'").then(s=>s["x_resume_'+run_id+'"]||null)')
            if checkpoint:
                owned={checkpoint.get('tab_id'),checkpoint.get('detail_tab_id')}-{None}
                collection_window=checkpoint.get('window_id')
                if collection_window not in windows:raise RuntimeError('Collector created a window outside initial user windows')
        # Observe only checkpoint-owned tabs; never change the user's window state.
        for target in ownership['targets']:
            if target.get('tabId') in owned and target.get('url','').startswith('https://x.com/'):
                try:dom=native_dom(target['tabId'])
                except Exception as e:
                    # Navigation/closure can return several error messages; inspect identity, not wording.
                    vanished = target['id'] not in {t['targetId'] for t in cdp('Target.getTargets', _response_timeout=2)['targetInfos']}
                    if vanished:
                        p.setdefault('closed_during_read',[]).append({'target':target['id'],'url':target.get('url'),'error':str(e),'confirmed_absent':vanished});continue
                    emit({'case':'failed_browser_read','target':target['id'],'url':target.get('url'),'error':str(e)})
                    if not observer_paused:
                        acknowledgment=ev('chrome.runtime.sendMessage({type:"PAUSE_RUN",payload:{run_id:'+json.dumps(run_id)+'}})')
                        emit({'case':'observer_pause','run_id':run_id,'ack':acknowledgment,'core':api('/v1/runs/'+run_id,allow_storage_busy=True)})
                        if not acknowledgment.get('ok') or not acknowledgment.get('data',{}).get('collector_pause_acknowledged'):
                            raise RuntimeError('Cannot preserve an unobserved run without an acknowledged collector pause.')
                        observer_paused=True
                    # Keep this Python observer's root/receipt/feature state and the collector's cursor.
                    # Retry page reads only while collection is held; never issue another RUN_NOW.
                    for attempt in range(4):
                        time.sleep(2)
                        try:
                            dom=native_dom(target['tabId'])
                            emit({'case':'observer_read_recovered','run_id':run_id,'target':target['id'],'dom':dom,'core':api('/v1/runs/'+run_id,allow_storage_busy=True)})
                            break
                        except Exception as retry_error:
                            if target['id'] not in {t['targetId'] for t in cdp('Target.getTargets', _response_timeout=2)['targetInfos']}:
                                p.setdefault('closed_during_read',[]).append({'target':target['id'],'confirmed_absent':True,'error':str(retry_error)})
                                dom=None
                                break
                            emit({'case':'observer_waiting_while_paused','run_id':run_id,'error':str(retry_error)})
                            record=api('/v1/runs/'+run_id,allow_storage_busy=True)
                            if record and record.get('status') not in ('running','paused'):
                                raise RuntimeError('Collector ended while observation was paused.')
                    else:
                        raise RuntimeError('Four reads failed; collector remains paused, no fifth retry.')
                    if dom is None:continue
                dom['tab_id']=target['tabId'];dom['target_id']=target['id']
                p['pages'].append(dom)
                root=dom['url'].split('/status/')[-1].split('?')[0] if '/status/' in dom['url'] else None
                if root and dom.get('recommendationIds'):
                    recommendations.setdefault(root,set()).update(dom['recommendationIds'])
                    excluded=thread_members.get(root,set())&recommendations[root]
                    if excluded:fault='Thread contains observed recommendation: '+root+' '+','.join(sorted(excluded))
                if dom.get('online') is False:
                    blank_since.pop(target['id'],None)
                elif not dom.get('bodyText'):
                    blank_since.setdefault(target['id'],time.time())
                    if time.time()-blank_since[target['id']]>15:fault='Collection page blank for15seconds: '+dom['url']
                else:blank_since.pop(target['id'],None)
                if '/i/timeline' in dom['url']:
                    for card in dom['cards']:
                        identity=(card.get('id') or '').split('/status/')[-1].split('?')[0]
                        if identity:seen_features[identity]={k:seen_features.get(identity,{}).get(k,False) or card.get(k,False) for k in ('showMore','article','thread')}
        if observer_paused:
            acknowledgment=ev('chrome.runtime.sendMessage({type:"RESUME_RUN",payload:{run_id:'+json.dumps(run_id)+'}})')
            emit({'case':'observer_resume','run_id':run_id,'ack':acknowledgment,'same_run':True})
            if not acknowledgment.get('ok') or not acknowledgment.get('data',{}).get('collector_pause_acknowledged'):
                raise RuntimeError('Collector remains held because resume was not acknowledged.')
            observer_paused=False
            last_progress=time.time()
        # Diagnostic-only network faults on owned pages. Production uses no Network domain.
        if network_phase < len(network_cases) and network_active is None and len(set(stored)&set(expected)) >= network_next_roots and any('/status/' in page['url'] and page['url'].split('/status/')[-1].split('?')[0] not in stored for page in p['pages']):
            network_active={'started_at':time.time(),'seconds':network_cases[network_phase],'phase':network_phase,
                            'stored_before':len(stored),'roots_before':len(set(stored)&set(expected)),
                            'pages_before':p['pages'],'sessions':[]}
            for target in ownership['targets']:
                if target.get('tabId') not in owned:continue
                session=cdp('Target.attachToTarget',targetId=target['id'],flatten=True)['sessionId']
                network_sessions[session]=target['id'];network_active['sessions'].append(session)
                cdp('Network.enable',session_id=session)
                cdp('Network.emulateNetworkConditions',session_id=session,offline=True,latency=0,downloadThroughput=-1,uploadThroughput=-1)
            assert network_active['sessions'],'No owned page available for network fault'
            emit({'case':'network_fault_started',**{k:v for k,v in network_active.items() if k!='sessions'}})
        if network_active:
            p['network_fault']={k:v for k,v in network_active.items() if k!='sessions'}
            p['network_core']=(api('/v1/runs/'+run_id,allow_storage_busy=True) or {}).get('coverage',{}).get('network_wait')
            p['network_ui_waiting']=bool(ev('document.body.innerText.includes("Waiting for network")'))
            if time.time()-network_active['started_at'] >= network_active['seconds']:
                if network_stop and network_phase==len(network_cases)-1:
                    began=time.monotonic();ack=stop('Controlled offline Stop durability probe');stopped=True
                    emit({'case':'network_offline_stop','ack':ack,'elapsed_seconds':time.monotonic()-began,'network_core':p['network_core']})
                else:
                    for session in network_active['sessions']:
                        cdp('Network.emulateNetworkConditions',session_id=session,offline=False,latency=0,downloadThroughput=-1,uploadThroughput=-1)
                    emit({'case':'network_restored','phase':network_phase,'offline_seconds':time.time()-network_active['started_at'],
                          'root_count':len(set(stored)&set(expected)),'network_core':p['network_core']})
                network_next_roots=len(set(stored)&set(expected))+3
                network_phase+=1;network_active=None
        signature=json.dumps([[(e.get('type'),e.get('id'),e.get('payload',{}).get('tweet_id')) for e in p['events']],p['pages'],[r.get('counts') for r in runs]])
        if signature!=last_signature:last_progress=time.time();last_signature=signature
        if any(r.get('errors') for r in runs):fault=fault or 'Core error: '+json.dumps([r.get('errors') for r in runs])
        if any(page.get('online') is False for page in p['pages']):
            last_progress=time.time();p['network_wait_observed']=True
        elif run_id and (api('/v1/runs/'+run_id,allow_storage_busy=True) or {}).get('status')=='paused':
            last_progress=time.time();p['collector_held']=True
        elif time.time()-last_progress>45:fault=fault or 'No observed progress for45seconds'
        emit(p);print(json.dumps({'step':step,'run_id':run_id,'pages':[(x['url'],x['y'],len(x['cards'])) for x in p['pages']],'stored_count':len(stored),'committed_timeline_roots':len(set(stored)&set(expected)),'fault':fault}),flush=True)
        if os.environ.get('TI_X_GENERIC_OBSERVER_FAULT')=='1' and len(set(stored)&set(expected))>=2:
            raise RuntimeError('Controlled general observer exception after verified commits.')
        if fault:
            raise RuntimeError(fault)  # The exception handler holds the actual collector; it never resets traversal.
        if len(set(stored)&set(expected))>=220 and not stopped:
            stopped=True;emit({'stop_ack':stop('220root observed traversal complete')})
        if state['callback'].get('pending') is False and not runs and (api('/v1/runs/'+run_id,allow_storage_busy=True) or {}).get('status') in ('success','partial','failed','interrupted'):
            emit({'case':'terminal','at':time.time(),'callback':state['callback'],'core_run':api('/v1/runs/'+run_id) if run_id else None,'stored':stored,'expected':expected,'features':seen_features,'windows':ev('chrome.windows.getAll().then(ws=>ws.map(w=>({id:w.id,state:w.state})))')});break
        time.sleep(max(.1,2-(time.time()-started)))
    else:raise RuntimeError('Observation deadline; preserve collector paused for continuation.')
except Exception as e:
    emit({'case':'observer_failure','error':str(e),'run_id':run_id,'stored':stored,'expected':expected,'features':seen_features})
    # Any observer exception, including API/analysis errors, first holds the real run.
    # Do not discard traversal merely because the observer Python process is ending.
    if not observer_paused and run_id and not collector_request_rejected:
        try:
            record=api('/v1/runs/'+run_id,allow_storage_busy=True)
            if record and record.get('status') in ('running','paused'):
                worker=ev('chrome.runtime.sendMessage({type:"GET_STATUS"})')
                collector=next((c for c in worker.get('data',{}).get('x_collectors',[]) if c['run_id']==run_id),None)
                if record['status']=='paused' and (not collector or collector.get('paused')):
                    observer_paused=True
                    emit({'case':'already_safely_held','run_id':run_id,'collector':collector})
                else:
                    acknowledgment=ev('chrome.runtime.sendMessage({type:"PAUSE_RUN",payload:{run_id:'+json.dumps(run_id)+'}})')
                    emit({'case':'observer_exception_pause','run_id':run_id,'ack':acknowledgment})
                    observer_paused=bool(acknowledgment.get('ok') and acknowledgment.get('data',{}).get('collector_pause_acknowledged'))
                    if not observer_paused and collector:emit({'stop_ack':stop('Actual active collector could not be held: '+str(e))})
        except Exception as second:
            emit({'case':'pause_unavailable','run_id':run_id,'error':str(second)})
            # A tool failure cannot prove that a held Core row needs cancellation.
            # Preserve its history/checkpoint; do not terminalize it on an unknown state.
    if observer_paused:
        emit({'case':'collector_preserved_paused','run_id':run_id,'stored':stored,'expected':expected,'features':seen_features,'collection_window':collection_window})
        checkpoint=ev('chrome.storage.local.get("x_resume_'+run_id+'").then(s=>s["x_resume_'+run_id+'"])')
        if checkpoint and step>=0:
            checkpoint['observer_state']={'step':step,'stored':stored,'expected':expected,'features':seen_features}
            checkpoint['window_id']=collection_window
            Path(os.environ.get('TI_X_PAUSED_CHECKPOINT',str(OUT.with_suffix('.checkpoint.json')))).write_text(json.dumps(checkpoint,ensure_ascii=False),encoding='utf-8')
    raise
finally:
    for session,target in network_sessions.items():
        try:
            cdp('Network.emulateNetworkConditions',session_id=session,offline=False,latency=0,downloadThroughput=-1,uploadThroughput=-1,_response_timeout=2)
            cdp('Target.detachFromTarget',sessionId=session,_response_timeout=2)
        except Exception as error:
            if target in {t['targetId'] for t in cdp('Target.getTargets')['targetInfos']}:raise
    ev('chrome.runtime.onMessage.removeListener(window.__caseListener);if(window.__caseOriginalSend){chrome.runtime.sendMessage=window.__caseOriginalSend;delete window.__caseOriginalSend;}true')
    cdp('Target.detachFromTarget',sessionId=sid)




