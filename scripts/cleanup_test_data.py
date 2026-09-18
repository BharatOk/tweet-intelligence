#!/usr/bin/env python3
"""
Cleanup script to remove test/synthetic tweets, authors, threads, and articles
associated with @indexsy and @jameshamel777.
"""

import duckdb
from pathlib import Path

DB_PATH = Path("data/tweet_intelligence.duckdb")

def cleanup():
    if not DB_PATH.exists():
        print("Database does not exist.")
        return

    con = duckdb.connect(str(DB_PATH))
    try:
        # Check current counts
        print("Pre-cleanup counts:")
        for tbl in ["tweets", "authors", "threads", "articles"]:
            cnt = con.execute(f"SELECT count(*) FROM {tbl}").fetchone()[0]
            print(f"  {tbl}: {cnt}")

        # Delete from tweets
        res = con.execute("""
            DELETE FROM tweets 
            WHERE author_handle ILIKE '%indexsy%' 
               OR author_handle ILIKE '%jameshamel%'
               OR tweet_id IN ('2100782266347835451', '2100936620283244595')
               OR thread_id = 'thread_2100782266347835451'
        """).fetchall()
        print(f"Deleted matching tweets.")

        # Delete from threads
        con.execute("""
            DELETE FROM threads 
            WHERE thread_id = 'thread_2100782266347835451'
               OR root_tweet_id = '2100782266347835451'
        """)
        print(f"Deleted matching threads.")

        # Delete from articles
        con.execute("""
            DELETE FROM articles 
            WHERE article_id = 'art_2100782266347835451'
               OR source_url ILIKE '%indexsy%'
        """)
        print(f"Deleted matching articles.")

        # Delete from authors
        con.execute("""
            DELETE FROM authors 
            WHERE handle ILIKE '%indexsy%' 
               OR handle ILIKE '%jameshamel%'
               OR author_id IN ('author_indexsy', 'author_jameshamel777')
        """)
        print(f"Deleted matching authors.")

        # Also cleanup staging files
        staging_dir = Path("data/staging")
        if staging_dir.exists():
            for f in staging_dir.glob("*indexsy*"):
                f.unlink()
            for f in staging_dir.glob("*2100782266347835451*"):
                f.unlink()

        print("\nPost-cleanup counts:")
        for tbl in ["tweets", "authors", "threads", "articles"]:
            cnt = con.execute(f"SELECT count(*) FROM {tbl}").fetchone()[0]
            print(f"  {tbl}: {cnt}")

    finally:
        con.close()

if __name__ == "__main__":
    cleanup()
