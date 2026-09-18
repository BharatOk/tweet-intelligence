"""
scripts/spike_packet0.py
Packet 0 verification spike for Tweet Intelligence.
- Checks youtube-transcript-api version == 1.2.4
- Loads all-MiniLM-L6-v2 on CPU
- Encodes sample text and verifies 384 dimensions and normalization (norm close to 1.0)
- Measures encoding latency for 10 samples and memory usage (tracemalloc)
- Confirms DuckDB in-memory database query execution
"""
import sys
import time
import tracemalloc
import importlib.metadata
import numpy as np
import duckdb
import youtube_transcript_api
from sentence_transformers import SentenceTransformer

def verify_youtube_transcript_api():
    pkg_version = importlib.metadata.version("youtube-transcript-api")
    if not hasattr(youtube_transcript_api, "__version__"):
        youtube_transcript_api.__version__ = pkg_version
    
    print(f"[CHECK 1] youtube-transcript-api package version: {pkg_version}")
    print(f"[CHECK 1] youtube_transcript_api.__version__: {youtube_transcript_api.__version__}")
    assert youtube_transcript_api.__version__ == "1.2.4", f"Expected 1.2.4, got {youtube_transcript_api.__version__}"
    print("  -> PASSED: youtube_transcript_api.__version__ == '1.2.4'")

def verify_duckdb():
    print("[CHECK 2] DuckDB in-memory query execution:")
    con = duckdb.connect(database=":memory:")
    res = con.execute("SELECT 42 AS test_col, 'duckdb_ok' AS status").fetchall()
    print(f"  Query result: {res}")
    assert res == [(42, 'duckdb_ok')], f"Unexpected DuckDB result: {res}"
    con.close()
    print("  -> PASSED: DuckDB in-memory database works")

def verify_sentence_transformers():
    print("[CHECK 3] Sentence Transformers (all-MiniLM-L6-v2 on CPU):")
    tracemalloc.start()
    t0_load = time.perf_counter()
    model = SentenceTransformer("all-MiniLM-L6-v2", device="cpu")
    t_load = time.perf_counter() - t0_load
    print(f"  Model loaded on CPU in {t_load:.2f}s")
    
    sample_text = "Tweet intelligence local retrieval test"
    vec = model.encode(sample_text, normalize_embeddings=True)
    
    dim = len(vec)
    norm = float(np.linalg.norm(vec))
    print(f"  Sample text: '{sample_text}'")
    print(f"  Vector dimension: {dim}")
    print(f"  Vector L2 norm: {norm:.6f}")
    assert dim == 384, f"Expected 384 dimensions, got {dim}"
    assert np.isclose(norm, 1.0, atol=1e-3), f"Vector is not normalized: norm={norm}"
    print("  -> PASSED: Vector dimension is 384 and normalized close to 1.0")
    
    print("[CHECK 4] Latency for 10 samples and memory usage:")
    samples = [
        f"Tweet intelligence sample text {i}: testing local CPU embedding latency and memory bounds."
        for i in range(10)
    ]
    
    latencies = []
    for i, s in enumerate(samples):
        t0 = time.perf_counter()
        _ = model.encode(s, normalize_embeddings=True)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        latencies.append(dt_ms)
        print(f"    Sample {i+1}/10: {dt_ms:.2f} ms")
    
    avg_latency = sum(latencies) / len(latencies)
    min_latency = min(latencies)
    max_latency = max(latencies)
    
    current_mem, peak_mem = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    
    current_mb = current_mem / (1024 * 1024)
    peak_mb = peak_mem / (1024 * 1024)
    
    print(f"  Average Latency: {avg_latency:.2f} ms per sample")
    print(f"  Min / Max Latency: {min_latency:.2f} ms / {max_latency:.2f} ms")
    print(f"  Tracemalloc Current Memory: {current_mb:.2f} MB")
    print(f"  Tracemalloc Peak Memory: {peak_mb:.2f} MB")
    print("  -> PASSED: Latency and memory measured successfully")

def main():
    print("=" * 60)
    print("Packet 0 Verification Spike: Environment & Model Compatibility")
    print("=" * 60)
    verify_youtube_transcript_api()
    verify_duckdb()
    verify_sentence_transformers()
    print("=" * 60)
    print("ALL PACKET 0 SPIKE CHECKS COMPLETED SUCCESSFULLY!")
    print("=" * 60)

if __name__ == "__main__":
    main()
