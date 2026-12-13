"""Source-fenced indexing shared by Core maintenance and explicit offline repair."""
import json

from backend.tweet_intelligence import repository, search


def backfill_embeddings(db, engine=None):
    engine = engine if engine is not None else search.get_default_engine()
    model = getattr(engine, 'model_name', None)
    model = model if isinstance(model, str) else 'all-MiniLM-L6-v2'
    result = {'tweets_backfilled': 0, 'articles_backfilled': 0,
              'transcripts_backfilled': 0, 'empty_parents_cleared': 0, 'errors': []}
    plans = (
        ('tweets', ('tweet_id',), "COALESCE(NULLIF(clean_text, ''), raw_text, '')", "'[]'::JSON", 'tweet', 'Tweet'),
        ('articles', ('article_id',), "COALESCE(NULLIF(text, ''), raw_text, '')", "'[]'::JSON", 'article', 'Article'),
        ('transcripts', ('video_id', 'language', 'is_generated'), "COALESCE(text, '')", 'cues', 'video', 'Transcript'),
    )
    remaining = {}
    for table, key_columns, source_sql, cues_sql, error_kind, label in plans:
        needs_vectors = '(embeddings IS NULL OR array_length(embeddings)=0 OR model_name IS DISTINCT FROM ?)'
        # Empty parents have no source offsets. Clear the tuple, never invent metadata text.
        with db.transaction() as conn:
            count = conn.execute(f"SELECT count(*) FROM {table} WHERE trim({source_sql})='' AND array_length(embeddings)>0").fetchone()[0]
            conn.execute(f"UPDATE {table} SET embeddings=NULL, chunk_spans='[]'::JSON, model_name=NULL WHERE trim({source_sql})='' AND array_length(embeddings)>0")
            result['empty_parents_cleared'] += count
        keys = db.execute(f"SELECT {','.join(key_columns)} FROM {table} WHERE trim({source_sql})<>'' AND {needs_vectors}", [model]).fetchall()
        where_key = ' AND '.join(f'{key}=?' for key in key_columns)
        projection = f'SELECT {source_sql}, {cues_sql}, embeddings, model_name FROM {table} WHERE {where_key}'
        for key in keys:
            identity = '/'.join(str(part) for part in key)
            try:
                source = db.execute(projection, list(key)).fetchone()
                if source is None or not source[0].strip():
                    continue
                if source[2] and source[3] == model:
                    continue
                text, raw_cues = source[:2]
                cues = json.loads(raw_cues) if isinstance(raw_cues, str) else raw_cues
                vectors, spans, generated_model = search.generate_content_embeddings(
                    text, cues=cues if table == 'transcripts' else None, engine=engine)
                if not vectors or len(vectors) != len(spans):
                    raise ValueError('Embedding model produced no complete vector/span tuple; source text was preserved.')
                if generated_model != model:
                    raise ValueError('Embedding model identity changed; source text was preserved.')
                # Generation occurs outside the lock. Commit only to the exact retained source.
                with db.transaction() as conn:
                    conn.execute('BEGIN TRANSACTION')
                    try:
                        current = conn.execute(projection, list(key)).fetchone()
                        if current is None or current[:2] != source[:2]:
                            raise ValueError('Source changed during indexing; retry the retained current source.')
                        if current[2] and current[3] == model:
                            conn.execute('COMMIT')
                            continue
                        conn.execute(f'UPDATE {table} SET embeddings=?, chunk_spans=?::JSON, model_name=? WHERE {where_key}',
                                     [vectors, json.dumps(spans, ensure_ascii=False), model, *key])
                        pending_tracks = 0
                        if table == 'transcripts':
                            pending_tracks = conn.execute(
                                f"SELECT count(*) FROM transcripts WHERE video_id=? AND trim(text)<>'' AND {needs_vectors}",
                                [key[0], model],
                            ).fetchone()[0]
                        if not pending_tracks:
                            repository.resolve_matching_errors(db, item_id=key[0], error_code='EMBEDDING_FAILED', item_kind=error_kind)
                        conn.execute('COMMIT')
                    except Exception:
                        conn.execute('ROLLBACK')
                        raise
                result[f'{table}_backfilled'] += 1
            except Exception as exc:
                result['errors'].append(f'{label} {identity}: {exc}')
    with db.transaction() as conn:
        for table, _, source_sql, *_ in plans:
            remaining[table] = conn.execute(f"SELECT count(*) FROM {table} WHERE trim({source_sql})<>'' AND {needs_vectors}", [model]).fetchone()[0]
        plan_by_kind = {error_kind: (table, key_columns[0], source_sql) for table, key_columns, source_sql, _, error_kind, _ in plans}
        for err in repository.list_errors(conn):
            if not isinstance(err, dict) or err.get('resolved') or err.get('code') != 'EMBEDDING_FAILED':
                continue
            item_id = err.get('item_id')
            item_kind = err.get('item_kind') or ('video' if err.get('source') == 'youtube' else None)
            if not item_id or item_kind not in plan_by_kind:
                continue
            table, key_col, source_sql = plan_by_kind[item_kind]
            has_row = conn.execute(f"SELECT count(*) FROM {table} WHERE {key_col}=? AND trim({source_sql})<>''", [item_id]).fetchone()[0]
            missing = conn.execute(f"SELECT count(*) FROM {table} WHERE {key_col}=? AND trim({source_sql})<>'' AND {needs_vectors}", [item_id, model]).fetchone()[0]
            if has_row and not missing:
                repository.resolve_matching_errors(conn, item_id=item_id, error_code='EMBEDDING_FAILED', item_kind=item_kind)
    db.execute('CHECKPOINT')
    result['total_backfilled'] = sum(result[f'{table}_backfilled'] for table, *_ in plans)
    result['remaining'] = remaining
    return result
