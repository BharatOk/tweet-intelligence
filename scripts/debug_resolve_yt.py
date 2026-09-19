import urllib.request
import re

url = 'https://www.youtube.com/@hubermanlab'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'})
try:
    with urllib.request.urlopen(req, timeout=10) as resp:
        html = resp.read().decode('utf-8', errors='replace')
    print("HTML length:", len(html))
    
    # Check channel IDs found
    matches = re.findall(r'(UC[\w-]{22})', html)
    print("Found UC IDs:", set(matches[:10]))
    
    from backend.tweet_intelligence.channels import _parse_html_metadata
    meta = _parse_html_metadata(html)
    print("Parsed meta:", meta)
    
    if meta.get("channel_id"):
        rss_url = f"https://www.youtube.com/feeds/videos.xml?channel_id={meta['channel_id']}"
        print("Testing RSS URL:", rss_url)
        rss_req = urllib.request.Request(rss_url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(rss_req, timeout=10) as r_resp:
            print("RSS Status:", r_resp.status, "Length:", len(r_resp.read()))
except Exception as e:
    print("Error:", e)
