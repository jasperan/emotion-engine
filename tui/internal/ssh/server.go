// Package ssh serves the TUI, read-only, to SSH visitors.
package ssh

import (
	"fmt"
	"net"
	"os"
	"path/filepath"

	tea "charm.land/bubbletea/v2"
	"charm.land/ssh"
	"charm.land/wish/v2"
	bm "charm.land/wish/v2/bubbletea"
	"github.com/jasperan/emotion-engine/tui/internal/app"
)

// Listen opens the port and serves sessions in the background until the program
// ends. It returns once the port is bound, so a port that is taken is reported
// before the local screen starts. There is no login, so whoever can reach
// address can read every run.
//
// Every connection gets its own read-only program. No program options are
// returned: v2 removed the alt-screen option, so the model declares the
// alternate screen itself and local and SSH sessions render alike.
func Listen(address, serverURL, version string) error {
	opts := []ssh.Option{
		wish.WithMiddleware(bm.Middleware(func(ssh.Session) (tea.Model, []tea.ProgramOption) {
			return app.NewApp(app.Options{ServerURL: serverURL, ReadOnly: true, Version: version}), nil
		})),
	}
	// A host key that survives restarts, so clients are not warned every time.
	if dir, err := os.UserConfigDir(); err == nil {
		opts = append(opts, wish.WithHostKeyPath(filepath.Join(dir, "emotionsim", "ssh_host_ed25519")))
	}
	s, err := wish.NewServer(opts...)
	if err != nil {
		return fmt.Errorf("setting up the SSH server: %w", err)
	}
	l, err := net.Listen("tcp", address)
	if err != nil {
		return fmt.Errorf("SSH port: %w", err)
	}
	go func() { _ = s.Serve(l) }()
	return nil
}
