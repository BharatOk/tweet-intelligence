//go:build !windows

package httpapi

import "os/exec"

func hideBackupCmdWindow(_ *exec.Cmd) {}
