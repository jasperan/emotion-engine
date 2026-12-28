// Package backend starts the services the TUI needs when they are not already
// running, and makes sure nothing it started outlives it.
package backend

import (
	"fmt"
	"io"
	"os"
	"os/exec"
	"runtime"
	"strings"
	"time"
)

// stopGrace is how long a service gets to shut down before it is killed.
const stopGrace = 5 * time.Second

// Process is a service started by this program. All methods accept nil, which
// stands for "not started here".
type Process struct {
	Name    string
	cmd     *exec.Cmd
	log     string
	started time.Time
	done    chan struct{} // closed once the process has exited
}

// start runs cmd in its own process group with its output going to a log file.
func start(name string, cmd *exec.Cmd) (*Process, error) {
	logFile, err := os.CreateTemp("", "emotionsim-"+name+"-*.log")
	if err != nil {
		return nil, fmt.Errorf("creating the %s log: %w", name, err)
	}
	cmd.Stdout, cmd.Stderr = logFile, logFile
	isolate(cmd)

	p := &Process{Name: name, cmd: cmd, log: logFile.Name(), started: time.Now(), done: make(chan struct{})}
	failed := make(chan error, 1)
	go func() {
		// Linux ends the child when the thread that started it exits, which is
		// how the child is cleaned up even if this program is killed. The thread
		// therefore has to live as long as the child does.
		runtime.LockOSThread()
		defer runtime.UnlockOSThread()
		defer close(p.done)
		defer logFile.Close()
		if err := cmd.Start(); err != nil {
			failed <- err
			return
		}
		failed <- nil
		_ = cmd.Wait()
	}()
	if err := <-failed; err != nil {
		os.Remove(p.log)
		return nil, err
	}
	return p, nil
}

// Running reports whether the process is still alive.
func (p *Process) Running() bool {
	if p == nil {
		return false
	}
	select {
	case <-p.done:
		return false
	default:
		return true
	}
}

// Failed reports that the process was started here and has since exited.
func (p *Process) Failed() bool { return p != nil && !p.Running() }

// Uptime is how long ago the process was started.
func (p *Process) Uptime() time.Duration {
	if p == nil {
		return 0
	}
	return time.Since(p.started).Truncate(time.Second)
}

// LogPath returns the path of the log file.
func (p *Process) LogPath() string {
	if p == nil {
		return ""
	}
	return p.log
}

// LastLine returns the last line the process logged. For a Python service that
// failed to start, that is the exception.
func (p *Process) LastLine() string {
	if p == nil {
		return ""
	}
	f, err := os.Open(p.log)
	if err != nil {
		return ""
	}
	defer f.Close()
	const tail = 4096
	if info, err := f.Stat(); err == nil && info.Size() > tail {
		_, _ = f.Seek(-tail, io.SeekEnd)
	}
	raw, _ := io.ReadAll(f)
	lines := strings.Split(strings.TrimSpace(string(raw)), "\n")
	return strings.TrimSpace(lines[len(lines)-1])
}

// Stop shuts the process and everything it spawned down. The log of a process
// that had already died on its own is kept, because somebody will want it.
func (p *Process) Stop() {
	if p == nil {
		return
	}
	if p.Failed() {
		killGroup(p.cmd) // helpers may have survived it
		return
	}
	interrupt(p.cmd)
	select {
	case <-p.done:
	case <-time.After(stopGrace):
	}
	killGroup(p.cmd)
	<-p.done
	os.Remove(p.log)
}
