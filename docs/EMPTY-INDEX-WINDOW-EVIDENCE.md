# Empty-index window during a backup — measured evidence

**Date:** 2026-11-18, 13:59:39–14:06:35 local
**Subject:** `VectorIndex.snapshot()` returns zero chunks whenever it cannot take `HEAVY_WORK`
**Method:** `tools/empty_index_window_check.py` (reproducible; refuses to run against production)
**Data:** a 591 MB copy of the verified backup `backup_20261118_152136_394847.duckdb`

## The defect

```python
if not HEAVY_WORK.acquire(timeout=HEAVY_WAIT_SECONDS):
    return self._snap if self._snap is not None else Snapshot({})
```

On a cold index — a Core that has just restarted — `self._snap` is `None`, so this branch
returns an **empty snapshot**. No exception, no warning, no degraded-mode flag. Every search
that arrives during a backup answers from nothing, and the caller cannot tell the difference
between "the archive has nothing about this" and "the index refused to build".

## The measurement

A real `DatabaseOwner.backup()` was started in a thread on the copy and `HEAVY_WORK` was
confirmed held before either measurement was taken.

| | Measurement | Result |
|---|---|---|
| **A** | Cold `snapshot()` inside the window, 5 s wait | **0 chunks, empty=True** |
| **B** | Same build with the lock bypassed, same window | **2,089 sources in 17.0 s** — tweets 1,211, articles 27, transcripts 840, ai_transcripts 11 |
| **C** | The backup itself | completed after **414.2 s**, verified: 8 tables, 1,230 tweets |

## What the numbers settle

1. **The window is ~7 minutes wide, not seconds.** 414.2 s of `HEAVY_WORK` per backup. That
   is the length of the blind period, and it opens after every restart because
   `backup_if_due` fires then.
2. **Building during a backup is safe and complete.** 17 s of CPU-bound work produced a full
   snapshot, the backup still completed, and the resulting file verified. Option 1's
   load-bearing assumption holds.
3. **The failure is one branch, not a resource limit.** The same process, the same
   connection, the same 256 MB budget built 2,089 sources while the copy ran. The lock's
   `return empty` is the only thing standing between a search and a correct answer.

## Consequence for the fix

- **Option 1** (build without the lock) is proven feasible: ship it.
- **Option 3** (serve the stale snapshot *and say so*) is still required, because a warm
  index that cannot rebuild must not silently serve week-old data as current.
- **Option 2** (narrow the queue worker's hold) shrinks the window but leaves the branch, so
  it is second, not first.

Decision belongs with the D-063 brainstorm (Littlebird: ship 1+3 together, before anything
else in the protected set; Claude endorsement pending).
