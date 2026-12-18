//go:build windows

package llm

import (
	"bytes"
	"context"
	"os/exec"
	"strings"
	"testing"
	"time"
)

func TestWave73RunCmdInJobSpawnsAndCleansUp(t *testing.T) {
	// 1. Normal fast child command succeeds cleanly and captures output.
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	cmd := exec.Command("cmd.exe", "/c", "echo w73_job_ok")
	var stdout bytes.Buffer
	cmd.Stdout = &stdout
	if err := runCmdInJob(ctx, cmd); err != nil {
		t.Fatalf("runCmdInJob normal exit error: %v", err)
	}
	if !strings.Contains(stdout.String(), "w73_job_ok") {
		t.Fatalf("unexpected stdout: %q", stdout.String())
	}

	// 2. Long-running child process tree is terminated cleanly when context expires.
	shortCtx, shortCancel := context.WithTimeout(context.Background(), 200*time.Millisecond)
	defer shortCancel()
	slowCmd := exec.Command("cmd.exe", "/c", "ping -n 30 127.0.0.1 >nul")
	t0 := time.Now()
	err := runCmdInJob(shortCtx, slowCmd)
	elapsed := time.Since(t0)
	if err == nil {
		t.Fatalf("expected deadline error for long-running job child, got nil")
	}
	if elapsed > 4*time.Second {
		t.Fatalf("runCmdInJob did not terminate child tree promptly: elapsed=%v err=%v", elapsed, err)
	}
}
