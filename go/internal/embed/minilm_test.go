package embed

import (
	"math"
	"path/filepath"
	"testing"

	"tweet-intelligence/internal/sqlite"
)

func TestHalfToFloat32AndVecCodec(t *testing.T) {
	cases := []struct {
		bits uint16
		want float32
	}{
		{0x0000, 0},
		{0x3c00, 1.0},
		{0xbc00, -1.0},
		{0x3800, 0.5},
	}
	for _, tc := range cases {
		got := HalfToFloat32(tc.bits)
		if math.Abs(float64(got-tc.want)) > 1e-6 {
			t.Fatalf("HalfToFloat32(0x%04x) = %v, want %v", tc.bits, got, tc.want)
		}
	}

	orig := make([]float32, Dim)
	orig[0] = 0.25
	orig[127] = -0.5
	orig[383] = 0.125
	raw := EncodeVec(orig)
	if len(raw) != Dim*4 {
		t.Fatalf("encoded len = %d", len(raw))
	}
	dec := DecodeVec(raw)
	for i := range orig {
		if dec[i] != orig[i] {
			t.Fatalf("mismatch at %d: %v vs %v", i, dec[i], orig[i])
		}
	}
}

func TestEmbedCachedSQLiteHit(t *testing.T) {
	dbPath := filepath.Join(t.TempDir(), "cache.sqlite")
	db, err := sqlite.Open(dbPath, false)
	if err != nil {
		t.Skipf("sqlite3.dll unavailable in test env: %v", err)
	}
	defer db.Close()
	if err := db.Exec(`CREATE TABLE query_embed_cache (query_hash TEXT PRIMARY KEY, query_text TEXT, vec BLOB NOT NULL, created_at INTEGER NOT NULL)`); err != nil {
		t.Fatal(err)
	}
	m, err := LoadMiniLM8(filepath.Join("..", "..", "..", "data", "models", "minilm_l6_int8.bin"), 2)
	if err != nil {
		t.Skipf("minilm_l6_int8.bin not found: %v", err)
	}
	defer m.Close()

	q := "cold email 0.6% reply rate deliverability copy list"
	v1, hit1 := m.EmbedCached(db, q)
	if hit1 {
		t.Fatalf("expected initial cache miss")
	}
	if len(v1) != Dim {
		t.Fatalf("unexpected vec len %d", len(v1))
	}
	var norm float64
	for _, x := range v1 {
		norm += float64(x) * float64(x)
	}
	if math.Abs(math.Sqrt(norm)-1.0) > 1e-4 {
		t.Fatalf("vector not L2 normalized: norm=%v", math.Sqrt(norm))
	}
	v2, hit2 := m.EmbedCached(db, " "+q+" ")
	if !hit2 {
		t.Fatalf("expected cache hit on second normalized call")
	}
	for i := range v1 {
		if v1[i] != v2[i] {
			t.Fatalf("cached vector differs at %d", i)
		}
	}
}

func TestNISTHashVectors(t *testing.T) {
	// NIST FIPS 180-4 / RFC 6234 SHA-256 test vectors
	sha256Cases := []struct {
		in   string
		want string
	}{
		{"", "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"},
		{"abc", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"},
		{"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq", "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1"},
	}
	for _, tc := range sha256Cases {
		if got := SHA256Hex([]byte(tc.in)); got != tc.want {
			t.Fatalf("SHA256Hex(%q) = %s, want %s", tc.in, got, tc.want)
		}
	}

	// RFC 3174 / FIPS 180-1 SHA-1 prefix test vectors
	sha1Cases := []struct {
		in   string
		want string
	}{
		{"", "da39a3ee"},
		{"abc", "a9993e36"},
		{"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq", "84983e44"},
	}
	for _, tc := range sha1Cases {
		if got := SHA1Hex8([]byte(tc.in)); got != tc.want {
			t.Fatalf("SHA1Hex8(%q) = %s, want %s", tc.in, got, tc.want)
		}
	}
}
