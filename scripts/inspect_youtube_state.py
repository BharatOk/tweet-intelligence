import sys
sys.path.insert(0, "backend")
import duckdb

con = duckdb.connect("data/tweet_intelligence.duckdb", read_only=True)
try:
    print("--- CHANNELS ---")
    channels = con.execute("SELECT channel_id, handle, name, enabled, status, last_checked_at FROM youtube_channels").fetchall()
    for c in channels:
        print(c)

    print("\n--- VIDEOS ---")
    videos = con.execute("SELECT video_id, channel_id, title, transcript_status, published_at FROM videos").fetchall()
    for v in videos:
        print(v)

    print("\n--- TRANSCRIPTS ---")
    transcripts = con.execute("SELECT video_id, language, source_cue_count, length(text), last_cue_end_ms, content_sha256 FROM transcripts").fetchall()
    for t in transcripts:
        print(t)
finally:
    con.close()
