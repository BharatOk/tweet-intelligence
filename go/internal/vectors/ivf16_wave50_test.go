package vectors

import (
	"encoding/binary"
	"encoding/json"
	"math"
	"os"
	"path/filepath"
	"testing"
)

func TestWave50IVF16BoundedPruneAndCloseSafety(t *testing.T) {
	dir := t.TempDir()
	ivfPath := filepath.Join(dir, "vectors.ivf16")
	metaPath := filepath.Join(dir, "vectors.meta")

	const nvec = 320
	authorsBytes, _ := json.Marshal([]string{"", "auth_a"})
	mf, err := os.Create(metaPath)
	if err != nil {
		t.Fatal(err)
	}
	hdrMeta := make([]byte, 16)
	copy(hdrMeta[:4], "VMT1")
	binary.LittleEndian.PutUint32(hdrMeta[4:8], nvec)
	binary.LittleEndian.PutUint32(hdrMeta[8:12], 2)
	binary.LittleEndian.PutUint32(hdrMeta[12:16], uint32(len(authorsBytes)))
	_, _ = mf.Write(hdrMeta)
	_, _ = mf.Write(authorsBytes)
	recs := make([]byte, nvec*16)
	for i := 0; i < nvec; i++ {
		off := i * 16
		recs[off] = KindTweet
		recs[off+1] = FlagUsable | FlagHasVec
		binary.LittleEndian.PutUint16(recs[off+2:off+4], 1)
		binary.LittleEndian.PutUint64(recs[off+8:off+16], uint64(1000+i))
	}
	_, _ = mf.Write(recs)
	_ = mf.Close()

	vf, err := os.Create(ivfPath)
	if err != nil {
		t.Fatal(err)
	}
	vhdr := make([]byte, 20)
	copy(vhdr[:4], "IV16")
	binary.LittleEndian.PutUint32(vhdr[4:8], nvec)
	binary.LittleEndian.PutUint32(vhdr[8:12], 1)
	binary.LittleEndian.PutUint32(vhdr[12:16], Dim)
	_, _ = vf.Write(vhdr)
	cent := make([]byte, Dim*4)
	binary.LittleEndian.PutUint32(cent[0:4], math.Float32bits(1.0))
	_, _ = vf.Write(cent)
	segStart := uint64(20 + Dim*4 + 16)
	segLen := uint64(nvec * (4 + Dim*2))
	offs := make([]byte, 16)
	binary.LittleEndian.PutUint64(offs[0:8], segStart)
	binary.LittleEndian.PutUint64(offs[8:16], segStart+segLen)
	_, _ = vf.Write(offs)
	ids := make([]byte, nvec*4)
	vecs := make([]byte, nvec*Dim*2)
	for i := 0; i < nvec; i++ {
		binary.LittleEndian.PutUint32(ids[i*4:i*4+4], uint32(i))
		// Higher GID has slightly higher cosine similarity along dim 0.
		v0 := float32(0.5 + 0.5*float64(i)/float64(nvec))
		v1 := float32(math.Sqrt(math.Max(0, 1.0-float64(v0*v0))))
		binary.LittleEndian.PutUint16(vecs[i*Dim*2:i*Dim*2+2], float32ToHalf(v0))
		binary.LittleEndian.PutUint16(vecs[i*Dim*2+2:i*Dim*2+4], float32ToHalf(v1))
	}
	_, _ = vf.Write(ids)
	_, _ = vf.Write(vecs)
	_ = vf.Close()

	iv, err := OpenIVF16(ivfPath, metaPath)
	if err != nil {
		t.Fatal(err)
	}

	q := make([]float32, Dim)
	q[0] = 1.0
	hits, _, hasBest, err := iv.Search(q, Filter{MinDateTS: UnknownDate, NProbe: 1, MinFloor: 0.1}, 5, false)
	if err != nil || !hasBest || len(hits) != 5 {
		t.Fatalf("bounded search failed: hits=%d hasBest=%v err=%v", len(hits), hasBest, err)
	}
	if hits[0].GID != nvec-1 {
		t.Fatalf("top hit GID = %d, want %d", hits[0].GID, nvec-1)
	}

	// Close() must safely clear handle so subsequent Search returns nil without panicking.
	if err := iv.Close(); err != nil {
		t.Fatal(err)
	}
	hitsAfter, _, _, err := iv.Search(q, Filter{MinDateTS: UnknownDate, NProbe: 1, MinFloor: 0.1}, 5, false)
	if err != nil || len(hitsAfter) != 0 {
		t.Fatalf("search after Close() = (%v, %v), want empty/nil", hitsAfter, err)
	}
}
