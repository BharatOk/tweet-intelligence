//go:build windows

package llm

import (
	"context"
	"os/exec"
	"syscall"
	"time"
	"unsafe"
)

var (
	llmKernel32DLL                  = syscall.NewLazyDLL("kernel32.dll")
	llmProcCreateJobObjectW         = llmKernel32DLL.NewProc("CreateJobObjectW")
	llmProcSetInformationJobObject  = llmKernel32DLL.NewProc("SetInformationJobObject")
	llmProcAssignProcessToJobObject = llmKernel32DLL.NewProc("AssignProcessToJobObject")
	llmProcTerminateJobObject       = llmKernel32DLL.NewProc("TerminateJobObject")
	llmProcOpenProcess              = llmKernel32DLL.NewProc("OpenProcess")
)

const (
	llmJobObjectExtendedLimitInformation = 9
	llmJobObjectLimitKillOnJobClose      = 0x00002000
	llmProcessSetQuotaAndTerminate       = 0x0100 | 0x0001
)

type llmJobObjectBasicLimitInformation struct {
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

type llmIOCounters struct {
	ReadOperationCount  uint64
	WriteOperationCount uint64
	OtherOperationCount uint64
	ReadTransferCount   uint64
	WriteTransferCount  uint64
	OtherTransferCount  uint64
}

type llmJobObjectExtendedLimitInformationData struct {
	BasicLimitInformation llmJobObjectBasicLimitInformation
	IoInfo                llmIOCounters
	ProcessMemoryLimit    uintptr
	JobMemoryLimit        uintptr
	PeakProcessMemoryUsed uintptr
	PeakJobMemoryUsed     uintptr
}

// runCmdInJob executes a CLI subprocess (agy/opencode) completely windowless
// inside a Win32 Job Object with JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE so that
// timeouts or cancellations terminate the entire child process tree cleanly.
func runCmdInJob(ctx context.Context, cmd *exec.Cmd) error {
	if ctx == nil {
		ctx = context.Background()
	}
	var jobHandle syscall.Handle
	if jh, _, _ := llmProcCreateJobObjectW.Call(0, 0); jh != 0 {
		jobHandle = syscall.Handle(jh)
		var info llmJobObjectExtendedLimitInformationData
		info.BasicLimitInformation.LimitFlags = llmJobObjectLimitKillOnJobClose
		_, _, _ = llmProcSetInformationJobObject.Call(
			uintptr(jobHandle),
			llmJobObjectExtendedLimitInformation,
			uintptr(unsafe.Pointer(&info)),
			unsafe.Sizeof(info),
		)
	}
	jobClosed := false
	closeJob := func() {
		if jobHandle != 0 && !jobClosed {
			jobClosed = true
			_ = syscall.CloseHandle(jobHandle)
		}
	}
	defer closeJob()

	if cmd.SysProcAttr == nil {
		cmd.SysProcAttr = &syscall.SysProcAttr{
			HideWindow:    true,
			CreationFlags: 0x08000000, // CREATE_NO_WINDOW
		}
	} else {
		cmd.SysProcAttr.HideWindow = true
		cmd.SysProcAttr.CreationFlags |= 0x08000000
	}

	if err := cmd.Start(); err != nil {
		return err
	}
	if jobHandle != 0 && cmd.Process != nil {
		if hProc, _, _ := llmProcOpenProcess.Call(llmProcessSetQuotaAndTerminate, 0, uintptr(cmd.Process.Pid)); hProc != 0 {
			_, _, _ = llmProcAssignProcessToJobObject.Call(uintptr(jobHandle), hProc)
			_ = syscall.CloseHandle(syscall.Handle(hProc))
		}
	}

	done := make(chan error, 1)
	go func() {
		done <- cmd.Wait()
	}()

	select {
	case err := <-done:
		return err
	case <-ctx.Done():
		if jobHandle != 0 {
			_, _, _ = llmProcTerminateJobObject.Call(uintptr(jobHandle), 124)
			closeJob()
		}
		if cmd.Process != nil {
			_ = cmd.Process.Kill()
		}
		select {
		case <-done:
		case <-time.After(2 * time.Second):
		}
		return ctx.Err()
	}
}
