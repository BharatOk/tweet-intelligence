import duckdb
import json

def main():
    con = duckdb.connect("data/tweet_intelligence.duckdb", read_only=True)
    tweets = con.execute("""
        SELECT tweet_id, author_id, author_handle, author_name, clean_text, timestamp, url
        FROM tweets
        ORDER BY timestamp DESC
    """).fetchall()
    
    print(f"Total Ingested Tweets: {len(tweets)}")
    for t in tweets:
        print("------------------------------------------------------------------")
        print(f"Tweet ID: {t[0]}")
        print(f"Author: {t[3]} ({t[2]}) [ID: {t[1]}]")
        print(f"URL: {t[6]}")
        print(f"Time: {t[5]}")
        print(f"Text: {t[4][:140]}...")

    authors = con.execute("SELECT author_id, handle, name FROM authors").fetchall()
    print("\nAuthors Table:")
    for a in authors:
        print(f"  - {a[0]}: {a[2]} ({a[1]})")

if __name__ == "__main__":
    main()
