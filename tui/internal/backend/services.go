package backend

import (
	"bufio"
	"errors"
	"fmt"
	"net/http"
	"net/url"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
	"syscall"
	"time"

	"github.com/jasperan/emotion-engine/tui/internal/api"
)

// Occupant is what is found at an address.
type Occupant int

const (
	Nobody  Occupant = iota // nothing is listening
	Ours                    // an EmotionSim backend
	Foreign                 // some other service, or something that does not answer
)

// Probe finds out who answers at a backend URL.
func Probe(serverURL string) Occupant {
	err := api.NewClient(serverURL).Ping()
	switch {
	case err == nil:
		return Ours
	case errors.Is(err, syscall.ECONNREFUSED):
		return Nobody
	}
	return Foreign
}

// portsTried is how many ports after the requested one are considered.
const portsTried = 20

// Decision is what to do about the backend.
type Decision struct {
	URL   string // where the TUI should connect
	Start bool   // whether a backend has to be started there first
	Port  int
	Note  string // what the user should know about it, if anything
}

// Decide works out where the backend is or should be. pinned means the user
// named the address, so another one must not be substituted silently.
func Decide(serverURL string, pinned bool, probe func(string) Occupant) Decision {
	d := Decision{URL: serverURL}
	who := probe(serverURL)
	if who == Ours {
		return d
	}
	u, err := url.Parse(serverURL)
	if err != nil || !isLocal(u.Hostname()) {
		return d // a remote backend cannot be started from here
	}
	d.Port, _ = strconv.Atoi(u.Port())
	if d.Port == 0 {
		d.Port = 80
	}
	if who == Nobody {
		d.Start = true
		return d
	}
	if pinned {
		return d // the splash names the problem
	}
	taken := d.Port
	for port := taken + 1; port <= taken+portsTried; port++ {
		at := fmt.Sprintf("%s://%s:%d", u.Scheme, u.Hostname(), port)
		switch probe(at) {
		case Ours:
			return Decision{URL: at, Port: port, Note: fmt.Sprintf("Port %d is used by another service; using the EmotionSim backend found on port %d.", taken, port)}
		case Nobody:
			return Decision{URL: at, Port: port, Start: true, Note: fmt.Sprintf("Port %d is used by another service, so this session uses port %d.", taken, port)}
		}
	}
	d.Note = fmt.Sprintf("Ports %d to %d are all in use; choose one with --server.", taken, taken+portsTried)
	return d
}

func isLocal(host string) bool {
	return host == "localhost" || host == "127.0.0.1" || host == "::1"
}

// FindBackendDir looks for the repository around the executable, then around
// the working directory (which is what "go run ." needs).
func FindBackendDir() string {
	var roots []string
	if exe, err := os.Executable(); err == nil {
		if real, err := filepath.EvalSymlinks(exe); err == nil {
			exe = real
		}
		roots = append(roots, filepath.Dir(exe))
	}
	if wd, err := os.Getwd(); err == nil {
		roots = append(roots, wd)
	}
	for _, r := range roots {
		for _, dir := range []string{r, filepath.Dir(r)} {
			if exists(filepath.Join(dir, "emotionsim", "main.py")) {
				return dir
			}
		}
	}
	return ""
}

func exists(path string) bool {
	_, err := os.Stat(path)
	return err == nil
}

// FindPython picks the interpreter most likely to have the backend installed:
// the repository's own environment, the active one, the conda environment the
// project used to document, and only then the system's.
func FindPython(backendDir string) string {
	home, _ := os.UserHomeDir()
	candidates := []string{filepath.Join(backendDir, ".venv", "bin", "python")}
	for _, env := range []string{"VIRTUAL_ENV", "CONDA_PREFIX"} {
		if v := os.Getenv(env); v != "" {
			candidates = append(candidates, filepath.Join(v, "bin", "python"))
		}
	}
	candidates = append(candidates, filepath.Join(home, "miniconda3", "envs", "emotion", "bin", "python3"))
	for _, p := range candidates {
		if exists(p) {
			return p
		}
	}
	return "python3"
}

// StartBackend launches the API server on a port. It runs uvicorn directly
// because "python -m emotionsim.main" always binds port 8000.
func StartBackend(dir, python string, port int, env ...string) (*Process, error) {
	if python == "" {
		python = FindPython(dir)
	}
	cmd := exec.Command(python, "-m", "uvicorn", "emotionsim.main:app", "--host", "127.0.0.1", "--port", strconv.Itoa(port))
	cmd.Dir = dir
	cmd.Env = append(append(os.Environ(), "PYTHONUNBUFFERED=1"), env...)
	return start("backend", cmd)
}

// Setting reads a backend setting the way the backend does: the environment
// first, then the .env file in its directory.
func Setting(dir, key string) string {
	if v := os.Getenv(key); v != "" {
		return v
	}
	f, err := os.Open(filepath.Join(dir, ".env"))
	if dir == "" || err != nil {
		return ""
	}
	defer f.Close()
	for sc := bufio.NewScanner(f); sc.Scan(); {
		k, v, ok := strings.Cut(strings.TrimPrefix(strings.TrimSpace(sc.Text()), "export "), "=")
		if ok && strings.EqualFold(strings.TrimSpace(k), key) {
			v, _, _ = strings.Cut(v, " #")
			return strings.Trim(strings.TrimSpace(v), `"'`)
		}
	}
	return ""
}

// --- vLLM ---

// FindVLLM locates the vllm binary: PATH first, then the usual conda places.
func FindVLLM() string {
	if p, err := exec.LookPath("vllm"); err == nil {
		return p
	}
	home, _ := os.UserHomeDir()
	for _, p := range []string{
		filepath.Join(home, "miniconda3", "bin", "vllm"),
		filepath.Join(home, "miniconda3", "envs", "emotion", "bin", "vllm"),
	} {
		if exists(p) {
			return p
		}
	}
	return ""
}

// Answers reports whether a GET to the address succeeds.
func Answers(address string) bool {
	client := &http.Client{Timeout: 2 * time.Second}
	resp, err := client.Get(address)
	if err != nil {
		return false
	}
	resp.Body.Close()
	return resp.StatusCode < 400
}

// refused reports whether nothing at all listens at the address.
func refused(address string) bool {
	client := &http.Client{Timeout: 2 * time.Second}
	resp, err := client.Get(address)
	if err == nil {
		resp.Body.Close()
	}
	return errors.Is(err, syscall.ECONNREFUSED)
}

// SkipVLLM says why a vLLM server should not be started, or "" to go ahead.
// vLLM takes most of a GPU, so it is only started when it would be used.
func SkipVLLM(vllmURL, llmBackend, ollamaURL, binary string) string {
	switch {
	case Answers(vllmURL + "/health"):
		return "vLLM is already running."
	case llmBackend != "" && llmBackend != "auto" && llmBackend != "vllm":
		return "vLLM not started: LLM_BACKEND is " + llmBackend + "."
	case llmBackend != "vllm" && Answers(ollamaURL+"/api/tags"):
		return "vLLM not started: Ollama is running and will be used."
	case binary == "":
		return "No model server found: people will speak placeholder lines until vLLM or Ollama runs."
	case !refused(vllmURL + "/health"):
		return "vLLM not started: another service uses its port."
	}
	return ""
}

// StartVLLM launches vLLM with the given model and port.
func StartVLLM(binary, model string, port int) (*Process, error) {
	cmd := exec.Command(binary, "serve", model,
		"--port", strconv.Itoa(port),
		"--max-model-len", "4096",
		"--gpu-memory-utilization", "0.85",
	)
	cmd.Env = append(os.Environ(), "PYTHONUNBUFFERED=1")
	return start("vllm", cmd)
}
