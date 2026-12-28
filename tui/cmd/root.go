package cmd

import (
	"errors"
	"fmt"
	"io"
	"log"
	"net"
	"os"
	"os/signal"
	"path/filepath"
	"strconv"
	"strings"
	"syscall"

	tea "charm.land/bubbletea/v2"
	"github.com/jasperan/emotion-engine/tui/internal/app"
	"github.com/jasperan/emotion-engine/tui/internal/backend"
	"github.com/jasperan/emotion-engine/tui/internal/huhstyle"
	sshsrv "github.com/jasperan/emotion-engine/tui/internal/ssh"
	"github.com/spf13/cobra"
)

var (
	serverURL  string
	sshPort    int
	sshHost    string
	noBackend  bool
	noVLLM     bool
	vllmURL    string
	vllmModel  string
	vllmPort   int
	backendDir string
	pythonPath string
	Version    string
)

var rootCmd = &cobra.Command{
	Use:   "emotionsim-tui",
	Short: "EmotionSim in the terminal",
	Long: `Start, watch, replay and compare EmotionSim runs from the terminal.

With --ssh-port, others can look on over SSH. A visitor can follow and replay
every run on the server, thoughts included, but cannot start, pause or stop
one. There is no password: anybody who can reach the address gets in. Only this
machine can, unless --ssh-host names another address.`,
	Args:         cobra.NoArgs,
	SilenceUsage: true,
	// Execute prints the error once; cobra would print it a second time.
	SilenceErrors: true,
	RunE: func(cmd *cobra.Command, args []string) error {
		// Checked before anything is started, so a pipe cannot leave a model
		// server loading behind an error message.
		if !huhstyle.Interactive() {
			return errors.New("this program needs a terminal")
		}

		opts := app.Options{ServerURL: strings.TrimRight(serverURL, "/"), Version: Version}
		defer func() {
			if opts.Backend.Running() || opts.VLLM.Running() {
				fmt.Fprintln(os.Stderr, "Stopping the services started for this session...")
			}
			opts.Backend.Stop()
			opts.VLLM.Stop()
		}()
		startServices(&opts, cmd.Flags().Changed)

		if sshPort > 0 {
			address := sshAddress()
			if err := sshsrv.Listen(address, opts.ServerURL, Version); err != nil {
				return err
			}
			opts.Notes = append(opts.Notes, "Read-only access over SSH at "+address+", without a password.")
		}

		// Anything written to the terminal from here on would land on the screen.
		log.SetOutput(io.Discard)

		// AltScreen is not set here: v2 removed the alt-screen program option, and
		// App.View declares View.AltScreen instead, so local and SSH sessions match.
		p := tea.NewProgram(app.NewApp(opts))

		// Closing the terminal window sends SIGHUP, which would end this program
		// before the deferred clean-up ran.
		hangup := make(chan os.Signal, 1)
		signal.Notify(hangup, syscall.SIGHUP)
		defer signal.Stop(hangup)
		go func() {
			if _, ok := <-hangup; ok {
				p.Kill()
			}
		}()

		_, err := p.Run()
		if errors.Is(err, tea.ErrInterrupted) || errors.Is(err, tea.ErrProgramKilled) {
			return nil
		}
		return err
	},
}

func sshAddress() string { return net.JoinHostPort(sshHost, strconv.Itoa(sshPort)) }

// startServices starts what is missing and records what it decided. given
// reports whether a flag was set on the command line.
func startServices(opts *app.Options, given func(string) bool) {
	note := func(s string) {
		if s != "" {
			opts.Notes = append(opts.Notes, s)
		}
	}
	dir := backendDir
	if dir == "" {
		dir = backend.FindBackendDir()
	} else if abs, err := filepath.Abs(dir); err == nil {
		dir = abs // the interpreter is looked up in it and then run from it
	}

	var env []string
	if given("vllm-port") && !given("vllm-url") {
		vllmURL = fmt.Sprintf("http://localhost:%d", vllmPort)
	}
	if !noVLLM {
		llm := backend.Setting(dir, "LLM_BACKEND")
		ollama := backend.Setting(dir, "OLLAMA_BASE_URL")
		if ollama == "" {
			ollama = "http://localhost:11434"
		}
		binary := backend.FindVLLM()
		if why := backend.SkipVLLM(vllmURL, llm, strings.TrimSuffix(strings.TrimRight(ollama, "/"), "/v1"), binary); why != "" {
			note(why)
		} else if proc, err := backend.StartVLLM(binary, vllmModel, vllmPort); err != nil {
			note("vLLM could not be started: " + err.Error())
		} else {
			opts.VLLM, opts.VLLMURL = proc, vllmURL
			// A backend left on "auto" looks for a model server once and settles
			// for placeholder lines if vLLM is still loading. Tell it what to use.
			env = append(env, "LLM_BACKEND=vllm", "VLLM_BASE_URL="+vllmURL, "VLLM_DEFAULT_MODEL="+vllmModel)
		}
	}

	if noBackend {
		return
	}
	d := backend.Decide(opts.ServerURL, given("server"), backend.Probe)
	opts.ServerURL = d.URL
	note(d.Note)
	if !d.Start {
		return
	}
	if dir == "" {
		note("No backend found next to this program; name its directory with --backend-dir.")
		return
	}
	proc, err := backend.StartBackend(dir, pythonPath, d.Port, env...)
	if err != nil {
		note("The backend could not be started: " + err.Error())
		return
	}
	opts.Backend = proc
}

func init() {
	f := rootCmd.Flags()
	f.StringVar(&serverURL, "server", "http://localhost:8000", "EmotionSim backend URL")
	f.IntVar(&sshPort, "ssh-port", 0, "also serve a read-only view over SSH on this port (0 = off)")
	f.StringVar(&sshHost, "ssh-host", "127.0.0.1", "address for --ssh-port; 0.0.0.0 lets every machine that can reach this one in")
	f.BoolVar(&noBackend, "no-backend", false, "do not start a backend, only connect to one")
	f.BoolVar(&noVLLM, "no-vllm", false, "do not start a vLLM server")
	f.StringVar(&vllmURL, "vllm-url", "http://localhost:8010", "vLLM server URL to look for")
	f.StringVar(&vllmModel, "vllm-model", "Qwen/Qwen3.5-4B", "model for vLLM to serve")
	f.IntVar(&vllmPort, "vllm-port", 8010, "port for a vLLM server started here")
	f.StringVar(&backendDir, "backend-dir", "", "repository directory (found automatically if empty)")
	f.StringVar(&pythonPath, "python", "", "Python interpreter for the backend (found automatically if empty)")
}

// Execute runs the root command.
func Execute() {
	rootCmd.Version = Version
	if err := rootCmd.Execute(); err != nil {
		fmt.Fprintln(os.Stderr, "error:", err)
		os.Exit(1)
	}
}
