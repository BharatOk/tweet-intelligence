//go:build !windows

package youtube

import "os/exec"

func hideYtDlpWindow(cmd *exec.Cmd) {}
