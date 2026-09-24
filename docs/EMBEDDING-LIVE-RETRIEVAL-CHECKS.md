# Live Embedding Retrieval Checks

## Scope and result

This packet checks one actual stored YouTube transcript through the running core HTTP API. It does not establish that every stored item or every semantic query is correct. The result is **PARTIAL**: live query embedding and semantic ranking were exercised, while clean paraphrase-only relevance, negative controls, and X retrieval remain **NOTRUN**.

## Target item

- Video ID: `oYQQH4NtpCc`
- Stored transcript GET: `GET http://127.0.0.1:3010/v1/transcripts/oYQQH4NtpCc`
- Response: `ok=true`; one English, generated transcript track.
- Transcript content SHA-256: `565949e060ebc691e80088b3e438ff19cfa486c81c43d72e8bd79f962bab8df8`
- Stored model name: `all-MiniLM-L6-v2`
- The response exposed the full transcript, cue records, chunk spans, and embedding payload; this packet's retrieval check uses the stored item via search rather than treating payload presence as proof of model behavior.
- Transcript text includes the discussion that “Personalization almost never matters. It's a game of segmentation,” and that the offer/segment ordering matters. This supplies the relevance basis for the query below.

## Live retrieval observation

Request:

```text
GET /v1/search?query=How%20does%20choosing%20the%20right%20market%20segment%20and%20offer%20make%20one-to-one%20email%20personalization%20less%20important%3F&kind=videos&historical=true&limit=20
```

Exact query: `How does choosing the right market segment and offer make one-to-one email personalization less important?`

Observed response facts:

- `ok=true`, `degraded=false`, `total=49`.
- The first result was video ID `oYQQH4NtpCc`, titled `I Locked 3 GTM Experts In A Room Until They Agreed (5 Questions)`.
- Its `semantic_rank` was `1` and `keyword_rank` was `2`.
- Its returned matched span was: `unique opinions first, and then see what they reach as a consensus. I'm not going to have you guys sit here and watch the agents go back and forth, back and forth. We'll review the results for each question at the end. All right, let's find out what the word is on personalization`

Interpretation: The non-degraded live search returned a semantic rank for the target item, which demonstrates that the query-embedding/semantic scoring branch produced a candidate in this request. The item ranked first semantically and the returned span is in the relevant personalization discussion. However, the query shares terms such as `personalization`, `segment`, and `offer` with the transcript. Because the hybrid endpoint also returned a keyword rank, this is **not** an isolated semantic-quality test and cannot prove general retrieval quality.

## Lower-overlap paraphrase follow-up

Request:

```text
GET /v1/search?query=How%20can%20a%20sales%20team%20preserve%20its%20primary%20sender%20reputation%20as%20it%20increases%20outreach%20volume%3F&kind=videos&historical=true&limit=20
```

Exact query: `How can a sales team preserve its primary sender reputation as it increases outreach volume?`

Observed response facts:

- `ok=true`, `degraded=false`, `total=45`.
- The first fused result was again `oYQQH4NtpCc`, `I Locked 3 GTM Experts In A Room Until They Agreed (5 Questions)`.
- For that item, `semantic_rank=2` and `keyword_rank=5`; its matched span began: `care. What I will say from the go to market side, volume isn't the constraint. The list is the message.`
- Another item, `KsZo0G0Vx_U` (`Brutally Ranking 27 Outbound Offers`), had semantic rank 1. That result is also about outbound offers, so it is a plausible related competitor rather than a valid negative control.

Interpretation: This lower-overlap paraphrase retrieved the target first in fused order and second in semantic order. It is additional evidence that the live semantic branch can retrieve this relevant target beyond the earlier personalization wording. The exact word `volume` occurs in the matched target span, however, and hybrid keyword fusion was active; this still does not isolate semantic relevance or establish a general accuracy rate. The two observed search calls are one positive topic family, not independent broad coverage.

## Source-path corroboration

- `backend/tweet_intelligence/core.py:2388` exposes GET `/v1/search`; the endpoint passes the app's `embedding_engine` to `search.search_content`.
- `backend/tweet_intelligence/search.py:403` selects the default engine when none is injected.
- `backend/tweet_intelligence/search.py:213-219` encodes a query with `normalize_embeddings=True` and returns a float32 NumPy vector, unless the engine is degraded, has no model, or the query is empty.
- `backend/tweet_intelligence/search.py:668-694` calls `engine.embed_query(query)`, computes cosine similarities against stored 384-dimensional vectors, and assigns semantic ranks.
- The observed `semantic_rank=1` plus `degraded=false` is live evidence that a semantic candidate was produced; source inspection alone would not be runtime evidence.

## Bounded limitations and next checks

| Check | Status | Evidence / reason |
|---|---|---|
| Live YouTube query embedding and semantic candidate generation | **PASS, narrow** | The search response was `degraded=false`; target video `oYQQH4NtpCc` had `semantic_rank=1`. |
| Relevant YouTube retrieval on the first query | **PARTIAL** | Target ranked first semantically and its returned span is in the personalization discussion, but query/transcript lexical overlap and hybrid keyword fusion prevent isolating semantic quality. |
| Lower-overlap YouTube paraphrase retrieval | **PARTIAL** | Query returned target first fused, with semantic rank 2 and keyword rank 5; the matched span includes `volume`, so lexical overlap remains. |
| Paraphrase-only semantic query with negligible lexical overlap | **NOTRUN** | Two hybrid queries were issued; both retained lexical overlap, and the API does not expose a semantic-only mode in the inspected route. |
| Negative or dissimilar-query control | **NOTRUN** | No negative control was issued. |
| Per-vector dimension/norm correctness across all stored items | **NOTRUN** | One result's rank cannot validate every stored vector or detect all malformed vectors. |
| X item embedding/retrieval | **NOTRUN** | No X item was selected or queried in this bounded packet. |
| Embedding failure logging, empty/degraded model behavior, and search error propagation | **NOTRUN** | Not exercised by the successful request. |

No app defect was established in this packet, so no new `ObservedFailures.md` entry is warranted. A prior author-filtered probe used the channel UUID as `author` and returned zero items; source inspection shows author resolution compares input with stored handles, names, and aliases, so that probe is excluded from the retrieval verdict rather than recorded as an app failure.

## Semantic-only isolation gate

The follow-up source check found no supported semantic-only search mode or ranking-weight parameter. GET `/v1/search` declares only `query`, `kind`, `author`, `days`, `historical`, `limit`, and `offset` (`backend/tweet_intelligence/core.py:2389-2396`); its docstring describes hybrid retrieval. The called implementation always computes the semantic and keyword branches and fuses them with fixed `0.7` semantic and `0.3` keyword weights (`backend/tweet_intelligence/search.py:745-756`). Therefore no semantic-only query or negative-control request was sent, and no undocumented query parameter was tried. This isolation check remains **NOTRUN**. Core health for this follow-up was also not queried because the unsupported mode gate stopped the request sequence before any search call.
