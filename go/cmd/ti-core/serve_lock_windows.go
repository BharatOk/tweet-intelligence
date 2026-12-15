//go:build windows && !ti_mcp

package main

import (
	"fmt"
	"os"
	"path/filepath"
	"strconv"
	"syscall"
)

type serveLock struct {
	handle syscall.Handle
	path   string
}

// acquireServeLock opens an OS-exclusive lockfile (shareMode=0) for the given
// dataDir and port. Windows automatically releases the handle if the process
// exits or crashes, so stale lockfiles can never block restarts.
// Returns (lock, true, nil) on acquisition or (nil, false, nil) if another
// ti-core serve instance currently holds the lock.
func acquireServeLock(dataDir string, port int) (*serveLock, bool, error) {
	if port <= 0 {
		return &serveLock{}, true, nil
	}
	if err := os.MkdirAll(dataDir, 0o755); err != nil {
		return nil, false, err
	}
	lockPath := filepath.Join(dataDir, fmt.Sprintf("ti-core-serve-%d.lock", port))
	p, err := syscall.UTF16PtrFromString(lockPath)
	if err != nil {
		return nil, false, err
	}
	h, err := syscall.CreateFile(
		p,
		syscall.GENERIC_READ|syscall.GENERIC_WRITE,
		0, // exclusive: no concurrent read/write/delete share
		nil,
		syscall.OPEN_ALWAYS,
		syscall.FILE_ATTRIBUTE_NORMAL,
		0,
	)
	if err != nil {
		if errno, ok := err.(syscall.Errno); ok && (errno == 32 || errno == 33) {
			// ERROR_SHARING_VIOLATION (32) or ERROR_LOCK_VIOLATION (33)
			return nil, false, nil
		}
		return nil, false, err
	}
	// Best-effort write PID for diagnostics.
	pidBytes := []byte(strconv.Itoa(os.Getpid()) + "\n")
	var written uint32
	_ = syscall.WriteFile(h, pidBytes, &written, nil)
	return &serveLock{handle: h, path: lockPath}, true, nil
}

func (l *serveLock) Release() {
	if l == nil || l.handle == 0 || l.handle == syscall.InvalidHandle {
		return
	}
	_ = syscall.CloseHandle(l.handle)
	l.handle = 0
	if l.path != "" {
		_ = os.Remove(l.path)
	}
}
