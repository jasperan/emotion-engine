//go:build unix && !linux

package backend

import "os/exec"

// isolate gives the child its own process group, so its helpers can be stopped
// with it.
func isolate(cmd *exec.Cmd) { cmd.SysProcAttr = groupAttr() }
