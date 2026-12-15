//go:build !windows

package main

import (
	"os"
	"syscall"
)

// parentAlive reports whether the spawning parent process is still running on Unix.
func parentAlive(ppid int) bool {
	if ppid <= 1 {
		return true
	}
	if os.Getppid() != ppid {
		return false
	}
	err := syscall.Kill(ppid, 0)
	return err == nil || err == syscall.EPERM
}
