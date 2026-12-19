//go:build windows

package main

import (
	"errors"
	"fmt"
	"io"
	"os/exec"
	"syscall"
	"time"
	"unsafe"
)

var (
	kernel32DLL                  = syscall.NewLazyDLL("kernel32.dll")
	procCreateJobObjectW         = kernel32DLL.NewProc("CreateJobObjectW")
	procSetInformationJobObject  = kernel32DLL.NewProc("SetInformationJobObject")
	procAssignProcessToJobObject = kernel32DLL.NewProc("AssignProcessToJobObject")
	procTerminateJobObject       = kernel32DLL.NewProc("TerminateJobObject")
	procOpenProcess              = kernel32DLL.NewProc("OpenProcess")
)

const (
	jobObjectExtendedLimitInformation = 9
	jobObjectLimitKillOnJobClose      = 0x00002000
	processSetQuotaAndTerminate       = 0x0100 | 0x0001
)

type jobObjectBasicLimitInformation struct {
	PerProcessUserTimeLimit int64
	PerJobUserTimeLimit     int64
	LimitFlags              uint32
	MinimumWorkingSetSize   uintptr
	MaximumWorkingSetSize   uintptr
	ActiveProcessLimit      uint32
	Affinity                uintptr
	PriorityClass           uint32
	SchedulingClass         uint32
}

type ioCounters struct {
	ReadOperationCount  uint64
	WriteOperationCount uint64
	OtherOperationCount uint64
	ReadTransferCount   uint64
	WriteTransferCount  uint64
	OtherTransferCount  uint64
}

type jobObjectExtendedLimitInformationData struct {
	BasicLimitInformation jobObjectBasicLimitInformation
	IoInfo                ioCounters
	ProcessMemoryLimit    uintptr
	JobMemoryLimit        uintptr
	PeakProcessMemoryUsed uintptr
	PeakJobMemoryUsed     uintptr
}

// runHiddenCommand executes a child process completely windowless (CREATE_NO_WINDOW + HideWindow)
// inside a Win32 Job Object configured with JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE so that on timeout
// or exit the entire process tree is terminated cleanly with zero orphan grandchildren.
func runHiddenCommand(exe string, args []string, workDir string, out io.Writer, timeout time.Duration) (int, error) {
	var jobHandle syscall.Handle
	if jh, _, jerr := procCreateJobObjectW.Call(0, 0); jh != 0 {
		jobHandle = syscall.Handle(jh)
		var info jobObjectExtendedLimitInformationData
		info.BasicLimitInformation.LimitFlags = jobObjectLimitKillOnJobClose
		if r1, _, serr := procSetInformationJobObject.Call(
			uintptr(jobHandle),
			jobObjectExtendedLimitInformation,
			uintptr(unsafe.Pointer(&info)),
			unsafe.Sizeof(info),
		); r1 == 0 {
			_, _ = fmt.Fprintf(out, "[exec-hidden] SetInformationJobObject failed: %v\n", serr)
			_ = syscall.CloseHandle(jobHandle)
			jobHandle = 0
		}
	} else {
		_, _ = fmt.Fprintf(out, "[exec-hidden] CreateJobObjectW failed: %v\n", jerr)
	}
	jobClosed := false
	closeJob := func() {
		if jobHandle != 0 && !jobClosed {
			jobClosed = true
			_ = syscall.CloseHandle(jobHandle)
		}
	}
	defer closeJob()

	cmd := exec.Command(exe, args...)
	if workDir != "" {
		cmd.Dir = workDir
	}
	cmd.Stdout = out
	cmd.Stderr = out
	cmd.SysProcAttr = &syscall.SysProcAttr{
		HideWindow:    true,
		CreationFlags: 0x08000000, // CREATE_NO_WINDOW
	}
	if err := cmd.Start(); err != nil {
		return 1, fmt.Errorf("start %s: %w", exe, err)
	}
	if jobHandle != 0 && cmd.Process != nil {
		if hProc, _, oerr := procOpenProcess.Call(processSetQuotaAndTerminate, 0, uintptr(cmd.Process.Pid)); hProc != 0 {
			if r1, _, aerr := procAssignProcessToJobObject.Call(uintptr(jobHandle), hProc); r1 == 0 {
				_, _ = fmt.Fprintf(out, "[exec-hidden] AssignProcessToJobObject failed: %v\n", aerr)
			}
			_ = syscall.CloseHandle(syscall.Handle(hProc))
		} else {
			_, _ = fmt.Fprintf(out, "[exec-hidden] OpenProcess failed for Job assignment: %v\n", oerr)
		}
	}

	done := make(chan error, 1)
	go func() {
		done <- cmd.Wait()
	}()

	if timeout <= 0 {
		timeout = 20 * time.Minute
	}
	timer := time.NewTimer(timeout)
	defer timer.Stop()

	select {
	case err := <-done:
		if err == nil {
			return 0, nil
		}
		var exitErr *exec.ExitError
		if errors.As(err, &exitErr) {
			return exitErr.ExitCode(), err
		}
		return 1, err
	case <-timer.C:
		if jobHandle != 0 {
			_, _, _ = procTerminateJobObject.Call(uintptr(jobHandle), 124)
			closeJob()
		}
		if cmd.Process != nil {
			_ = cmd.Process.Kill()
		}
		select {
		case <-done:
		case <-time.After(2 * time.Second):
		}
		return 124, fmt.Errorf("command timed out after %s", timeout)
	}
}
