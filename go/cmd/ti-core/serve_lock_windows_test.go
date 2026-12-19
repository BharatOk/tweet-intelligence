//go:build windows && !ti_mcp

package main

import (
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"syscall"
	"testing"
)

// Mega-Wave 115: a lockfile left behind by a killed ti-core serve (dead PID)
// must be reclaimed atomically by the next instance.
func TestWave115ServeLockReclaimsStalePIDFile(t *testing.T) {
	dir := t.TempDir()
	path := filepath.Join(dir, "ti-core-serve-3010.lock")
	if err := os.WriteFile(path, []byte("999999\n"), 0o644); err != nil {
		t.Fatal(err)
	}
	l, ok, err := acquireServeLock(dir, 3010)
	if err != nil || !ok {
		t.Fatalf("stale lock must be reclaimed: ok=%v err=%v", ok, err)
	}
	_, _ = syscall.SetFilePointer(l.handle, 0, nil, syscall.FILE_BEGIN)
	buf := make([]byte, 32)
	var n uint32
	_ = syscall.ReadFile(l.handle, buf, &n, nil)
	if got := strings.TrimSpace(string(buf[:n])); got != strconv.Itoa(os.Getpid()) {
		t.Fatalf("stale PID not overwritten: %q", got)
	}
	l.Release()
	if _, err := os.Stat(path); !os.IsNotExist(err) {
		t.Fatal("lockfile must be removed on release")
	}
}

func TestWave115ServeLockSecondInstanceRejected(t *testing.T) {
	dir := t.TempDir()
	l1, ok, err := acquireServeLock(dir, 3010)
	if err != nil || !ok {
		t.Fatalf("first acquire: ok=%v err=%v", ok, err)
	}
	defer l1.Release()
	if _, ok2, err2 := acquireServeLock(dir, 3010); err2 != nil || ok2 {
		t.Fatalf("second acquire must be rejected while the first is live: ok=%v err=%v", ok2, err2)
	}
}

func TestWave115LockRemovalOnlyOwnPID(t *testing.T) {
	path := filepath.Join(t.TempDir(), "lock")
	if err := os.WriteFile(path, []byte("4242\n"), 0o644); err != nil {
		t.Fatal(err)
	}
	removeLockIfOwned(path, 9999)
	if _, err := os.Stat(path); err != nil {
		t.Fatal("must not delete a successor's lockfile")
	}
	removeLockIfOwned(path, 4242)
	if _, err := os.Stat(path); !os.IsNotExist(err) {
		t.Fatal("must delete its own lockfile")
	}
}
