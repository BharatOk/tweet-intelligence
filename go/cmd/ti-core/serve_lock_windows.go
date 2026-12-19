//go:build windows && !ti_mcp

package main

import (
	"fmt"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"syscall"
)

type serveLock struct {
	handle syscall.Handle
	path   string
	pid    int
}

// acquireServeLock opens an OS-exclusive lockfile (shareMode=0) for the given
// dataDir and port. Windows automatically releases the handle if the process
// exits or crashes, so a lockfile left behind by a dead process never blocks a
// restart: OPEN_ALWAYS succeeds and the dead PID is overwritten atomically.
// Returns (lock, true, nil) on acquisition or (nil, false, nil) if another
// live ti-core serve instance currently holds the lock.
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
	// Overwrite any stale PID atomically from the holder's point of view:
	// truncate first so a shorter PID never leaves trailing bytes.
	pid := os.Getpid()
	_, _ = syscall.SetFilePointer(h, 0, nil, syscall.FILE_BEGIN)
	_ = syscall.SetEndOfFile(h)
	var written uint32
	_ = syscall.WriteFile(h, []byte(strconv.Itoa(pid)+"\n"), &written, nil)
	return &serveLock{handle: h, path: lockPath, pid: pid}, true, nil
}

func (l *serveLock) Release() {
	if l == nil || l.handle == 0 || l.handle == syscall.InvalidHandle {
		return
	}
	_ = syscall.CloseHandle(l.handle)
	l.handle = 0
	if l.path != "" && l.pid != 0 {
		removeLockIfOwned(l.path, l.pid)
	}
}

// removeLockIfOwned deletes the lockfile only when it still names our PID, so a
// racing successor that reclaimed the file is never deleted by the old holder.
func removeLockIfOwned(path string, pid int) {
	b, err := os.ReadFile(path)
	if err != nil {
		return
	}
	if strings.TrimSpace(string(b)) != strconv.Itoa(pid) {
		return
	}
	_ = os.Remove(path)
}
