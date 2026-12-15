//go:build windows

package main

import "syscall"

const (
	processQueryLimitedInformation = 0x1000
	stillActive                    = 259
	errAccessDenied                = syscall.Errno(5)
)

// parentAlive reports whether the spawning parent process is still running on Windows.
// Uses pure stdlib syscall so ti-mcp stays zero-bloat under -tags ti_mcp.
func parentAlive(ppid int) bool {
	if ppid <= 0 {
		return true
	}
	h, err := syscall.OpenProcess(processQueryLimitedInformation, false, uint32(ppid))
	if err != nil {
		// Access denied means the process still exists at a higher privilege level.
		return err == errAccessDenied
	}
	defer syscall.CloseHandle(h)
	var code uint32
	if err := syscall.GetExitCodeProcess(h, &code); err != nil {
		return false
	}
	return code == stillActive
}
