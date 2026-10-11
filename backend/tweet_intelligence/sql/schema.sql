-- Design DDL only. Run against a new DuckDB database; no production migration is implied.
CREATE TABLE authors (
  author_id VARCHAR PRIMARY KEY, platform VARCHAR NOT NULL CHECK (platform IN ('x','youtube')),
  handle VARCHAR, name VARCHAR, aliases JSON NOT NULL DEFAULT '[]',
  first_seen_at TIMESTAMPTZ, last_seen_at TIMESTAMPTZ
);
CREATE TABLE tweets (
  tweet_id VARCHAR PRIMARY KEY, url VARCHAR NOT NULL UNIQUE, author_id VARCHAR,
  author_handle VARCHAR, author_name VARCHAR, raw_text VARCHAR NOT NULL, clean_text VARCHAR NOT NULL, posted_at TIMESTAMPTZ,
  collected_at TIMESTAMPTZ NOT NULL, likes BIGINT, replies BIGINT, reposts BIGINT,
  show_more_clicked BOOLEAN NOT NULL DEFAULT FALSE, detail_checked_at TIMESTAMPTZ,
  thread_id VARCHAR, is_thread_root BOOLEAN NOT NULL DEFAULT FALSE,
  reply_to_tweet_id VARCHAR, quote_tweet_id VARCHAR, conversation_id VARCHAR,
  hashtags JSON NOT NULL DEFAULT '[]', links JSON NOT NULL DEFAULT '[]', media JSON NOT NULL DEFAULT '[]',
  article_links JSON NOT NULL DEFAULT '[]', observed_occurrences JSON NOT NULL DEFAULT '[]',
  content_state VARCHAR NOT NULL CHECK (content_state IN ('preview','partial','complete','unavailable','failed')),
  content_error VARCHAR, embeddings FLOAT[384][], chunk_spans JSON NOT NULL DEFAULT '[]', model_name VARCHAR
);
CREATE TABLE threads (
  thread_id VARCHAR PRIMARY KEY, root_tweet_id VARCHAR NOT NULL, tweet_ids JSON NOT NULL DEFAULT '[]',
  members JSON NOT NULL DEFAULT '[]',
  coverage_state VARCHAR NOT NULL CHECK (coverage_state IN ('unknown','partial','complete')),
  coverage JSON NOT NULL DEFAULT '{}', updated_at TIMESTAMPTZ NOT NULL
);
CREATE TABLE articles (
  article_id VARCHAR PRIMARY KEY, url VARCHAR NOT NULL UNIQUE, linked_tweet_id VARCHAR, author_id VARCHAR,
  title VARCHAR, author_handle VARCHAR, author_name VARCHAR, raw_text VARCHAR NOT NULL, text VARCHAR NOT NULL, blocks JSON NOT NULL DEFAULT '[]', preview_text VARCHAR,
  published_at TIMESTAMPTZ, collected_at TIMESTAMPTZ NOT NULL, full_body_checked_at TIMESTAMPTZ,
  content_state VARCHAR NOT NULL CHECK (content_state IN ('preview','partial','complete','unavailable','failed')),
  content_error VARCHAR, embeddings FLOAT[384][], chunk_spans JSON NOT NULL DEFAULT '[]', model_name VARCHAR
);
CREATE TABLE youtube_channels (
  channel_id VARCHAR PRIMARY KEY, author_id VARCHAR, handle VARCHAR, name VARCHAR NOT NULL, rss_url VARCHAR NOT NULL,
  enabled BOOLEAN NOT NULL DEFAULT TRUE, preferred_languages JSON NOT NULL DEFAULT '["en"]',
  include_shorts BOOLEAN NOT NULL DEFAULT TRUE, include_live BOOLEAN NOT NULL DEFAULT TRUE,
  include_archived_live BOOLEAN NOT NULL DEFAULT TRUE,
  status VARCHAR NOT NULL DEFAULT 'idle' CHECK (status IN ('idle','running','partial','failed','needs_user','paused')),
  retry_attempts INTEGER NOT NULL DEFAULT 0, retry_after TIMESTAMPTZ,
  rss_etag VARCHAR, rss_last_modified VARCHAR,
  last_attempt_at TIMESTAMPTZ, last_full_success_at TIMESTAMPTZ, last_checked_at TIMESTAMPTZ, last_error VARCHAR
);
CREATE TABLE videos (
  video_id VARCHAR PRIMARY KEY, channel_id VARCHAR NOT NULL, url VARCHAR NOT NULL UNIQUE, title VARCHAR NOT NULL,
  description VARCHAR, duration_ms BIGINT, published_at TIMESTAMPTZ, discovered_at TIMESTAMPTZ NOT NULL,
  content_kind VARCHAR, retry_attempts INTEGER NOT NULL DEFAULT 0, retry_after TIMESTAMPTZ,
  transcript_status VARCHAR NOT NULL DEFAULT 'pending' CHECK (transcript_status IN
    ('pending','fetching','complete','partial','no_captions','no_matching_language','captions_disabled','blocked','unavailable','timeout','failed')),
  transcript_error VARCHAR, last_attempt_at TIMESTAMPTZ, last_complete_at TIMESTAMPTZ
);
CREATE TABLE transcripts (
  video_id VARCHAR NOT NULL, language VARCHAR NOT NULL, is_generated BOOLEAN NOT NULL, content_sha256 VARCHAR NOT NULL,
  text VARCHAR NOT NULL, cues JSON NOT NULL, raw_cues JSON NOT NULL, fetched_at TIMESTAMPTZ NOT NULL, source_cue_count INTEGER, last_cue_end_ms BIGINT,
  content_state VARCHAR NOT NULL CHECK (content_state IN ('partial','complete','unavailable','failed')),
  completion_error VARCHAR, embeddings FLOAT[384][], chunk_spans JSON NOT NULL DEFAULT '[]', model_name VARCHAR,
  PRIMARY KEY (video_id, language, is_generated)
);
CREATE TABLE runs (
  run_id VARCHAR PRIMARY KEY, source VARCHAR NOT NULL CHECK (source IN ('x','youtube','all')),
  trigger VARCHAR NOT NULL CHECK (trigger IN ('scheduled','manual','resume')), relevant_date DATE,
  status VARCHAR NOT NULL CHECK (status IN ('running','success','partial','failed','interrupted','paused','needs_user')),
  started_at TIMESTAMPTZ NOT NULL, finished_at TIMESTAMPTZ, coverage JSON NOT NULL DEFAULT '{}',
  errors JSON NOT NULL DEFAULT '[]', counts JSON NOT NULL DEFAULT '{}', stop_reason VARCHAR, retry_after TIMESTAMPTZ
);
