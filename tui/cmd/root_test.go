package cmd

import (
	"fmt"
	"net"
	"testing"
	"time"

	sshsrv "github.com/jasperan/emotion-engine/tui/internal/ssh"
)

// The SSH view has no login, so without --ssh-host only this machine may reach
// it. 127.0.0.2 is an address of its own that a server on every interface answers.
func TestSSHViewStaysOnThisMachineByDefault(t *testing.T) {
	t.Setenv("XDG_CONFIG_HOME", t.TempDir())
	free, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	sshPort = free.Addr().(*net.TCPAddr).Port
	free.Close()
	defer func() { sshPort = 0 }()

	if err := sshsrv.Listen(sshAddress(), "http://127.0.0.1:1", "test"); err != nil {
		t.Fatal(err)
	}
	reach := func(host string) bool {
		c, err := net.DialTimeout("tcp", fmt.Sprintf("%s:%d", host, sshPort), time.Second)
		if err == nil {
			c.Close()
		}
		return err == nil
	}
	if !reach("127.0.0.1") {
		t.Error("nothing listens on 127.0.0.1")
	}
	if reach("127.0.0.2") {
		t.Error("the server listens on every interface")
	}
}
