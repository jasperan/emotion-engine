package backend

import (
	"os/exec"
	"syscall"
)

// isolate gives the child its own process group, so its helpers can be stopped
// with it, and has the kernel stop it if this program dies without cleaning up.
func isolate(cmd *exec.Cmd) {
	cmd.SysProcAttr = groupAttr()
	cmd.SysProcAttr.Pdeathsig = syscall.SIGTERM
}
