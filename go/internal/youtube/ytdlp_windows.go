//go:build windows

package youtube

import (
	"os/exec"
	"syscall"
)

func hideYtDlpWindow(cmd *exec.Cmd) {
	cmd.SysProcAttr = &syscall.SysProcAttr{
		CreationFlags: 0x08000000, // CREATE_NO_WINDOW (D-123)
		HideWindow:    true,
	}
}
