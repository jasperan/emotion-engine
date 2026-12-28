//go:build unix

package backend

import (
	"net/http"
	"net/http/httptest"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
	"syscall"
	"testing"
	"time"
)

func TestDecide(t *testing.T) {
	at := func(m map[string]Occupant) func(string) Occupant {
		return func(u string) Occupant { return m[u] } // Nobody unless listed
	}
	const p8000, p8001, p8002 = "http://localhost:8000", "http://localhost:8001", "http://localhost:8002"
	for _, tc := range []struct {
		name   string
		url    string
		pinned bool
		found  map[string]Occupant
		want   string
		start  bool
		port   int
		note   string
	}{
		{"already running", p8000, false, map[string]Occupant{p8000: Ours}, p8000, false, 0, ""},
		{"free port", p8000, false, nil, p8000, true, 8000, ""},
		{"taken by another service", p8000, false, map[string]Occupant{p8000: Foreign}, p8001, true, 8001, "uses port 8001"},
		{"ours on the next port", p8000, false, map[string]Occupant{p8000: Foreign, p8001: Foreign, p8002: Ours}, p8002, false, 8002, "found on port 8002"},
		{"the address was chosen by the user", p8000, true, map[string]Occupant{p8000: Foreign}, p8000, false, 8000, ""},
		{"chosen and free", "http://localhost:9000", true, nil, "http://localhost:9000", true, 9000, ""},
		{"remote and down", "http://example.org:8000", true, nil, "http://example.org:8000", false, 0, ""},
	} {
		t.Run(tc.name, func(t *testing.T) {
			d := Decide(tc.url, tc.pinned, at(tc.found))
			if d.URL != tc.want || d.Start != tc.start || (tc.port != 0 && d.Port != tc.port) || !strings.Contains(d.Note, tc.note) || (tc.note == "" && d.Note != "") {
				t.Errorf("%+v", d)
			}
		})
	}
}

func TestSkipVLLM(t *testing.T) {
	up := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {}))
	defer up.Close()
	foreign := httptest.NewServer(http.NotFoundHandler())
	defer foreign.Close()
	down := httptest.NewServer(nil)
	down.Close()
	for _, tc := range []struct{ name, vllm, llm, ollama, binary, want string }{
		{"nothing else to use", down.URL, "", down.URL, "/bin/vllm", ""},
		{"already up", up.URL, "", down.URL, "/bin/vllm", "already running"},
		{"Ollama serves", down.URL, "auto", up.URL, "/bin/vllm", "Ollama is running"},
		{"vLLM is asked for by name", down.URL, "vllm", up.URL, "/bin/vllm", ""},
		{"another backend is configured", down.URL, "stub", down.URL, "/bin/vllm", "LLM_BACKEND is stub"},
		{"not installed", down.URL, "", down.URL, "", "placeholder lines"},
		{"port taken", foreign.URL, "", down.URL, "/bin/vllm", "another service uses its port"},
	} {
		t.Run(tc.name, func(t *testing.T) {
			got := SkipVLLM(tc.vllm, tc.llm, tc.ollama, tc.binary)
			if !strings.Contains(got, tc.want) || (tc.want == "") != (got == "") {
				t.Errorf("%q, want %q", got, tc.want)
			}
		})
	}
}

func TestSetting(t *testing.T) {
	dir := t.TempDir()
	env := "# LLM_BACKEND=openai\nexport llm_backend = \"stub\" # offline\nOTHER=1\n"
	if err := os.WriteFile(filepath.Join(dir, ".env"), []byte(env), 0o600); err != nil {
		t.Fatal(err)
	}
	t.Setenv("LLM_BACKEND", "")
	if got := Setting(dir, "LLM_BACKEND"); got != "stub" {
		t.Errorf("from .env: %q", got)
	}
	t.Setenv("LLM_BACKEND", "vllm")
	if got := Setting(dir, "LLM_BACKEND"); got != "vllm" {
		t.Errorf("the environment must win: %q", got)
	}
}

func alive(pid int) bool {
	// A killed orphan can linger as a zombie until init reaps it.
	raw, err := os.ReadFile("/proc/" + strconv.Itoa(pid) + "/stat")
	if err == nil {
		return !strings.Contains(string(raw), ") Z ")
	}
	return syscall.Kill(pid, 0) == nil
}

// Model servers fork workers. Stopping only the parent leaves those holding the
// GPU.
func TestStopTakesTheHelpersToo(t *testing.T) {
	t.Setenv("TMPDIR", t.TempDir())
	p, err := start("test", exec.Command("sh", "-c", `trap "" INT; sleep 60 & echo $!; trap "exit 0" INT; wait`))
	if err != nil {
		t.Fatal(err)
	}
	var helper int
	for deadline := time.Now().Add(5 * time.Second); helper == 0 && time.Now().Before(deadline); time.Sleep(10 * time.Millisecond) {
		helper, _ = strconv.Atoi(p.LastLine())
	}
	if helper == 0 || !alive(helper) || !p.Running() {
		t.Fatalf("helper %d did not start", helper)
	}
	p.Stop()
	for deadline := time.Now().Add(5 * time.Second); alive(helper) && time.Now().Before(deadline); time.Sleep(10 * time.Millisecond) {
	}
	if alive(helper) || p.Running() {
		t.Error("something survived Stop")
	}
	if _, err := os.Stat(p.LogPath()); err == nil {
		t.Error("the log was left behind after a clean stop")
	}
}

func TestADeadServiceExplainsItself(t *testing.T) {
	t.Setenv("TMPDIR", t.TempDir())
	p, err := start("test", exec.Command("sh", "-c", "echo starting; echo 'No module named uvicorn' >&2; exit 1"))
	if err != nil {
		t.Fatal(err)
	}
	<-p.done
	if !p.Failed() || p.LastLine() != "No module named uvicorn" {
		t.Errorf("failed=%v last line %q", p.Failed(), p.LastLine())
	}
	p.Stop()
	if _, err := os.Stat(p.LogPath()); err != nil {
		t.Error("the log of a failure was deleted")
	}
	if _, err := start("test", exec.Command("/does/not/exist")); err == nil {
		t.Error("starting a missing program succeeded")
	}
	var none *Process
	none.Stop()
	if none.Running() || none.Failed() {
		t.Error("nil is not a process")
	}
}
