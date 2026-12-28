package app

import (
	"strings"
	"testing"

	tea "charm.land/bubbletea/v2"
)

// spacePress is what a terminal actually delivers for the space bar in v2:
// Key.Code is ' ' and Key.Text is " ". msg.String() then reports "space".
//
// This matters because v1 reported " " for the same keystroke. Any handler
// matching only " " compiles, runs, and silently never fires.
func spacePress() tea.KeyPressMsg {
	return tea.KeyPressMsg{Code: ' ', Text: " "}
}

// TestSpaceKeyReportsAsSpace pins the premise every space-to-toggle test below
// depends on. If a future Bubble Tea changed this back to " ", the tests below
// would start passing for the wrong reason, so assert it directly.
func TestSpaceKeyReportsAsSpace(t *testing.T) {
	if got := spacePress().String(); got != "space" {
		t.Fatalf("space press reports %q, want %q; the space-key tests below assume %q",
			got, "space", "space")
	}
}

// TestAppViewDeclaresAltScreen guards the v2 migration's least visible risk.
//
// v2 removed the alt-screen program option, so the alternate screen is now
// declared on the tea.View returned by View(). Deleting the declaration
// compiles cleanly and ships an app that renders over the user's scrollback.
//
// The SSH entry point depends on this too: internal/ssh hands the model to a
// Wish middleware and returns no program options, so this declaration is the
// only thing that gives a remote session an alternate screen.
func TestAppViewDeclaresAltScreen(t *testing.T) {
	a := NewApp(Options{ServerURL: "http://127.0.0.1:1", ReadOnly: true, Version: "test"})

	v := a.View()
	if !v.AltScreen {
		t.Error("App.View() does not set AltScreen; v2 removed the program option, " +
			"so without this neither the local nor the SSH entry point enters the alternate screen")
	}
	// Non-vacuity: an empty view would also satisfy the assertion above, and it
	// would be a rendering regression the alt-screen check must not mask.
	if strings.TrimSpace(v.Content) == "" {
		t.Error("App.View() returned empty content; the migration must not have removed the frame")
	}
}
