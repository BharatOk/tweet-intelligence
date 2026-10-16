"""Durable bounded YouTube retries, dispatched by the existing Core scheduler."""
from datetime import datetime, timedelta, timezone
from . import repository


def schedule_retry(db, item_id, status, *, channel=False, now=None):
    now = now or datetime.now(timezone.utc)
    table, key = ('youtube_channels','channel_id') if channel else ('videos','video_id')
    attempts = db.execute(f'SELECT retry_attempts FROM {table} WHERE {key}=?',[item_id]).fetchone()[0] or 0
    delays = (1,5,15) if channel else ((360,1440,4320) if status in ('no_captions','captions_disabled') else (1,10,60))
    eligible = channel or status in ('failed','timeout','no_captions','captions_disabled')
    after = now + timedelta(minutes=delays[attempts]) if eligible and attempts < len(delays) else None
    db.execute(f'UPDATE {table} SET retry_after=? WHERE {key}=?',[after,item_id])
    return after


def dispatch_due(db, config, pipeline, *, now=None, should_stop=None):
    """Claim only due work under the owner lock; never consume a daily date."""
    from . import scheduler
    now = now or datetime.now(timezone.utc)
    with db.transaction():
        if should_stop is not None and should_stop():
            return None
        if repository.get_active_run(db,'youtube'):
            return None
        if db.execute("SELECT COUNT(*) FROM runs WHERE source='youtube' AND retry_after>?",[now]).fetchone()[0]:
            return None
        settings=config.load_settings()
        if not settings.get('schedule',{}).get('automatic_enabled',True):
            return None
        cap=settings.get('max_videos_per_channel',50)
        videos=[]
        for channel in repository.list_channels(db,enabled_only=True):
            rows=db.execute("SELECT video_id FROM videos WHERE channel_id=? AND retry_after<=? AND transcript_status NOT IN ('complete','fetching') ORDER BY retry_after LIMIT ?",[channel['channel_id'],now,cap]).fetchall()
            videos.extend(row[0] for row in rows)
        channels=[row[0] for row in db.execute("SELECT channel_id FROM youtube_channels WHERE enabled AND retry_after<=?",[now]).fetchall()]
        # Explicit Add/Retry requests survive a dead owner as a durable queue.
        backlog=[]
        for row in db.execute("SELECT run_id FROM runs WHERE source='youtube' AND (status IN ('failed','partial') OR (status='interrupted' AND stop_reason='system_restart')) ORDER BY started_at").fetchall():
            old=repository.get_run(db,row[0]);coverage=old.get('coverage') or {}
            queue=coverage.get('youtube_channels') or {}
            retry=coverage.get('youtube_retry_pending') or {}
            if queue.get('forwarded_to'):
                continue
            requested=[cid for cid in queue.get('requested',[]) if cid not in queue.get('processed',[])]+retry.get('channel_ids',[])
            eligible=[cid for cid in requested if (repository.get_channel(db,cid) or {}).get('enabled')]
            if eligible:
                backlog.append((old,eligible));channels.extend(eligible)
        if not videos and not channels:
            return None
        channels=list(dict.fromkeys(channels))
        selected=list(dict.fromkeys(channels+[repository.get_video(db,vid)['channel_id'] for vid in videos]))
        request=scheduler.execute_manual_run(db,config,'youtube')
        run_id=request['run_id']
        repository.update_run_status(db,run_id,'running',coverage={'launch_origin':'automatic_retry','youtube_retry':{'video_ids':videos,'channel_ids':channels},'youtube_channels':{'requested':selected,'processed':[]}})
        for old,_ in backlog:
            coverage=dict(old.get('coverage') or {});queue=dict(coverage.get('youtube_channels') or {})
            queue['forwarded_to']=run_id;coverage['youtube_channels']=queue
            repository.update_run_status(db,old['run_id'],old['status'],coverage=coverage)

        for vid in videos:
            # Keep the due timestamp through the claim. On restart, pending work
            # resumes this attempt without consuming another retry allowance.
            db.execute("UPDATE videos SET retry_attempts=COALESCE(retry_attempts,0)+CASE WHEN transcript_status='pending' THEN 0 ELSE 1 END,transcript_status='pending' WHERE video_id=?",[vid])
        for cid in channels:
            db.execute("UPDATE youtube_channels SET retry_attempts=COALESCE(retry_attempts,0)+1 WHERE channel_id=?",[cid])
    try:
        scheduler.complete_youtube_run(db,run_id,pipeline,channel_ids=selected,video_ids=videos if not channels else None, should_stop=should_stop)
    except scheduler.RunShutdown:
        return run_id
    except Exception as exc:
        with db.transaction():
            run=repository.get_run(db,run_id) or {}
            if run.get('status')=='running':
                repository.append_run_error(db,run_id,{'source':'youtube','code':'RETRY_FAILED','message':str(exc),'resolved':False})
                repository.update_run_status(db,run_id,'failed',finished_at=now)
    return run_id


def requeue_manual(db, item_url=None):
    """Resolve public URL aliases to a stored identity; preserve full parents."""
    from urllib.parse import urlparse,parse_qs
    if item_url:
        parsed=urlparse(item_url)
        vid=(parse_qs(parsed.query).get('v') or [None])[0]
        if parsed.hostname=='youtu.be':
            vid=parsed.path.strip('/').split('/')[0]
        elif parsed.hostname in ('youtube.com','www.youtube.com','m.youtube.com') and parsed.path.startswith(('/shorts/','/live/')):
            vid=parsed.path.split('/')[2]
        if parsed.scheme!='https' or parsed.hostname not in ('youtube.com','www.youtube.com','m.youtube.com','youtu.be'):
            raise ValueError('Retry needs a stored YouTube video URL.')
        video=repository.get_video(db,vid) if vid else repository.get_video_by_url(db,item_url)
        if not video or not (repository.get_channel(db,video['channel_id']) or {}).get('enabled'):
            raise ValueError('Retry video is not in an enabled tracked channel.')
        if video['transcript_status']=='complete':
            return [],[]
        db.execute("UPDATE videos SET transcript_status=CASE WHEN transcript_status='fetching' THEN 'fetching' ELSE 'pending' END,transcript_error=NULL,retry_attempts=0,retry_after=NULL WHERE video_id=?",[video['video_id']])
        return [video['video_id']],[video['channel_id']]
    db.execute("UPDATE videos SET transcript_status='pending',transcript_error=NULL,retry_attempts=0,retry_after=NULL WHERE transcript_status NOT IN ('complete','fetching') AND channel_id IN (SELECT channel_id FROM youtube_channels WHERE enabled)")
    db.execute('UPDATE youtube_channels SET retry_attempts=0,retry_after=NULL WHERE enabled')
    return None,[channel['channel_id'] for channel in repository.list_channels(db,enabled_only=True)]
