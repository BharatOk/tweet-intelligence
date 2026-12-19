//go:build !ti_mcp

package httpapi

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"sort"
	"strings"
	"time"

	"tweet-intelligence/internal/sqlite"
)

// ErrInsufficientDiskSpace marks disk-guard refusals so handlers can map them
// to 507 instead of a generic 500.
var ErrInsufficientDiskSpace = errors.New("insufficient disk space")

const (
	backupRetentionKeep   = 7
	backupMinFreeBytes    = 512 << 20 // 512 MiB floor
	backupMinFreeMultiple = 3         // free >= 3x source DB size
)

var backupVerifyTables = []string{"tweets", "articles", "threads", "transcripts", "videos", "youtube_channels", "runs", "authors", "errors", "watchlist", "tweet_media", "pins", "linkedin_posts", "linkedin_media", "extra_vecs", "fts", "chunk_meta", "tweet_media_fts", "settings"}

// RunVerifiedBackup creates a WAL-safe SQLite backup via VACUUM INTO, verifies
// it (PRAGMA integrity_check + per-table row counts), writes
// last_verified_backup.json, and prunes to the newest 7 ti_backup_*.sqlite
// files. The disk guard requires free space >= max(3x DB size, 512 MiB).
func RunVerifiedBackup(db *sqlite.DB, dataDir string) (map[string]any, error) {
	if db == nil {
		return nil, fmt.Errorf("backup: database not open")
	}
	srcPath := filepath.Join(dataDir, "ti.sqlite")
	var srcSize int64
	if st, err := os.Stat(srcPath); err == nil {
		srcSize = st.Size()
	}
	var walSize int64
	if st, err := os.Stat(srcPath + "-wal"); err == nil {
		walSize = st.Size()
	}
	effectiveSize := srcSize + walSize
	required := int64(backupMinFreeBytes)
	if need := int64(backupMinFreeMultiple) * effectiveSize; need > required {
		required = need
	}
	free := diskFreeBytes(dataDir)
	if free <= 0 {
		return nil, fmt.Errorf("%w: could not verify free disk space (got %d bytes)", ErrInsufficientDiskSpace, free)
	}
	if free < required {
		return nil, fmt.Errorf("%w: free %d bytes < required %d bytes (3x DB %d + 512MiB floor)", ErrInsufficientDiskSpace, free, required, effectiveSize)
	}

	backupDir := filepath.Join(dataDir, "backups")
	if err := os.MkdirAll(backupDir, 0o755); err != nil {
		return nil, err
	}
	now := time.Now().UTC()
	stamp := now.Format("20060102_150405")
	dst := filepath.Join(backupDir, fmt.Sprintf("ti_backup_%s.sqlite", stamp))
	// Unique suffix if a same-second backup already exists.
	for i := 1; ; i++ {
		if _, err := os.Stat(dst); os.IsNotExist(err) {
			break
		}
		dst = filepath.Join(backupDir, fmt.Sprintf("ti_backup_%s_%d.sqlite", stamp, i))
	}
	// Capture live row-count floor before VACUUM INTO so a truncated backup
	// can never pass verification silently.
	liveTables := map[string]bool{}
	_ = db.Query("SELECT name FROM sqlite_master WHERE type IN ('table','view')", func(st *sqlite.Stmt) error {
		liveTables[st.ColumnText(0)] = true
		return nil
	})
	liveCounts := map[string]int64{}
	for _, t := range backupVerifyTables {
		if !liveTables[t] {
			continue
		}
		var c int64
		if qerr := db.Query("SELECT COUNT(*) FROM "+t, func(st *sqlite.Stmt) error { c = st.ColumnInt64(0); return nil }); qerr != nil {
			return nil, fmt.Errorf("live db count query failed for existing table %s: %w", t, qerr)
		}
		liveCounts[t] = c
	}
	tmpDst := dst + ".tmp"
	cleanupTmp := func() {
		_ = os.Remove(tmpDst)
		_ = os.Remove(tmpDst + "-journal")
		_ = os.Remove(tmpDst + "-wal")
		_ = os.Remove(tmpDst + "-shm")
	}
	cleanupTmp()
	sqlDst := strings.ReplaceAll(tmpDst, "'", "''")
	if err := db.Exec("VACUUM INTO '" + sqlDst + "'"); err != nil {
		cleanupTmp()
		return nil, fmt.Errorf("VACUUM INTO failed: %w", err)
	}

	// Scrub plaintext API keys/secrets from settings inside the temporary backup
	// and VACUUM so no residual secret bytes remain on freed SQLite pages.
	secretsScrubbed, err := scrubBackupSecretsFile(tmpDst)
	if err != nil {
		cleanupTmp()
		return nil, fmt.Errorf("backup secret scrub failed: %w", err)
	}

	// Verify the temporary copy on its own read-only connection BEFORE atomic rename.
	vdb, err := sqlite.Open(tmpDst, true)
	if err != nil {
		cleanupTmp()
		return nil, fmt.Errorf("verify open failed: %w", err)
	}
	integrity := ""
	_ = vdb.Query("PRAGMA integrity_check", func(st *sqlite.Stmt) error {
		integrity = st.ColumnText(0)
		return nil
	})
	counts := map[string]int64{}
	var verifyErr error
	for _, t := range backupVerifyTables {
		var c int64
		if qerr := vdb.Query("SELECT COUNT(*) FROM "+t, func(st *sqlite.Stmt) error { c = st.ColumnInt64(0); return nil }); qerr == nil {
			counts[t] = c
		} else if _, hadLive := liveCounts[t]; hadLive {
			verifyErr = fmt.Errorf("backup verify query failed for table %s: %w", t, qerr)
			break
		}
	}
	vdb.Close()
	if verifyErr != nil {
		cleanupTmp()
		return nil, verifyErr
	}
	if !strings.EqualFold(integrity, "ok") {
		cleanupTmp()
		return nil, fmt.Errorf("backup integrity_check = %q, want ok", integrity)
	}
	for t, want := range liveCounts {
		if got := counts[t]; got < want {
			cleanupTmp()
			return nil, fmt.Errorf("backup table %s row count %d < live %d", t, got, want)
		}
	}

	if err := os.Rename(tmpDst, dst); err != nil {
		cleanupTmp()
		return nil, fmt.Errorf("atomic backup rename failed: %w", err)
	}
	var sizeBytes int64
	if st, err := os.Stat(dst); err == nil {
		sizeBytes = st.Size()
	}
	absDst := dst
	if a, aerr := filepath.Abs(dst); aerr == nil && a != "" {
		absDst = a
	}
	nowISO := now.Format(time.RFC3339)
	record := map[string]any{
		"path":              absDst,
		"backup_file":       absDst,
		"created_at":        nowISO,
		"verified_at":       nowISO,
		"last_verified_at":  nowISO,
		"size_bytes":        sizeBytes,
		"source_size_bytes": effectiveSize,
		"integrity_check":   integrity,
		"verified":          true,
		"secrets_scrubbed":  secretsScrubbed,
		"tables":            counts,
	}
	b, merr := json.MarshalIndent(record, "", "  ")
	if merr != nil {
		return nil, fmt.Errorf("backup metadata marshal failed: %w", merr)
	}
	metaPath := filepath.Join(backupDir, "last_verified_backup.json")
	tmpPath := metaPath + ".tmp"
	if werr := os.WriteFile(tmpPath, b, 0o644); werr != nil {
		return nil, fmt.Errorf("backup metadata write failed: %w", werr)
	}
	if rerr := os.Rename(tmpPath, metaPath); rerr != nil {
		_ = os.Remove(tmpPath)
		return nil, fmt.Errorf("backup metadata rename failed: %w", rerr)
	}

	pruned := pruneBackups(backupDir, backupRetentionKeep)

	record["pruned"] = pruned
	record["retained"] = backupRetentionKeep
	record["free_bytes_before"] = free
	return record, nil
}

// EnsureDailyBackupTask registers (idempotently, -Force) the daily
// \TweetIntelDailyBackup task: ti-core.exe backup at 03:30 local daily,
// StartWhenAvailable so a missed run fires at next logon/wake. The task runs
// the binary on demand only — zero idle footprint between runs.
func EnsureDailyBackupTask(exePath, dataDir string) error {
	if exePath == "" {
		exe, err := os.Executable()
		if err != nil {
			return err
		}
		exePath = exe
	}
	workDir := filepath.Dir(filepath.Dir(exePath))
	bridgeExe := filepath.Join(filepath.Dir(exePath), "ti-bridge.exe")
	logPath := filepath.Join(workDir, "data", "task-logs", "daily_backup.log")
	script := `$exe=$env:TI_BACKUP_EXE; $dd=$env:TI_BACKUP_DATADIR; $wd=$env:TI_BACKUP_WORKDIR; $bridge=$env:TI_BACKUP_BRIDGE; $lp=$env:TI_BACKUP_LOG; ` +
		`$arg = '--exec-hidden --timeout 15m --workdir "' + $wd + '" --log "' + $lp + '" -- "' + $exe + '" reconcile-db -data-dir "' + $dd + '" --then "' + $exe + '" backup -data-dir "' + $dd + '" -no-register-task'; ` +
		`$action=New-ScheduledTaskAction -Execute $bridge -Argument $arg -WorkingDirectory $wd; ` +
		`$trigger=New-ScheduledTaskTrigger -Daily -At 3:30AM; ` +
		`$settings=New-ScheduledTaskSettingsSet -Hidden -StartWhenAvailable -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 18); ` +
		`$principal=New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive; ` +
		`Register-ScheduledTask -TaskName 'TweetIntelDailyBackup' -TaskPath '\' -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Force | Out-Null`
	cmd := exec.Command("powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script)
	hideBackupCmdWindow(cmd)
	cmd.Env = append(os.Environ(),
		"TI_BACKUP_EXE="+exePath, "TI_BACKUP_DATADIR="+dataDir, "TI_BACKUP_WORKDIR="+workDir,
		"TI_BACKUP_BRIDGE="+bridgeExe, "TI_BACKUP_LOG="+logPath)
	out, err := cmd.CombinedOutput()
	if err != nil {
		return fmt.Errorf("register scheduled task: %v: %s", err, strings.TrimSpace(string(out)))
	}
	return nil
}

// pruneBackups deletes ti_backup_*.sqlite files beyond the newest keep ones
// (plus their -wal/-shm sidecars), and removes orphan sidecars whose main
// backup file is gone. Returns deleted paths.
func pruneBackups(backupDir string, keep int) []string {
	entries, err := os.ReadDir(backupDir)
	if err != nil {
		return []string{}
	}
	type cand struct {
		name string
		path string
		mod  time.Time
	}
	var cands []cand
	present := map[string]bool{}
	var pruned []string
	for _, e := range entries {
		if e.IsDir() {
			continue
		}
		name := e.Name()
		// Remove any interrupted .tmp backup files or sidecars.
		if strings.HasPrefix(name, "ti_backup_") && (strings.Contains(name, ".sqlite.tmp")) {
			p := filepath.Join(backupDir, name)
			if rerr := os.Remove(p); rerr == nil {
				pruned = append(pruned, p)
			}
			continue
		}
		if strings.HasPrefix(name, "ti_backup_") && strings.HasSuffix(name, ".sqlite") {
			p := filepath.Join(backupDir, name)
			// A ti_backup_*.sqlite with a hot -journal is an interrupted/corrupt partial backup; remove both.
			if _, jerr := os.Stat(p + "-journal"); jerr == nil {
				_ = os.Remove(p + "-journal")
				if rerr := os.Remove(p); rerr == nil {
					pruned = append(pruned, p)
				}
				continue
			}
			if info, ierr := e.Info(); ierr == nil {
				cands = append(cands, cand{name: name, path: p, mod: info.ModTime()})
			}
			present[name] = true
		}
	}
	sort.Slice(cands, func(i, j int) bool {
		if cands[i].name != cands[j].name {
			return cands[i].name > cands[j].name
		}
		return cands[i].mod.After(cands[j].mod)
	})
	for i, c := range cands {
		if i < keep {
			continue
		}
		if rerr := os.Remove(c.path); rerr == nil {
			pruned = append(pruned, c.path)
			_ = os.Remove(c.path + "-wal")
			_ = os.Remove(c.path + "-shm")
		}
	}
	// Orphan sidecars (main file already gone, e.g. an interrupted copy).
	for _, e := range entries {
		if e.IsDir() {
			continue
		}
		name := e.Name()
		for _, suf := range []string{"-wal", "-shm", "-journal"} {
			if strings.HasPrefix(name, "ti_backup_") && strings.HasSuffix(name, suf) {
				main := strings.TrimSuffix(name, suf)
				if !present[main] {
					p := filepath.Join(backupDir, name)
					if rerr := os.Remove(p); rerr == nil {
						pruned = append(pruned, p)
					}
				}
			}
		}
	}
	if pruned == nil {
		pruned = []string{}
	}
	return pruned
}

func isSensitiveSettingKey(k string) bool {
	l := strings.ToLower(strings.TrimSpace(k))
	for _, tok := range []string{"api_key", "apikey", "secret", "token", "password"} {
		if strings.Contains(l, tok) {
			return true
		}
	}
	return false
}

func scrubJSONValue(v any) (any, bool) {
	switch x := v.(type) {
	case map[string]any:
		changed := false
		for k, val := range x {
			if isSensitiveSettingKey(k) {
				if s, ok := val.(string); ok && strings.TrimSpace(s) != "" {
					x[k] = ""
					changed = true
				}
				continue
			}
			if nv, ch := scrubJSONValue(val); ch {
				x[k] = nv
				changed = true
			}
		}
		return x, changed
	case []any:
		changed := false
		for i, item := range x {
			if nv, ch := scrubJSONValue(item); ch {
				x[i] = nv
				changed = true
			}
		}
		return x, changed
	default:
		return v, false
	}
}

func scrubBackupSecretsFile(path string) (int64, error) {
	sdb, err := sqlite.Open(path, false)
	if err != nil {
		return 0, err
	}
	defer func() {
		// Wave 70 P1-3: switch backup out of WAL mode before closing and remove sidecars
		// so every backup is a clean standalone .sqlite file.
		_ = sdb.Exec("PRAGMA wal_checkpoint(TRUNCATE)")
		_ = sdb.Exec("PRAGMA journal_mode=DELETE")
		sdb.Close()
		_ = os.Remove(path + "-wal")
		_ = os.Remove(path + "-shm")
		_ = os.Remove(path + "-journal")
	}()

	hasSettings := false
	_ = sdb.Query("SELECT 1 FROM sqlite_master WHERE type='table' AND name='settings' LIMIT 1", func(st *sqlite.Stmt) error {
		hasSettings = true
		return nil
	})
	if !hasSettings {
		return 0, nil
	}

	type kv struct {
		key string
		val string
	}
	var rows []kv
	if err := sdb.Query("SELECT key, COALESCE(value_json,'') FROM settings", func(st *sqlite.Stmt) error {
		rows = append(rows, kv{key: st.ColumnText(0), val: st.ColumnText(1)})
		return nil
	}); err != nil {
		return 0, err
	}

	var scrubbed int64
	for _, r := range rows {
		if isSensitiveSettingKey(r.key) {
			if strings.TrimSpace(r.val) != "" {
				if _, err := sdb.ExecArgs("UPDATE settings SET value_json='' WHERE key=?", r.key); err != nil {
					return scrubbed, err
				}
				scrubbed++
			}
			continue
		}
		trimmed := strings.TrimSpace(r.val)
		if len(trimmed) > 1 && (trimmed[0] == '{' || trimmed[0] == '[') {
			var parsed any
			if json.Unmarshal([]byte(trimmed), &parsed) == nil {
				if cleaned, changed := scrubJSONValue(parsed); changed {
					if b, merr := json.Marshal(cleaned); merr == nil {
						if _, err := sdb.ExecArgs("UPDATE settings SET value_json=? WHERE key=?", string(b), r.key); err != nil {
							return scrubbed, err
						}
						scrubbed++
					}
				}
			}
		}
	}
	if scrubbed > 0 {
		// Reclaim and wipe freed B-tree pages so raw backup bytes contain zero secret residue.
		if err := sdb.Exec("VACUUM"); err != nil {
			return scrubbed, err
		}
	}
	return scrubbed, nil
}
