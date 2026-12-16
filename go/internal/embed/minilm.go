package embed

// Pure-Go INT8 all-MiniLM-L6-v2 embedder (BERT, 6 layers, hidden 384) over minilm_l6_int8.bin,
// paired with SQLite query_embed_cache for sub-millisecond repeat query hits.

import (
	"encoding/binary"
	"encoding/json"
	"fmt"
	"math"
	"os"
	"runtime"
	"strings"
	"sync"
	"time"
	"unicode"
	"unsafe"

	"tweet-intelligence/internal/sqlite"
)

const Dim = 384

type mlmIndex struct {
	Vocab   []string             `json:"vocab"`
	Tensors map[string]mlmTensor `json:"tensors"`
}

type mlmTensor struct {
	Off      int64  `json:"off"`
	Shape    []int  `json:"shape"`
	Dtype    string `json:"dtype"`
	ScaleOff *int64 `json:"scale_off"`
}

type linW struct {
	wOff   int64
	scales []float32
	bias   []float32
	out    int
	in     int
}

type mlmLayer struct {
	q, k, v, attnout, inter, out linW
	attnLNW, attnLNB             []float32
	outLNW, outLNB               []float32
}

// MiniLM8 holds the quantized 6-layer encoder with on-disk float16 WordPiece lookup.
type MiniLM8 struct {
	f         *os.File
	dataStart int64
	vocab     map[string]int32
	tokOff    int64
	posEmb    []float32 // 512x384 (786 KB)
	tokType0  []float32 // 2x384
	embLNW    []float32
	embLNB    []float32
	layers    []mlmLayer
	workers   int
}

func readF32At(f *os.File, off int64, n int) ([]float32, error) {
	buf := make([]byte, n*4)
	if _, err := f.ReadAt(buf, off); err != nil {
		return nil, err
	}
	out := make([]float32, n)
	for i := range out {
		out[i] = math.Float32frombits(binary.LittleEndian.Uint32(buf[i*4:]))
	}
	return out, nil
}

func loadLin(f *os.File, idx mlmIndex, name string, dataStart int64) (linW, error) {
	t, ok := idx.Tensors[name]
	if !ok || len(t.Shape) < 2 {
		return linW{}, fmt.Errorf("missing tensor %s", name)
	}
	out, in := t.Shape[0], t.Shape[1]
	var scales []float32
	if t.ScaleOff != nil {
		var err error
		scales, err = readF32At(f, dataStart+*t.ScaleOff, out)
		if err != nil {
			return linW{}, err
		}
	}
	bt, ok := idx.Tensors[name+"_b"]
	if !ok {
		return linW{}, fmt.Errorf("missing bias %s_b", name)
	}
	bias, err := readF32At(f, dataStart+bt.Off, out)
	if err != nil {
		return linW{}, err
	}
	return linW{wOff: dataStart + t.Off, scales: scales, bias: bias, out: out, in: in}, nil
}

// LoadMiniLM8 opens minilm_l6_int8.bin and loads only layer INT8 weights + small norms (~10.6 MiB).
// The 23.4 MiB float16 token embedding table stays on disk and is read per-token via ReadAt.
func LoadMiniLM8(path string, workers int) (*MiniLM8, error) {
	f, err := os.Open(path)
	if err != nil {
		return nil, err
	}
	hdr := make([]byte, 8)
	if _, err := f.ReadAt(hdr, 0); err != nil {
		f.Close()
		return nil, err
	}
	if string(hdr[:4]) != "MLM8" {
		f.Close()
		return nil, fmt.Errorf("invalid MLM8 magic in %s", path)
	}
	idxLen := int64(binary.LittleEndian.Uint32(hdr[4:8]))
	ib := make([]byte, idxLen)
	if _, err := f.ReadAt(ib, 8); err != nil {
		f.Close()
		return nil, err
	}
	var idx mlmIndex
	if err := json.Unmarshal(ib, &idx); err != nil {
		f.Close()
		return nil, err
	}
	clear(ib)
	ib = nil
	m := &MiniLM8{f: f, workers: workers, dataStart: 8 + idxLen}
	m.vocab = make(map[string]int32, len(idx.Vocab))
	for i, tok := range idx.Vocab {
		m.vocab[tok] = int32(i)
	}
	m.tokOff = m.dataStart + idx.Tensors["tok_emb"].Off
	if m.posEmb, err = readF32At(f, m.dataStart+idx.Tensors["pos_emb"].Off, 256*Dim); err != nil {
		f.Close()
		return nil, err
	}
	if m.tokType0, err = readF32At(f, m.dataStart+idx.Tensors["tok_type_emb"].Off, 2*Dim); err != nil {
		f.Close()
		return nil, err
	}
	if m.embLNW, err = readF32At(f, m.dataStart+idx.Tensors["emb_ln_w"].Off, Dim); err != nil {
		f.Close()
		return nil, err
	}
	if m.embLNB, err = readF32At(f, m.dataStart+idx.Tensors["emb_ln_b"].Off, Dim); err != nil {
		f.Close()
		return nil, err
	}
	for i := 0; i < 6; i++ {
		var L mlmLayer
		if L.q, err = loadLin(f, idx, fmt.Sprintf("L%d_q", i), m.dataStart); err != nil {
			f.Close()
			return nil, err
		}
		if L.k, err = loadLin(f, idx, fmt.Sprintf("L%d_k", i), m.dataStart); err != nil {
			f.Close()
			return nil, err
		}
		if L.v, err = loadLin(f, idx, fmt.Sprintf("L%d_v", i), m.dataStart); err != nil {
			f.Close()
			return nil, err
		}
		if L.attnout, err = loadLin(f, idx, fmt.Sprintf("L%d_attnout", i), m.dataStart); err != nil {
			f.Close()
			return nil, err
		}
		if L.inter, err = loadLin(f, idx, fmt.Sprintf("L%d_inter", i), m.dataStart); err != nil {
			f.Close()
			return nil, err
		}
		if L.out, err = loadLin(f, idx, fmt.Sprintf("L%d_out", i), m.dataStart); err != nil {
			f.Close()
			return nil, err
		}
		if L.attnLNW, err = readF32At(f, m.dataStart+idx.Tensors[fmt.Sprintf("L%d_attn_ln_w", i)].Off, Dim); err != nil {
			f.Close()
			return nil, err
		}
		if L.attnLNB, err = readF32At(f, m.dataStart+idx.Tensors[fmt.Sprintf("L%d_attn_ln_b", i)].Off, Dim); err != nil {
			f.Close()
			return nil, err
		}
		if L.outLNW, err = readF32At(f, m.dataStart+idx.Tensors[fmt.Sprintf("L%d_out_ln_w", i)].Off, Dim); err != nil {
			f.Close()
			return nil, err
		}
		if L.outLNB, err = readF32At(f, m.dataStart+idx.Tensors[fmt.Sprintf("L%d_out_ln_b", i)].Off, Dim); err != nil {
			f.Close()
			return nil, err
		}
		m.layers = append(m.layers, L)
	}
	idx = mlmIndex{}
	runtime.GC()
	return m, nil
}

func (m *MiniLM8) Close() error {
	if m == nil || m.f == nil {
		return nil
	}
	err := m.f.Close()
	m.f = nil
	return err
}

func (m *MiniLM8) basicTokens(text string) []string {
	text = strings.ToLower(text)
	var toks []string
	var cur []rune
	flush := func() {
		if len(cur) > 0 {
			toks = append(toks, string(cur))
			cur = cur[:0]
		}
	}
	for _, r := range text {
		if unicode.IsSpace(r) {
			flush()
		} else if unicode.IsPunct(r) || unicode.IsSymbol(r) {
			flush()
			toks = append(toks, string(r))
		} else if unicode.IsControl(r) {
			continue
		} else {
			cur = append(cur, r)
		}
	}
	flush()
	return toks
}

func (m *MiniLM8) wordpiece(word string) []int32 {
	runes := []rune(word)
	if len(runes) > 100 {
		return []int32{m.vocab["[UNK]"]}
	}
	var ids []int32
	start := 0
	for start < len(runes) {
		end := len(runes)
		found := int32(-1)
		for end > start {
			sub := string(runes[start:end])
			if start > 0 {
				sub = "##" + sub
			}
			if id, ok := m.vocab[sub]; ok {
				found = id
				break
			}
			end--
		}
		if found < 0 {
			return []int32{m.vocab["[UNK]"]}
		}
		ids = append(ids, found)
		start = end
	}
	return ids
}

// Tokenize converts input text into uncased WordPiece token IDs capped at 256.
func (m *MiniLM8) Tokenize(text string) []int32 {
	ids := []int32{m.vocab["[CLS]"]}
	for _, tok := range m.basicTokens(text) {
		ids = append(ids, m.wordpiece(tok)...)
		if len(ids) >= 255 {
			break
		}
	}
	ids = append(ids, m.vocab["[SEP]"])
	if len(ids) > 256 {
		ids = append(ids[:255], m.vocab["[SEP]"])
	}
	return ids
}

// HalfToFloat32 decodes an IEEE-754 float16 bit pattern to float32.
func HalfToFloat32(h uint16) float32 {
	sign := uint32(h>>15) << 31
	exp := int((h >> 10) & 0x1f)
	frac := uint32(h & 0x3ff)
	var out uint32
	if exp == 0 {
		if frac == 0 {
			out = sign
		} else {
			e := -14
			f := frac
			for f&0x400 == 0 {
				f <<= 1
				e--
			}
			f &= 0x3ff
			out = sign | uint32(e+127)<<23 | f<<13
		}
	} else if exp == 31 {
		out = sign | 0x7f800000 | frac<<13
	} else {
		out = sign | uint32(exp-15+127)<<23 | frac<<13
	}
	return math.Float32frombits(out)
}

func layerNormRow(x, w, b []float32, eps float64) {
	n := float64(len(x))
	var mean float64
	for _, v := range x {
		mean += float64(v)
	}
	mean /= n
	var va float64
	for _, v := range x {
		d := float64(v) - mean
		va += d * d
	}
	va /= n
	inv := 1.0 / math.Sqrt(va+eps)
	for i := range x {
		x[i] = float32((float64(x[i])-mean)*inv)*w[i] + b[i]
	}
}

func gelu(x float32) float32 {
	return 0.5 * x * (1 + float32(math.Erf(float64(x)/math.Sqrt2)))
}

func allocMatrix(seq, cols int) [][]float32 {
	slab := make([]float32, seq*cols)
	mat := make([][]float32, seq)
	for i := 0; i < seq; i++ {
		mat[i] = slab[i*cols : (i+1)*cols]
	}
	return mat
}

func (m *MiniLM8) linearInto(lin linW, wScratch []int8, x, y [][]float32) error {
	n := lin.out * lin.in
	w := wScratch[:n]
	rawBytes := unsafe.Slice((*byte)(unsafe.Pointer(&w[0])), n)
	if _, err := m.f.ReadAt(rawBytes, lin.wOff); err != nil {
		return err
	}
	seq := len(x)
	workers := m.workers
	if workers < 1 {
		workers = runtime.NumCPU()
		if workers > 8 {
			workers = 8
		}
	}
	var wg sync.WaitGroup
	per := (lin.out + workers - 1) / workers
	for wk := 0; wk < workers; wk++ {
		lo, hi := wk*per, min((wk+1)*per, lin.out)
		if lo >= hi {
			continue
		}
		wg.Add(1)
		go func(lo, hi int) {
			defer wg.Done()
			for s := 0; s < seq; s++ {
				row := x[s]
				for o := lo; o < hi; o++ {
					base := o * lin.in
					wr := w[base : base+lin.in]
					var a0, a1, a2, a3 float32
					i := 0
					for ; i+7 < lin.in; i += 8 {
						a0 += float32(wr[i]) * row[i]
						a1 += float32(wr[i+1]) * row[i+1]
						a2 += float32(wr[i+2]) * row[i+2]
						a3 += float32(wr[i+3]) * row[i+3]
						a0 += float32(wr[i+4]) * row[i+4]
						a1 += float32(wr[i+5]) * row[i+5]
						a2 += float32(wr[i+6]) * row[i+6]
						a3 += float32(wr[i+7]) * row[i+7]
					}
					acc := a0 + a1 + a2 + a3
					for ; i < lin.in; i++ {
						acc += float32(wr[i]) * row[i]
					}
					y[s][o] = acc*lin.scales[o] + lin.bias[o]
				}
			}
		}(lo, hi)
	}
	wg.Wait()
	return nil
}

// Embed computes the L2-normalized 384-d mean-pooled embedding of text.
// Returns nil on closed model or I/O error instead of panicking.
func (m *MiniLM8) Embed(text string) []float32 {
	v, err := m.EmbedSafe(text)
	if err != nil {
		return nil
	}
	return v
}

// EmbedSafe computes the L2-normalized 384-d mean-pooled embedding of text
// with reusable flat per-call scratch slabs (~6x less GC churn) and explicit
// error returns instead of panics.
func (m *MiniLM8) EmbedSafe(text string) ([]float32, error) {
	if m == nil || m.f == nil || len(m.layers) == 0 {
		return nil, fmt.Errorf("minilm model is closed or uninitialized")
	}
	ids := m.Tokenize(text)
	seq := len(ids)
	if seq == 0 {
		return nil, fmt.Errorf("empty token sequence")
	}
	x := allocMatrix(seq, Dim)
	var buf [Dim * 2]byte
	for p, id := range ids {
		if id < 0 {
			return nil, fmt.Errorf("invalid token id %d", id)
		}
		row := x[p]
		if _, err := m.f.ReadAt(buf[:], m.tokOff+int64(id)*int64(Dim*2)); err != nil {
			return nil, fmt.Errorf("read token embedding %d: %w", id, err)
		}
		for i := 0; i < Dim; i++ {
			row[i] = HalfToFloat32(binary.LittleEndian.Uint16(buf[i*2:]))
		}
		for i := 0; i < Dim; i++ {
			row[i] += m.posEmb[p*Dim+i] + m.tokType0[i]
		}
		layerNormRow(row, m.embLNW, m.embLNB, 1e-12)
	}
	// Pre-allocate reusable scratch slabs once across all 6 layers.
	q := allocMatrix(seq, Dim)
	k := allocMatrix(seq, Dim)
	v := allocMatrix(seq, Dim)
	ctx := allocMatrix(seq, Dim)
	interDim := m.layers[0].inter.out
	inter := allocMatrix(seq, interDim)
	scores := make([]float32, seq)
	maxMat := max(Dim*Dim, interDim*Dim)
	wScratch := make([]int8, maxMat)

	scale := float32(1.0 / math.Sqrt(32))
	for li := range m.layers {
		L := &m.layers[li]
		if err := m.linearInto(L.q, wScratch, x, q); err != nil {
			return nil, err
		}
		if err := m.linearInto(L.k, wScratch, x, k); err != nil {
			return nil, err
		}
		if err := m.linearInto(L.v, wScratch, x, v); err != nil {
			return nil, err
		}
		for i := 0; i < seq; i++ {
			clear(ctx[i])
		}
		for h := 0; h < 12; h++ {
			off := h * 32
			for i := 0; i < seq; i++ {
				maxS := float32(-1e30)
				for j := 0; j < seq; j++ {
					var d float32
					for t := 0; t < 32; t++ {
						d += q[i][off+t] * k[j][off+t]
					}
					scores[j] = d * scale
					if scores[j] > maxS {
						maxS = scores[j]
					}
				}
				var sum float32
				for j := 0; j < seq; j++ {
					scores[j] = float32(math.Exp(float64(scores[j] - maxS)))
					sum += scores[j]
				}
				for j := 0; j < seq; j++ {
					wgt := scores[j] / sum
					for t := 0; t < 32; t++ {
						ctx[i][off+t] += wgt * v[j][off+t]
					}
				}
			}
		}
		// Reuse q buffer as attnOut scratch.
		if err := m.linearInto(L.attnout, wScratch, ctx, q); err != nil {
			return nil, err
		}
		for i := 0; i < seq; i++ {
			for t := 0; t < Dim; t++ {
				x[i][t] += q[i][t]
			}
			layerNormRow(x[i], L.attnLNW, L.attnLNB, 1e-12)
		}
		if err := m.linearInto(L.inter, wScratch, x, inter); err != nil {
			return nil, err
		}
		for i := 0; i < seq; i++ {
			for t := range inter[i] {
				inter[i][t] = gelu(inter[i][t])
			}
		}
		// Reuse q buffer as FFN output scratch.
		if err := m.linearInto(L.out, wScratch, inter, q); err != nil {
			return nil, err
		}
		for i := 0; i < seq; i++ {
			for t := 0; t < Dim; t++ {
				x[i][t] += q[i][t]
			}
			layerNormRow(x[i], L.outLNW, L.outLNB, 1e-12)
		}
	}
	pooled := make([]float32, Dim)
	for i := 0; i < seq; i++ {
		for t := 0; t < Dim; t++ {
			pooled[t] += x[i][t]
		}
	}
	var norm float64
	for t := range pooled {
		pooled[t] /= float32(seq)
		norm += float64(pooled[t]) * float64(pooled[t])
	}
	norm = math.Sqrt(norm)
	if norm > 0 {
		for t := range pooled {
			pooled[t] = float32(float64(pooled[t]) / norm)
		}
	}
	return pooled, nil
}

func EncodeVec(v []float32) []byte {
	b := make([]byte, len(v)*4)
	for i, f := range v {
		binary.LittleEndian.PutUint32(b[i*4:], math.Float32bits(f))
	}
	return b
}

func DecodeVec(b []byte) []float32 {
	if len(b) != Dim*4 {
		return nil
	}
	v := make([]float32, Dim)
	for i := range v {
		v[i] = math.Float32frombits(binary.LittleEndian.Uint32(b[i*4:]))
	}
	return v
}

// DecodeVecInto decodes a Dim*4 little-endian float32 blob into dst without allocating.
func DecodeVecInto(b []byte, dst []float32) bool {
	if len(b) != Dim*4 || len(dst) < Dim {
		return false
	}
	for i := 0; i < Dim; i++ {
		dst[i] = math.Float32frombits(binary.LittleEndian.Uint32(b[i*4:]))
	}
	return true
}

// LookupQueryCache checks SQLite query_embed_cache without requiring a loaded MiniLM8 model.
func LookupQueryCache(db *sqlite.DB, text string) ([]float32, bool) {
	if db == nil {
		return nil, false
	}
	normText := strings.TrimSpace(text)
	key := SHA256Hex([]byte(normText))
	var cached []byte
	_ = db.Query("SELECT vec FROM query_embed_cache WHERE query_hash = ? LIMIT 1", func(st *sqlite.Stmt) error {
		cached = st.ColumnBlobCopy(0)
		return nil
	}, key)
	if v := DecodeVec(cached); v != nil {
		return v, true
	}
	return nil, false
}

// EmbedCached checks SQLite query_embed_cache before running local MiniLM inference,
// persisting misses so repeated queries complete in < 1 ms.
func (m *MiniLM8) EmbedCached(db *sqlite.DB, text string) ([]float32, bool) {
	if v, ok := LookupQueryCache(db, text); ok {
		return v, true
	}
	if m == nil {
		return nil, false
	}
	normText := strings.TrimSpace(text)
	key := SHA256Hex([]byte(normText))
	v := m.Embed(normText)
	if db != nil && v != nil {
		_, _ = db.ExecArgs(
			"INSERT OR REPLACE INTO query_embed_cache(query_hash, query_text, vec, created_at) VALUES (?,?,?,?)",
			key, normText, EncodeVec(v), time.Now().Unix(),
		)
	}
	return v, false
}
