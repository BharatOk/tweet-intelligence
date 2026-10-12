# Oversized X delivery

Normal `{run_id, records}` UTF8 bodies at most128KiB keep `/v1/x/batches`.
Larger envelopes use `/v1/x/content-chunks`, kind `batch`, item_key
`batch_<SHA256 of the exact serialized UTF8 envelope>`. Each64KiB byte piece is
base64 encoded; ordinal begins at0; only the last sends final=true/final_sha256.
The complete request remains below128KiB, including base64 and metadata.

Core keeps a separate `.batch.staged` file, deduplicates ordinals, verifies
contiguity and whole-byte SHA256, and validates the envelope's run identity.
It then invokes the existing atomic batch transaction and durable receipt.
Only that normal commit/replay receipt allows removal of staging and IDB.
Complete text, original metadata, thread relationships and embeddings travel
unchanged; no source fields are shortened. An interrupted retry restarts the
same byte envelope; duplicate chunks and unknown final acknowledgements are safe.

Verification: temporary-owner regression passes interrupted/out-of-order/
duplicate/missing ordinal, commit failure with rollback, complete Unicode
readback, and replay with stable counts. Five client tests pass, including
bounded wire requests and rejection propagation. Full production build passes.
Installed transport, deliberate interruption and native Retry remain NOTRUN.
This is an extension of the original per-item chunk contract, using its endpoint
to preserve an entire batch and the already established atomic receipt path.
