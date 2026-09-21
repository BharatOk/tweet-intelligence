import sys
import json
import urllib.request
sys.stdout.reconfigure(encoding='utf-8')

def main():
    print("=== CROSS-VERIFYING EXTENSION METRICS AGAINST DUCKDB & CORE ===")
    
    # Try direct DuckDB query if not locked
    db_direct = {}
    try:
        import duckdb
        conn = duckdb.connect('data/tweet_intelligence.duckdb', read_only=True)
        db_direct['tweets_count'] = conn.execute("SELECT count(*) FROM tweets").fetchone()[0]
        db_direct['articles_count'] = conn.execute("SELECT count(*) FROM articles").fetchone()[0]
        db_direct['youtube_videos_count'] = conn.execute("SELECT count(*) FROM youtube_videos").fetchone()[0]
        db_direct['youtube_transcripts_count'] = conn.execute("SELECT count(*) FROM youtube_transcripts").fetchone()[0]
        db_direct['channels'] = [
            {'channel_id': r[0], 'title': r[1], 'handle': r[2], 'enabled': bool(r[3])}
            for r in conn.execute("SELECT channel_id, title, handle, enabled FROM youtube_channels").fetchall()
        ]
        db_direct['videos_per_channel'] = [
            {'channel_id': r[0], 'count': r[1]}
            for r in conn.execute("SELECT channel_id, count(*) FROM youtube_videos GROUP BY channel_id").fetchall()
        ]
        conn.close()
        print("Direct DuckDB Connection: SUCCESS")
    except Exception as e:
        print(f"Direct DuckDB Connection: {e} (using Core API as authoritative proxy)")

    # Query Core API for authoritative live view
    status_req = urllib.request.urlopen('http://127.0.0.1:3010/v1/status')
    status_data = json.loads(status_req.read().decode('utf-8'))
    
    channels_req = urllib.request.urlopen('http://127.0.0.1:3010/v1/channels')
    channels_data = json.loads(channels_req.read().decode('utf-8'))
    
    search_all_req = urllib.request.Request(
        'http://127.0.0.1:3010/v1/search',
        data=json.dumps({'kind': 'all', 'limit': 100}).encode('utf-8'),
        headers={'Content-Type': 'application/json'},
        method='POST'
    )
    search_all_res = json.loads(urllib.request.urlopen(search_all_req).read().decode('utf-8'))
    
    search_tweets_req = urllib.request.Request(
        'http://127.0.0.1:3010/v1/search',
        data=json.dumps({'kind': 'tweet', 'limit': 100}).encode('utf-8'),
        headers={'Content-Type': 'application/json'},
        method='POST'
    )
    search_tweets_res = json.loads(urllib.request.urlopen(search_tweets_req).read().decode('utf-8'))

    search_videos_req = urllib.request.Request(
        'http://127.0.0.1:3010/v1/search',
        data=json.dumps({'kind': 'video', 'limit': 100}).encode('utf-8'),
        headers={'Content-Type': 'application/json'},
        method='POST'
    )
    search_videos_res = json.loads(urllib.request.urlopen(search_videos_req).read().decode('utf-8'))

    cross_verification = {
        'direct_duckdb': db_direct,
        'core_status': {
            'db_status': status_data.get('data', {}).get('db', {}).get('status'),
            'new_saved_counter': status_data.get('data', {}).get('counters', {}).get('new_saved'),
            'x_items_count': status_data.get('data', {}).get('sources', {}).get('x', {}).get('items_count'),
            'youtube_items_count': status_data.get('data', {}).get('sources', {}).get('youtube', {}).get('items_count'),
            'schedule_next_due': status_data.get('data', {}).get('schedule', {}).get('next_due_time'),
            'account_is_matched': status_data.get('data', {}).get('accounts', {}).get('is_matched'),
        },
        'channels_api': channels_data.get('data', []),
        'search_counts': {
            'all_total': search_all_res.get('data', {}).get('total', len(search_all_res.get('data', {}).get('items', []))),
            'tweets_total': search_tweets_res.get('data', {}).get('total', len(search_tweets_res.get('data', {}).get('items', []))),
            'videos_total': search_videos_res.get('data', {}).get('total', len(search_videos_res.get('data', {}).get('items', [])))
        }
    }

    print("Cross Verification Data:\n", json.dumps(cross_verification, indent=2))
    with open('duckdb_cross_verification.json', 'w', encoding='utf-8') as f:
        json.dump(cross_verification, f, indent=2)

if __name__ == '__main__':
    main()
