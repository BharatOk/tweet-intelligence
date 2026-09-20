import urllib.request
import json
import hashlib

# Query all videos/transcripts from the running Core daemon
req = urllib.request.Request("http://127.0.0.1:3010/v1/search?kind=youtube&limit=50")
resp = urllib.request.urlopen(req)
data = json.loads(resp.read().decode("utf-8"))

items = data["data"]["items"]
print(f"Total YouTube items retrieved: {len(items)}\n")

durations = []

for item in items:
    vid = item["id"]
    title = item.get("title", "")
    author = item.get("author", "")
    
    # Query full transcript endpoint
    t_req = urllib.request.Request(f"http://127.0.0.1:3010/v1/transcripts/{vid}")
    try:
        t_resp = urllib.request.urlopen(t_req)
        t_data = json.loads(t_resp.read().decode("utf-8"))["data"]
        # If list of tracks returned
        if isinstance(t_data, list) and t_data:
            track = t_data[0]
        elif isinstance(t_data, dict):
            track = t_data
        else:
            continue
            
        cue_count = track.get("source_cue_count", len(track.get("cues", [])))
        last_cue_end_ms = track.get("last_cue_end_ms", 0)
        duration_min = last_cue_end_ms / (1000 * 60)
        stored_sha = track.get("content_sha256", "")
        text = track.get("text", "")
        computed_sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
        sha_valid = (stored_sha == computed_sha)
        
        cues = track.get("cues", [])
        cues_valid = True
        if cues:
            first_cue = cues[0]
            if not ("start_ms" in first_cue and "duration_ms" in first_cue and "text" in first_cue):
                cues_valid = False
                
        durations.append({
            "video_id": vid,
            "title": title,
            "author": author,
            "duration_min": round(duration_min, 2),
            "cue_count": cue_count,
            "text_length": len(text),
            "sha_valid": sha_valid,
            "cues_valid": cues_valid,
            "stored_sha": stored_sha[:12] + "...",
        })
    except Exception as e:
        print(f"Error fetching transcript for {vid}: {e}")

# Sort by duration
durations.sort(key=lambda x: x["duration_min"])

print(f"{'Video ID':<13} | {'Duration (min)':<14} | {'Cues':<6} | {'Text Len':<9} | {'SHA Valid':<9} | {'Cues Valid':<10} | {'Title'}")
print("-" * 100)
for d in durations:
    print(f"{d['video_id']:<13} | {d['duration_min']:<14} | {d['cue_count']:<6} | {d['text_length']:<9} | {str(d['sha_valid']):<9} | {str(d['cues_valid']):<10} | {d['title'][:40]}")
