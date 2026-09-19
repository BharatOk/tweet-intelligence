import sys
sys.path.insert(0, ".")
from backend.tweet_intelligence.youtube_worker import fetch_video_transcript
import json

test_vids = ['VjaPWC4VPPU', '1_iNTFSw4Nc', 'bv56Cuq-fyY']
for vid in test_vids:
    print(f"\nFetching transcript for {vid}...")
    res = fetch_video_transcript(vid, languages=['en'], timeout=30)
    print(f"Status: {res.get('status')}")
    if res.get('status') == 'complete':
        print(f"Cues: {res.get('source_cue_count')}, Length: {len(res.get('text', ''))}")
        print(f"Sample: {res.get('text', '')[:120]}...")
    else:
        print(f"Error: {res.get('error')}")
