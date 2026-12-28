package app

import (
	"errors"
	"strings"
	"testing"

	"charm.land/lipgloss/v2"
	"github.com/jasperan/emotion-engine/tui/internal/api"
)

func TestSplashConnectionFailureShowsActionableGuidance(t *testing.T) {
	m := NewSplashModel(api.NewClient("http://localhost:9999"), Options{Version: "test"})
	m.err = errors.New("GET /health: connection refused")

	out := m.View(80, 24)
	for _, expected := range []string{
		"No backend at http://localhost:9999",
		"curl http://localhost:9999/health",
		"docker compose",
		"--server",
	} {
		if !strings.Contains(out, expected) {
			t.Fatalf("expected %q in splash guidance, got %q", expected, out)
		}
	}
}

func TestSplashCompactViewFits80Columns(t *testing.T) {
	m := NewSplashModel(api.NewClient("http://localhost:9999"), Options{Version: "test"})
	m.err = errors.New("GET /health: connection refused")

	out := m.View(80, 24)
	for _, line := range strings.Split(out, "\n") {
		if got := lipgloss.Width(line); got > 80 {
			t.Fatalf("line width %d exceeds 80 columns: %q", got, line)
		}
	}
}

func TestSplashNamesAForeignService(t *testing.T) {
	m := NewSplashModel(api.NewClient("http://localhost:8000"), Options{})
	m, cmd := m.Update(connectionCheckMsg{err: api.ErrNotBackend})
	if out := m.View(100, 30); !strings.Contains(out, "is not EmotionSim") {
		t.Errorf("a foreign service is reported as something else: %q", out)
	}
	if cmd == nil {
		t.Error("the splash stopped looking for a backend")
	}
	m, _ = m.Update(connectionCheckMsg{scenarioCount: 9})
	if out := m.View(100, 30); !strings.Contains(out, "Connected, 9 scenarios") {
		t.Errorf("the backend appeared but the splash did not say so: %q", out)
	}
}

func TestHelpLauncherDocumentsActualBackKeys(t *testing.T) {
	found := false
	for _, binding := range bindingsForScreen(ScreenLauncher) {
		if line := binding.Help(); line.Key == "q/Esc" && line.Desc == "Back" {
			found = true
		}
	}
	if !found {
		t.Fatal("launcher help should document q/Esc back behavior")
	}
}
