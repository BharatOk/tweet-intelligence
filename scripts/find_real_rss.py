import urllib.request
import re

url = 'https://www.youtube.com/@hubermanlab'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'})
with urllib.request.urlopen(req, timeout=10) as resp:
    html = resp.read().decode('utf-8', errors='replace')

rss_links = re.findall(r'href=["\'](https://www\.youtube\.com/feeds/videos\.xml[^"\']+)["\']', html)
print("RSS Links in HTML:", rss_links)

external_ids = re.findall(r'["\']externalId["\']:\s*["\']([^"\']+)["\']', html)
print("External IDs:", set(external_ids))

channel_ids = re.findall(r'["\']channelId["\']:\s*["\']([^"\']+)["\']', html)
print("Channel IDs:", set(channel_ids))
