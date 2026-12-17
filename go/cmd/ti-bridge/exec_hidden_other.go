//go:build !windows

package main

import (
	"context"
	"errors"
	"fmt"
	"io"
	"os/exec"
	"time"
)

func runHiddenCommand(exe string, args []string, workDir string, out io.Writer, timeout time.Duration) (int, error) {
	if timeout <= 0 {
		timeout = 20 * time.Minute
	}
	ctx, cancel := context.WithTimeout(context.Background(), timeout)
	defer cancel()
	cmd := exec.CommandContext(ctx, exe, args...)
	if workDir != "" {
		cmd.Dir = workDir
	}
	cmd.Stdout = out
	cmd.Stderr = out
	err := cmd.Run()
	if ctx.Err() == context.DeadlineExceeded {
		return 124, fmt.Errorf("command timed out after %s", timeout)
	}
	if err == nil {
		return 0, nil
	}
	var exitErr *exec.ExitError
	if errors.As(err, &exitErr) {
		return exitErr.ExitCode(), err
	}
	return 1, err
}
