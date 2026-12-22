package sqlite

// Pure-Go (zero-CGo) SQLite 3.50.4 wrapper over official x64 sqlite3.dll via syscall.NewLazyDLL.
// Note: Windows amd64 Go syscall.Proc.Call passes/returns integer registers (RAX/RCX/RDX/R8/R9),
// not XMM float registers, so this binding intentionally uses TEXT, INTEGER, and BLOB only.

import (
	"fmt"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"sync"
	"syscall"
	"unsafe"
)

const (
	sqliteOK         = 0
	sqliteRow        = 100
	sqliteDone       = 101
	sqliteOpenRO     = 0x00000001
	sqliteOpenRW     = 0x00000002
	sqliteOpenCreate = 0x00000004
	sqliteOpenFullMx = 0x00010000
	sqliteTransient  = ^uintptr(0) // SQLITE_TRANSIENT = (void*)-1
)

var (
	dllMu           sync.Mutex
	dllLoaded       bool
	sqliteDLL       *syscall.LazyDLL
	procOpenV2      *syscall.LazyProc
	procCloseV2     *syscall.LazyProc
	procBusyTimeout *syscall.LazyProc
	procExec        *syscall.LazyProc
	procPrepareV2   *syscall.LazyProc
	procBindNull    *syscall.LazyProc
	procBindText    *syscall.LazyProc
	procBindInt64   *syscall.LazyProc
	procBindBlob    *syscall.LazyProc
	procStep        *syscall.LazyProc
	procReset       *syscall.LazyProc
	procClearBind   *syscall.LazyProc
	procColumnType  *syscall.LazyProc
	procColumnText  *syscall.LazyProc
	procColumnInt64 *syscall.LazyProc
	procColumnBlob  *syscall.LazyProc
	procColumnBytes *syscall.LazyProc
	procFinalize    *syscall.LazyProc
	procErrmsg      *syscall.LazyProc
	procChanges     *syscall.LazyProc
)

// ResolveDLLPath locates sqlite3.dll via env var, executable folder, or repo bin/.
func ResolveDLLPath() string {
	if p := os.Getenv("TI_SQLITE_DLL"); p != "" {
		if _, err := os.Stat(p); err == nil {
			return p
		}
	}
	if exe, err := os.Executable(); err == nil {
		cand := filepath.Join(filepath.Dir(exe), "sqlite3.dll")
		if _, err := os.Stat(cand); err == nil {
			return cand
		}
		cand2 := filepath.Join(filepath.Dir(exe), "..", "bin", "sqlite3.dll")
		if _, err := os.Stat(cand2); err == nil {
			return cand2
		}
	}
	cwd, _ := os.Getwd()
	for dir := cwd; dir != ""; {
		cand := filepath.Join(dir, "bin", "sqlite3.dll")
		if _, err := os.Stat(cand); err == nil {
			return cand
		}
		candProto := filepath.Join(dir, "scratch", "go_proto", "sqlite3.dll")
		if _, err := os.Stat(candProto); err == nil {
			return candProto
		}
		parent := filepath.Dir(dir)
		if parent == dir {
			break
		}
		dir = parent
	}
	return "sqlite3.dll"
}

func ensureDLL() error {
	dllMu.Lock()
	defer dllMu.Unlock()
	if dllLoaded {
		return nil
	}
	path := ResolveDLLPath()
	dll := syscall.NewLazyDLL(path)
	if err := dll.Load(); err != nil {
		return fmt.Errorf("load sqlite3.dll (%s): %w", path, err)
	}
	sqliteDLL = dll
	procOpenV2 = dll.NewProc("sqlite3_open_v2")
	procCloseV2 = dll.NewProc("sqlite3_close_v2")
	procBusyTimeout = dll.NewProc("sqlite3_busy_timeout")
	procExec = dll.NewProc("sqlite3_exec")
	procPrepareV2 = dll.NewProc("sqlite3_prepare_v2")
	procBindNull = dll.NewProc("sqlite3_bind_null")
	procBindText = dll.NewProc("sqlite3_bind_text")
	procBindInt64 = dll.NewProc("sqlite3_bind_int64")
	procBindBlob = dll.NewProc("sqlite3_bind_blob")
	procStep = dll.NewProc("sqlite3_step")
	procReset = dll.NewProc("sqlite3_reset")
	procClearBind = dll.NewProc("sqlite3_clear_bindings")
	procColumnType = dll.NewProc("sqlite3_column_type")
	procColumnText = dll.NewProc("sqlite3_column_text")
	procColumnInt64 = dll.NewProc("sqlite3_column_int64")
	procColumnBlob = dll.NewProc("sqlite3_column_blob")
	procColumnBytes = dll.NewProc("sqlite3_column_bytes")
	procFinalize = dll.NewProc("sqlite3_finalize")
	procErrmsg = dll.NewProc("sqlite3_errmsg")
	procChanges = dll.NewProc("sqlite3_changes")
	dllLoaded = true
	return nil
}

// DB wraps a single low-memory SQLite connection protected by a mutex.
type DB struct {
	mu       sync.Mutex
	db       uintptr
	readOnly bool
}

func Open(path string, readOnly bool) (*DB, error) {
	if err := ensureDLL(); err != nil {
		return nil, err
	}
	cpath, err := syscall.BytePtrFromString(path)
	if err != nil {
		return nil, err
	}
	flags := uintptr(sqliteOpenRW | sqliteOpenCreate | sqliteOpenFullMx)
	if readOnly {
		flags = uintptr(sqliteOpenRO | sqliteOpenFullMx)
	}
	var handle uintptr
	r, _, _ := procOpenV2.Call(uintptr(unsafe.Pointer(cpath)), uintptr(unsafe.Pointer(&handle)), flags, 0)
	s := &DB{db: handle, readOnly: readOnly}
	if r != sqliteOK {
		msg := s.errmsg()
		if handle != 0 {
			procCloseV2.Call(handle)
			s.db = 0
		}
		return nil, fmt.Errorf("sqlite3_open_v2 rc=%d (%s): %s", r, path, msg)
	}
	procBusyTimeout.Call(s.db, 15000)
	cachePragma := "PRAGMA cache_size=-1500"
	if readOnly {
		cachePragma = "PRAGMA cache_size=-1000"
	}
	// Wave 76 Area E P1-1: Honor negative TI_SQLITE_CACHE_KB (e.g. -500 for ti-mcp stdio)
	// without changing ti-core.exe defaults.
	if envCache := strings.TrimSpace(os.Getenv("TI_SQLITE_CACHE_KB")); envCache != "" {
		if kb, perr := strconv.Atoi(envCache); perr == nil && kb < 0 {
			cachePragma = fmt.Sprintf("PRAGMA cache_size=%d", kb)
		}
	}
	pragmas := []string{
		cachePragma,
		"PRAGMA temp_store=DEFAULT",
		"PRAGMA mmap_size=0",
	}
	if !readOnly {
		pragmas = append(pragmas,
			"PRAGMA journal_mode=WAL",
			"PRAGMA synchronous=NORMAL",
			"PRAGMA wal_autocheckpoint=1000",
			"PRAGMA journal_size_limit=8388608",
		)
	}
	for _, pr := range pragmas {
		if err := s.Exec(pr); err != nil {
			// Ignore readonly journal_mode error on immutable files if any
			if readOnly {
				continue
			}
			s.Close()
			return nil, err
		}
	}
	return s, nil
}

// ptrFromUintptr converts a C-allocated address returned by a DLL Proc.Call
// into *byte. SQLite owns the pointed-to memory (outside Go's GC heap), so
// this avoids go vet's unsafeptr false positive cleanly.
//go:nosplit
func ptrFromUintptr(addr uintptr) *byte {
	return *(**byte)(unsafe.Pointer(&addr))
}

func (s *DB) errmsg() string {
	if s.db == 0 || procErrmsg == nil {
		return "?"
	}
	r, _, _ := procErrmsg.Call(s.db)
	if r == 0 {
		return "?"
	}
	p := ptrFromUintptr(r)
	n := 0
	for unsafe.Slice(p, n+1)[n] != 0 {
		n++
	}
	return string(unsafe.Slice(p, n))
}

// CheckpointPassive runs a non-blocking WAL PASSIVE checkpoint on idle exit
// so concurrent readers are never stalled.
func (s *DB) CheckpointPassive() error {
	s.mu.Lock()
	defer s.mu.Unlock()
	if s.db == 0 || s.readOnly {
		return nil
	}
	return s.ExecLocked("PRAGMA wal_checkpoint(PASSIVE)")
}

// CheckpointTruncate runs a best-effort WAL TRUNCATE checkpoint to reclaim WAL disk space.
func (s *DB) CheckpointTruncate() error {
	s.mu.Lock()
	defer s.mu.Unlock()
	if s.db == 0 || s.readOnly {
		return nil
	}
	return s.ExecLocked("PRAGMA wal_checkpoint(TRUNCATE)")
}

func (s *DB) Close() {
	s.mu.Lock()
	defer s.mu.Unlock()
	if s.db != 0 {
		if !s.readOnly {
			// Lower busy_timeout briefly so clean shutdown never stalls if another
			// reader is active, while still truncating WAL to 0 bytes when idle.
			procBusyTimeout.Call(s.db, 250)
			_ = s.ExecLocked("PRAGMA wal_checkpoint(TRUNCATE)")
		}
		procCloseV2.Call(s.db)
		s.db = 0
	}
}

func (s *DB) Lock()   { s.mu.Lock() }
func (s *DB) Unlock() { s.mu.Unlock() }

// ChangeToken returns a cheap (total_changes, data_version) fingerprint that
// changes whenever this connection writes (total_changes) or any other
// connection commits (PRAGMA data_version). Callers use it to detect that a
// cached read is older than the last write.
func (s *DB) ChangeToken() (int64, int64) {
	var tc, dv int64
	_ = s.Query("SELECT total_changes()", func(st *Stmt) error {
		tc = st.ColumnInt64(0)
		return nil
	})
	_ = s.Query("PRAGMA data_version", func(st *Stmt) error {
		dv = st.ColumnInt64(0)
		return nil
	})
	return tc, dv
}

func (s *DB) Exec(sqlText string) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	return s.ExecLocked(sqlText)
}

func (s *DB) ExecLocked(sqlText string) error {
	if s.db == 0 {
		return fmt.Errorf("sqlite db is closed")
	}
	cs, err := syscall.BytePtrFromString(sqlText)
	if err != nil {
		return err
	}
	r, _, _ := procExec.Call(s.db, uintptr(unsafe.Pointer(cs)), 0, 0, 0)
	if r != sqliteOK {
		return fmt.Errorf("exec rc=%d: %s", r, s.errmsg())
	}
	return nil
}

func (s *DB) PrepareLocked(sqlText string) (*Stmt, error) {
	if s.db == 0 {
		return nil, fmt.Errorf("sqlite db is closed")
	}
	cs, err := syscall.BytePtrFromString(sqlText)
	if err != nil {
		return nil, err
	}
	var stmt uintptr
	r, _, _ := procPrepareV2.Call(s.db, uintptr(unsafe.Pointer(cs)), ^uintptr(0), uintptr(unsafe.Pointer(&stmt)), 0)
	if r != sqliteOK {
		return nil, fmt.Errorf("prepare rc=%d: %s (sql=%.80s)", r, s.errmsg(), sqlText)
	}
	return &Stmt{stmt: stmt, db: s}, nil
}

// Query acquires the DB mutex, prepares and executes sqlText with args, calls fn per row, and finalizes.
func (s *DB) Query(sqlText string, fn func(*Stmt) error, args ...any) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	st, err := s.PrepareLocked(sqlText)
	if err != nil {
		return err
	}
	defer st.Finalize()
	if err := st.BindAll(args...); err != nil {
		return err
	}
	for {
		hasRow, err := st.Step()
		if err != nil {
			return err
		}
		if !hasRow {
			break
		}
		if err := fn(st); err != nil {
			return err
		}
	}
	return nil
}

// ExecArgs executes an INSERT/UPDATE/DELETE statement with positional bindings under DB lock.
func (s *DB) ExecArgs(sqlText string, args ...any) (int64, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	st, err := s.PrepareLocked(sqlText)
	if err != nil {
		return 0, err
	}
	defer st.Finalize()
	if err := st.BindAll(args...); err != nil {
		return 0, err
	}
	if _, err := st.Step(); err != nil {
		return 0, err
	}
	n, _, _ := procChanges.Call(s.db)
	return int64(n), nil
}

type Stmt struct {
	stmt uintptr
	db   *DB
}

func (st *Stmt) BindNull(idx int) error {
	r, _, _ := procBindNull.Call(st.stmt, uintptr(idx))
	if r != sqliteOK {
		return fmt.Errorf("bind_null rc=%d: %s", r, st.db.errmsg())
	}
	return nil
}

func (st *Stmt) BindText(idx int, val string) error {
	b := []byte(val)
	var p uintptr
	if len(b) > 0 {
		p = uintptr(unsafe.Pointer(&b[0]))
	} else {
		var zero byte
		p = uintptr(unsafe.Pointer(&zero))
	}
	r, _, _ := procBindText.Call(st.stmt, uintptr(idx), p, uintptr(len(b)), sqliteTransient)
	if r != sqliteOK {
		return fmt.Errorf("bind_text rc=%d: %s", r, st.db.errmsg())
	}
	return nil
}

func (st *Stmt) BindInt64(idx int, val int64) error {
	r, _, _ := procBindInt64.Call(st.stmt, uintptr(idx), uintptr(val))
	if r != sqliteOK {
		return fmt.Errorf("bind_int64 rc=%d: %s", r, st.db.errmsg())
	}
	return nil
}

func (st *Stmt) BindBlob(idx int, b []byte) error {
	var p uintptr
	if len(b) > 0 {
		p = uintptr(unsafe.Pointer(&b[0]))
	} else {
		var zero byte
		p = uintptr(unsafe.Pointer(&zero))
	}
	r, _, _ := procBindBlob.Call(st.stmt, uintptr(idx), p, uintptr(len(b)), sqliteTransient)
	if r != sqliteOK {
		return fmt.Errorf("bind_blob rc=%d: %s", r, st.db.errmsg())
	}
	return nil
}

func (st *Stmt) BindAll(args ...any) error {
	for i, a := range args {
		pos := i + 1
		switch v := a.(type) {
		case nil:
			if err := st.BindNull(pos); err != nil {
				return err
			}
		case string:
			if err := st.BindText(pos, v); err != nil {
				return err
			}
		case int:
			if err := st.BindInt64(pos, int64(v)); err != nil {
				return err
			}
		case int64:
			if err := st.BindInt64(pos, v); err != nil {
				return err
			}
		case bool:
			iv := int64(0)
			if v {
				iv = 1
			}
			if err := st.BindInt64(pos, iv); err != nil {
				return err
			}
		case []byte:
			if v == nil {
				if err := st.BindNull(pos); err != nil {
					return err
				}
			} else if err := st.BindBlob(pos, v); err != nil {
				return err
			}
		default:
			if err := st.BindText(pos, fmt.Sprint(v)); err != nil {
				return err
			}
		}
	}
	return nil
}

func (st *Stmt) Step() (bool, error) {
	r, _, _ := procStep.Call(st.stmt)
	if r == sqliteRow {
		return true, nil
	}
	if r == sqliteDone {
		return false, nil
	}
	return false, fmt.Errorf("step rc=%d: %s", r, st.db.errmsg())
}

func (st *Stmt) Reset() {
	procReset.Call(st.stmt)
	procClearBind.Call(st.stmt)
}

func (st *Stmt) Finalize() {
	if st.stmt != 0 {
		procFinalize.Call(st.stmt)
		st.stmt = 0
	}
}

func (st *Stmt) ColumnIsNull(col int) bool {
	r, _, _ := procColumnType.Call(st.stmt, uintptr(col))
	return r == 5 // SQLITE_NULL
}

func (st *Stmt) ColumnText(col int) string {
	r, _, _ := procColumnText.Call(st.stmt, uintptr(col))
	n, _, _ := procColumnBytes.Call(st.stmt, uintptr(col))
	if r == 0 || n == 0 {
		return ""
	}
	return string(unsafe.Slice(ptrFromUintptr(r), int(n)))
}

func (st *Stmt) ColumnInt64(col int) int64 {
	r, _, _ := procColumnInt64.Call(st.stmt, uintptr(col))
	return int64(r)
}

func (st *Stmt) ColumnBlobCopy(col int) []byte {
	r, _, _ := procColumnBlob.Call(st.stmt, uintptr(col))
	n, _, _ := procColumnBytes.Call(st.stmt, uintptr(col))
	if r == 0 || n == 0 {
		return nil
	}
	out := make([]byte, int(n))
	copy(out, unsafe.Slice(ptrFromUintptr(r), int(n)))
	return out
}
