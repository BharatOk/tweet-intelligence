import duckdb

def main():
    con = duckdb.connect("data/tweet_intelligence.duckdb")
    con.execute("UPDATE articles SET url = 'https://x.com/i/article/' || article_id WHERE url = '' OR url IS NULL")
    res = con.execute("SELECT article_id, url FROM articles").fetchall()
    print("Articles in DuckDB:", res)
    con.close()

if __name__ == "__main__":
    main()
