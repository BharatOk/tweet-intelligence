//go:build windows

package main

import "syscall"

// lowerProcessPriority drops batch subcommands to BELOW_NORMAL_PRIORITY_CLASS
// (0x00004000) so interactive HTTP/MCP requests never starve under CPU load.
func lowerProcessPriority() {
	kernel32 := syscall.NewLazyDLL("kernel32.dll")
	setPriorityClass := kernel32.NewProc("SetPriorityClass")
	getCurrentProcess := kernel32.NewProc("GetCurrentProcess")
	h, _, _ := getCurrentProcess.Call()
	_, _, _ = setPriorityClass.Call(h, 0x00004000)
}
