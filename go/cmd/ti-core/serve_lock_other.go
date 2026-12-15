//go:build !windows && !ti_mcp

package main

type serveLock struct{}

func acquireServeLock(dataDir string, port int) (*serveLock, bool, error) {
	return &serveLock{}, true, nil
}

func (l *serveLock) Release() {}
