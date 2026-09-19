import urllib.request
import re
import json

url = 'https://www.youtube.com/@hubermanlab/videos'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'})
with urllib.request.urlopen(req, timeout=10) as resp:
    html = resp.read().decode('utf-8', errors='replace')

# Look for ytInitialData
match = re.search(r'var ytInitialData\s*=\s*({.+?});</script>', html)
if not match:
    match = re.search(r'ytInitialData\s*=\s*({.+?});', html)

if match:
    data = json.loads(match.group(1))
    print("Found ytInitialData! Parsing videos...")
    
    # Extract videoRenderer items
    video_ids = re.findall(r'\"videoId\":\s*\"([a-zA-Z0-9_-]{11})\"', html)
    unique_vids = []
    for v in video_ids:
        if v not in unique_vids:
            unique_vids.append(v)
    print("Extracted unique video IDs:", unique_vids[:10])
else:
    print("ytInitialData not matched directly, extracting videoId patterns...")
    video_ids = list(set(re.findall(r'\"videoId\":\s*\"([a-zA-Z0-9_-]{11})\"', html)))
    print("Found video IDs:", video_ids[:10])
