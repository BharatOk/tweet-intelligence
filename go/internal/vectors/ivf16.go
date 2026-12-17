package vectors

// Memory-bounded IVF-Float16 vector store (~4.9 MiB RAM for 94k+ chunks) with
// 256 KB f16 lookup table, reusable ReadAt buffer, and O(1) per-GID vector ReadAt.

import (
	"encoding/binary"
	"encoding/json"
	"fmt"
	"io"
	"math"
	"os"
	"sort"
	"sync"

	"tweet-intelligence/internal/embed"
)

const (
	Dim          = embed.Dim
	UnknownDate  = int64(-(1 << 62))
	KindTweet    = uint8(0)
	KindArticle  = uint8(1)
	KindYouTube  = uint8(2)
	FlagUsable   = uint8(1)
	FlagAI       = uint8(2)
	FlagHasVec   = uint8(4)
	FlagRejected = uint8(8)
)

var f16LUT [65536]float32

func init() {
	for i := 0; i < 65536; i++ {
		f16LUT[i] = embed.HalfToFloat32(uint16(i))
	}
}

// ChunkMeta mirrors one compact 16-byte record in vectors.meta.
type ChunkMeta struct {
	KindCode  uint8
	Flags     uint8
	AuthorIdx uint16
	ChunkIdx  int32
	DateTS    int64
}

// MetaStore holds fixed-stride per-chunk metadata (~1.5 MiB for 94k chunks).
type MetaStore struct {
	Authors   []string
	AuthorMap map[string]uint16
	Records   []ChunkMeta
}

func OpenMeta(path string) (*MetaStore, error) {
	b, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	if len(b) < 16 || string(b[:4]) != "VMT1" {
		return nil, fmt.Errorf("invalid VMT1 header in %s", path)
	}
	nchunks := int(binary.LittleEndian.Uint32(b[4:8]))
	nauthors := int(binary.LittleEndian.Uint32(b[8:12]))
	authLen := int(binary.LittleEndian.Uint32(b[12:16]))
	if len(b) < 16+authLen+nchunks*16 {
		return nil, fmt.Errorf("truncated vectors.meta %s", path)
	}
	var authors []string
	if err := json.Unmarshal(b[16:16+authLen], &authors); err != nil {
		return nil, err
	}
	amap := make(map[string]uint16, max(nauthors, len(authors)))
	for i, a := range authors {
		amap[a] = uint16(i)
	}
	recs := make([]ChunkMeta, nchunks)
	off := 16 + authLen
	for i := 0; i < nchunks; i++ {
		pos := off + i*16
		recs[i] = ChunkMeta{
			KindCode:  b[pos],
			Flags:     b[pos+1],
			AuthorIdx: binary.LittleEndian.Uint16(b[pos+2 : pos+4]),
			ChunkIdx:  int32(binary.LittleEndian.Uint32(b[pos+4 : pos+8])),
			DateTS:    int64(binary.LittleEndian.Uint64(b[pos+8 : pos+16])),
		}
	}
	return &MetaStore{Authors: authors, AuthorMap: amap, Records: recs}, nil
}

// Filter restricts vector scoring without touching SQLite.
type Filter struct {
	KindMask   uint8    // bitmask: 1<<KindTweet | 1<<KindArticle | 1<<KindYouTube; 0 = all
	AuthorIdx  uint16   // >0 restricts to exact AuthorIdx (single-author compat)
	AuthorIdxs []uint16 // multi-author IN (...) restriction (cross-platform X + YouTube)
	AuthorIDs  []string // raw author_id allowlist for extra_vecs scanning
	HasAuthor  bool
	MinDateTS  int64 // > UnknownDate restricts chunks to DateTS >= MinDateTS
	RequireAI  int8  // 0=any, 1=only non-AI, 2=only AI
	MinFloor   float64
	NProbe     int
}

func (f *Filter) Matches(m ChunkMeta) bool {
	if (m.Flags & FlagUsable) == 0 {
		return false
	}
	if f.KindMask != 0 && (f.KindMask&(1<<m.KindCode)) == 0 {
		return false
	}
	if f.HasAuthor {
		if len(f.AuthorIdxs) > 0 {
			matched := false
			for _, idx := range f.AuthorIdxs {
				if m.AuthorIdx == idx {
					matched = true
					break
				}
			}
			if !matched {
				return false
			}
		} else if m.AuthorIdx != f.AuthorIdx {
			return false
		}
	}
	if f.MinDateTS > UnknownDate {
		if m.DateTS == UnknownDate || m.DateTS < f.MinDateTS {
			return false
		}
	}
	if f.RequireAI == 1 && (m.Flags&FlagAI) != 0 {
		return false
	}
	if f.RequireAI == 2 && (m.Flags&FlagAI) == 0 {
		return false
	}
	return true
}

// ScoredHit holds a matching chunk GID, cosine score, and optional decoded unit vector.
type ScoredHit struct {
	GID   uint32
	Score float64
	Vec   []float32
}

// IVF16 provides read-only IVF-Float16 search + O(1) GID vector reads.
type IVF16 struct {
	mu        sync.Mutex
	f         *os.File
	NVec      int
	K         int
	Centroids []float32
	Offsets   []uint64
	VecOff    []uint32 // byte offset of float16 vector in file for each gid (0 = missing)
	Meta      *MetaStore
}

func OpenIVF16(ivfPath, metaPath string) (*IVF16, error) {
	meta, err := OpenMeta(metaPath)
	if err != nil {
		return nil, err
	}
	f, err := os.Open(ivfPath)
	if err != nil {
		return nil, err
	}
	hdr := make([]byte, 20)
	if _, err := f.ReadAt(hdr, 0); err != nil {
		f.Close()
		return nil, err
	}
	if string(hdr[:4]) != "IV16" {
		f.Close()
		return nil, fmt.Errorf("invalid IV16 magic in %s", ivfPath)
	}
	nvec := int(binary.LittleEndian.Uint32(hdr[4:8]))
	K := int(binary.LittleEndian.Uint32(hdr[8:12]))
	D := int(binary.LittleEndian.Uint32(hdr[12:16]))
	if D != Dim {
		f.Close()
		return nil, fmt.Errorf("unexpected vector dim %d", D)
	}
	cn := K * D
	cb := make([]byte, cn*4)
	if _, err := f.ReadAt(cb, 20); err != nil {
		f.Close()
		return nil, err
	}
	centroids := make([]float32, cn)
	for i := range centroids {
		centroids[i] = math.Float32frombits(binary.LittleEndian.Uint32(cb[i*4:]))
	}
	ob := make([]byte, (K+1)*8)
	if _, err := f.ReadAt(ob, int64(20+cn*4)); err != nil {
		f.Close()
		return nil, err
	}
	offsets := make([]uint64, K+1)
	for i := range offsets {
		offsets[i] = binary.LittleEndian.Uint64(ob[i*8:])
	}
	// Populate O(1) gid -> file byte offset lookup by reading only gid prefixes of clusters.
	vecOff := make([]uint32, max(nvec, len(meta.Records)))
	var idBuf []byte
	for c := 0; c < K; c++ {
		segStart := offsets[c]
		segLen := int(offsets[c+1] - segStart)
		n := segLen / (Dim*2 + 4)
		if n <= 0 {
			continue
		}
		if cap(idBuf) < n*4 {
			idBuf = make([]byte, n*4)
		}
		slice := idBuf[:n*4]
		if _, err := f.ReadAt(slice, int64(segStart)); err != nil && err != io.EOF {
			f.Close()
			return nil, err
		}
		vecBase := segStart + uint64(n*4)
		for j := 0; j < n; j++ {
			gid := binary.LittleEndian.Uint32(slice[j*4:])
			if int(gid) < len(vecOff) {
				vecOff[gid] = uint32(vecBase + uint64(j*Dim*2))
			}
		}
	}
	return &IVF16{
		f:         f,
		NVec:      nvec,
		K:         K,
		Centroids: centroids,
		Offsets:   offsets,
		VecOff:    vecOff,
		Meta:      meta,
	}, nil
}

func (iv *IVF16) Close() error {
	if iv == nil {
		return nil
	}
	iv.mu.Lock()
	defer iv.mu.Unlock()
	if iv.f == nil {
		return nil
	}
	err := iv.f.Close()
	iv.f = nil
	return err
}

// ReadVector reads and decodes a single chunk's unit vector via O(1) ReadAt.
func (iv *IVF16) ReadVector(gid uint32) []float32 {
	if iv == nil || iv.f == nil || int(gid) >= len(iv.VecOff) {
		return nil
	}
	off := iv.VecOff[gid]
	if off == 0 {
		return nil
	}
	var raw [Dim * 2]byte
	if _, err := iv.f.ReadAt(raw[:], int64(off)); err != nil && err != io.EOF {
		return nil
	}
	out := make([]float32, Dim)
	for i := 0; i < Dim; i++ {
		out[i] = f16LUT[binary.LittleEndian.Uint16(raw[i*2:])]
	}
	return out
}

// Search scans top nprobe clusters under Filter, returning up to `want` hits >= flt.MinFloor
// along with the maximum similarity observed across all scanned matching chunks.
func (iv *IVF16) Search(q []float32, flt Filter, want int, withVecs bool) (hits []ScoredHit, bestSim float64, hasBest bool, err error) {
	if iv == nil || len(q) != Dim {
		return nil, 0, false, nil
	}
	nprobe := flt.NProbe
	if nprobe <= 0 {
		nprobe = 24
	}
	// When heavily filtered (e.g. single author or narrow window), probe all clusters so small cohorts never miss hits.
	if flt.HasAuthor || flt.KindMask != 0 || flt.MinDateTS > UnknownDate {
		if nprobe < iv.K {
			nprobe = iv.K
		}
	}
	if nprobe > iv.K {
		nprobe = iv.K
	}

	type centScore struct {
		c int
		s float64
	}
	sims := make([]centScore, iv.K)
	for c := 0; c < iv.K; c++ {
		var dot float64
		base := c * Dim
		for i := 0; i < Dim; i++ {
			dot += float64(q[i]) * float64(iv.Centroids[base+i])
		}
		sims[c] = centScore{c, dot}
	}
	sort.Slice(sims, func(a, b int) bool { return sims[a].s > sims[b].s })

	iv.mu.Lock()
	defer iv.mu.Unlock()
	if iv.f == nil {
		return nil, 0, false, nil
	}

	recs := iv.Meta.Records
	pruneLimit := 0
	if want > 0 {
		pruneLimit = want * 4
		if pruneLimit < 256 {
			pruneLimit = 256
		}
	}
	// Stream each cluster in fixed ~256 KiB vector chunks so no multi-megabyte buffer
	// is ever allocated or retained between searches.
	const vecStride = Dim * 2
	const chunkVecs = (256 * 1024) / vecStride
	vecBuf := make([]byte, chunkVecs*vecStride)
	var idBuf []byte
	for p := 0; p < nprobe; p++ {
		cl := sims[p].c
		start := int64(iv.Offsets[cl])
		segLen := int(iv.Offsets[cl+1] - iv.Offsets[cl])
		if segLen <= 0 {
			continue
		}
		n := segLen / (vecStride + 4)
		if n <= 0 {
			continue
		}
		idBytes := n * 4
		if cap(idBuf) < idBytes {
			idBuf = make([]byte, idBytes)
		}
		ids := idBuf[:idBytes]
		if _, err := iv.f.ReadAt(ids, start); err != nil && err != io.EOF {
			return nil, 0, false, err
		}
		vecBase := start + int64(idBytes)
		for chunkStart := 0; chunkStart < n; chunkStart += chunkVecs {
			chunkEnd := chunkStart + chunkVecs
			if chunkEnd > n {
				chunkEnd = n
			}
			anyMatch := false
			for j := chunkStart; j < chunkEnd; j++ {
				gid := binary.LittleEndian.Uint32(ids[j*4:])
				if int(gid) < len(recs) && flt.Matches(recs[gid]) {
					anyMatch = true
					break
				}
			}
			if !anyMatch {
				continue
			}
			vecs := vecBuf[:(chunkEnd-chunkStart)*vecStride]
			if _, err := iv.f.ReadAt(vecs, vecBase+int64(chunkStart)*int64(vecStride)); err != nil && err != io.EOF {
				return nil, 0, false, err
			}
			for j := chunkStart; j < chunkEnd; j++ {
				gid := binary.LittleEndian.Uint32(ids[j*4:])
				if int(gid) >= len(recs) || !flt.Matches(recs[gid]) {
					continue
				}
				var dot, norm float64
				base := (j - chunkStart) * vecStride
				for i := 0; i < Dim; i++ {
					v := float64(f16LUT[binary.LittleEndian.Uint16(vecs[base+i*2:])])
					dot += float64(q[i]) * v
					norm += v * v
				}
				if norm == 0 {
					continue
				}
				cos := dot / math.Sqrt(norm)
				if !hasBest || cos > bestSim {
					bestSim = cos
					hasBest = true
				}
				if cos < flt.MinFloor {
					continue
				}
				// Maintain bounded slice during scan when want > 0 to avoid retaining large arrays.
				hits = append(hits, ScoredHit{GID: gid, Score: cos})
				if pruneLimit > 0 && len(hits) >= pruneLimit {
					sort.Slice(hits, func(a, b int) bool {
						if hits[a].Score != hits[b].Score {
							return hits[a].Score > hits[b].Score
						}
						return hits[a].GID < hits[b].GID
					})
					hits = hits[:want]
				}
			}
		}
	}
	sort.Slice(hits, func(a, b int) bool {
		if hits[a].Score != hits[b].Score {
			return hits[a].Score > hits[b].Score
		}
		return hits[a].GID < hits[b].GID
	})
	if want > 0 && len(hits) > want {
		hits = hits[:want]
	}
	if withVecs {
		for idx := range hits {
			hits[idx].Vec = iv.ReadVector(hits[idx].GID)
		}
	}
	return hits, bestSim, hasBest, nil
}

// Cosine returns dot product over unit-normalized vectors (or exact cosine).
func Cosine(a, b []float32) float64 {
	if len(a) != len(b) || len(a) == 0 {
		return 0
	}
	var dot, na, nb float64
	for i := range a {
		fa, fb := float64(a[i]), float64(b[i])
		dot += fa * fb
		na += fa * fa
		nb += fb * fb
	}
	if na == 0 || nb == 0 {
		return 0
	}
	return dot / math.Sqrt(na*nb)
}
