package vectors

import (
	"encoding/binary"
	"encoding/json"
	"math"
	"os"
	"path/filepath"
	"testing"
)

func float32ToHalf(f float32) uint16 {
	bits := math.Float32bits(f)
	sign := uint16((bits >> 16) & 0x8000)
	exp := int((bits>>23)&0xff) - 127 + 15
	frac := (bits >> 13) & 0x3ff
	if exp <= 0 {
		return sign
	}
	if exp >= 31 {
		return sign | 0x7c00
	}
	return sign | uint16(exp<<10) | uint16(frac)
}

func TestIVF16RoundTripAndFilter(t *testing.T) {
	dir := t.TempDir()
	ivfPath := filepath.Join(dir, "vectors.ivf16")
	metaPath := filepath.Join(dir, "vectors.meta")

	authorsBytes, _ := json.Marshal([]string{"", "auth_a", "auth_b"})
	mf, err := os.Create(metaPath)
	if err != nil {
		t.Fatal(err)
	}
	hdrMeta := make([]byte, 16)
	copy(hdrMeta[:4], "VMT1")
	binary.LittleEndian.PutUint32(hdrMeta[4:8], 2)
	binary.LittleEndian.PutUint32(hdrMeta[8:12], 3)
	binary.LittleEndian.PutUint32(hdrMeta[12:16], uint32(len(authorsBytes)))
	_, _ = mf.Write(hdrMeta)
	_, _ = mf.Write(authorsBytes)
	recs := make([]byte, 32)
	// gid 0: tweet, auth_a, date 2000
	recs[0] = KindTweet
	recs[1] = FlagUsable | FlagHasVec
	binary.LittleEndian.PutUint16(recs[2:4], 1)
	binary.LittleEndian.PutUint64(recs[8:16], 2000)
	// gid 1: youtube, auth_b, date 1000
	recs[16] = KindYouTube
	recs[17] = FlagUsable | FlagHasVec
	binary.LittleEndian.PutUint16(recs[18:20], 2)
	binary.LittleEndian.PutUint64(recs[24:32], 1000)
	_, _ = mf.Write(recs)
	_ = mf.Close()

	// Create 1 cluster containing both unit vectors
	vf, err := os.Create(ivfPath)
	if err != nil {
		t.Fatal(err)
	}
	vhdr := make([]byte, 20)
	copy(vhdr[:4], "IV16")
	binary.LittleEndian.PutUint32(vhdr[4:8], 2)
	binary.LittleEndian.PutUint32(vhdr[8:12], 1)
	binary.LittleEndian.PutUint32(vhdr[12:16], Dim)
	_, _ = vf.Write(vhdr)
	cent := make([]byte, Dim*4)
	binary.LittleEndian.PutUint32(cent[0:4], math.Float32bits(1.0))
	_, _ = vf.Write(cent)
	segStart := uint64(20 + Dim*4 + 16)
	segLen := uint64(2 * (4 + Dim*2))
	offs := make([]byte, 16)
	binary.LittleEndian.PutUint64(offs[0:8], segStart)
	binary.LittleEndian.PutUint64(offs[8:16], segStart+segLen)
	_, _ = vf.Write(offs)
	// ids + vectors
	ids := make([]byte, 8)
	binary.LittleEndian.PutUint32(ids[0:4], 0)
	binary.LittleEndian.PutUint32(ids[4:8], 1)
	_, _ = vf.Write(ids)
	vecs := make([]byte, 2*Dim*2)
	binary.LittleEndian.PutUint16(vecs[0:2], float32ToHalf(1.0))
	binary.LittleEndian.PutUint16(vecs[Dim*2+2:Dim*2+4], float32ToHalf(1.0))
	_, _ = vf.Write(vecs)
	_ = vf.Close()

	iv, err := OpenIVF16(ivfPath, metaPath)
	if err != nil {
		t.Fatal(err)
	}
	defer iv.Close()

	q := make([]float32, Dim)
	q[0] = 1.0
	hits, _, hasBest, err := iv.Search(q, Filter{MinDateTS: UnknownDate, NProbe: 1, MinFloor: 0.1}, 10, true)
	if err != nil || !hasBest || len(hits) != 1 || hits[0].GID != 0 || len(hits[0].Vec) != Dim {
		t.Fatalf("unexpected unfiltered search result: hits=%v hasBest=%v err=%v", hits, hasBest, err)
	}
	if rv := iv.ReadVector(1); rv == nil || math.Abs(float64(rv[1]-1.0)) > 1e-3 {
		t.Fatalf("ReadVector(1) unexpected: %v", rv[:4])
	}
	// Author filter for auth_b
	q2 := make([]float32, Dim)
	q2[1] = 1.0
	hits2, _, _, err := iv.Search(q2, Filter{HasAuthor: true, AuthorIdx: 2, MinDateTS: UnknownDate, NProbe: 1, MinFloor: 0.1}, 10, false)
	if err != nil || len(hits2) != 1 || hits2[0].GID != 1 {
		t.Fatalf("unexpected author-filtered hits: %+v err=%v", hits2, err)
	}
}
