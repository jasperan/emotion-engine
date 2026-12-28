package app

import (
	"charm.land/bubbles/v2/help"
	"charm.land/bubbles/v2/key"
	"charm.land/lipgloss/v2"
	"github.com/jasperan/emotion-engine/tui/internal/components"
	"github.com/jasperan/emotion-engine/tui/internal/theme"
)

// kb builds a keybinding from the keys that trigger it, the text the interface
// shows for them, and a description.
//
// Keys are the strings a terminal actually delivers, i.e. what msg.String()
// returns for the same press: "esc" not "Escape", "space" not " ", "up" not "↑".
// The display text is deliberately separate, because several bindings are shown
// grouped ("q/Esc", "j/k", "1-9") and those are a rendering choice, not keys.
//
// A binding with no keys is NOT enabled (key.Binding.Enabled reports keys == nil
// as disabled) and bubbles/help skips disabled bindings, so every binding here
// carries at least one key.
func kb(display, desc string, keys ...string) key.Binding {
	return key.NewBinding(key.WithKeys(keys...), key.WithHelp(display, desc))
}

// HelpModel renders the key list for a screen.
type HelpModel struct{}

// View renders the key list in the middle of the screen. It replaces the screen
// rather than floating on it, and App stops keys reaching the hidden screen.
//
// The frame stays custom: bubbles/help renders a footer, not a page. Both draw
// from the same bindings, so they describe the same keys. Long lists go in two
// columns so every key fits a 24-line terminal.
func (h HelpModel) View(w, h2 int, screen Screen) string {
	bindings := append(bindingsForScreen(screen),
		kb("F1 or ?", "Open or close this help", "f1", "?"),
		kb("Ctrl+C", "Quit", "ctrl+c"))

	const keyW, colW = 11, 36
	cols := 1
	if len(bindings)+6 > h2 || (len(bindings) > 10 && w >= 2*colW+8) {
		cols = 2
	}
	rows := (len(bindings) + cols - 1) / cols
	cell := min(colW, (w-6)/cols)
	lines := make([]string, rows)
	for i, b := range bindings {
		line := b.Help()
		lines[i%rows] += components.Pad(theme.KeyName.Render(components.Pad(line.Key, keyW))+theme.TokenText.Render(line.Desc), cell)
	}
	boxW, boxH := min(cell*cols+4, w), min(rows+2, h2)
	box := components.Box(theme.Subtitle.Render("Keys"), theme.MutedText.Render("Esc closes"), lines, boxW, boxH, theme.Primary)
	return lipgloss.Place(w, h2, lipgloss.Center, lipgloss.Center, box)
}

// hintBar renders a screen's terse key hints with the bubbles/help component.
//
// Two things about help are load-bearing here:
//
//   - Its width must be set. help only truncates when its width is greater than
//     zero, so an unset width disables truncation entirely and the row renders at
//     whatever length it wants.
//   - Even with a width set, help can emit an over-long row: when an item does
//     not fit and the ellipsis does not fit either, it appends the item anyway.
//     The result is therefore bounded here as well, so the caller gets a row that
//     cannot exceed the width it was given.
//
// A width of zero or less means "unconstrained": the hints render in full.
func hintBar(width int, bindings []key.Binding) string {
	if width < 1 {
		return hintBarText(0, bindings)
	}
	return lipgloss.NewStyle().MaxWidth(width).Render(hintBarText(width, bindings))
}

func hintBarText(width int, bindings []key.Binding) string {
	h := help.New()
	h.ShortSeparator = "  "
	h.Styles.ShortKey = theme.KeyName
	h.Styles.ShortDesc = theme.KeyHint
	h.Styles.ShortSeparator = lipgloss.NewStyle()
	h.SetWidth(width)
	return h.ShortHelpView(bindings)
}

// bindingsForScreen returns the long-form bindings the help overlay lists.
func bindingsForScreen(screen Screen) []key.Binding {
	switch screen {
	case ScreenSplash:
		return []key.Binding{
			kb("Enter", "Browse scenarios", "enter"),
			kb("h", "Past runs", "h"),
			kb("q", "Quit", "q"),
		}
	case ScreenScenarios:
		return []key.Binding{
			kb("Enter", "Launch scenario", "enter"),
			kb("↑/↓", "Navigate", "up", "down"),
			kb("/", "Filter", "/"),
			kb("h", "History", "h"),
			kb("a", "Analytics", "a"),
			kb("q/Esc", "Back", "q", "esc"),
		}
	case ScreenLauncher:
		return []key.Binding{
			kb("Enter", "Next field / start run", "enter"),
			kb("Tab", "Next field", "tab"),
			kb("Shift+Tab", "Prev field", "shift+tab"),
			kb("←/→", "Change mode or model server", "left", "right"),
			kb("q/Esc", "Back", "q", "esc"),
		}
	case ScreenDashboard:
		return []key.Binding{
			kb("Tab", "Next panel", "tab"),
			kb("Shift+Tab", "Previous panel", "shift+tab"),
			kb("Enter", "Open or close mind view", "enter"),
			kb("h/l", "Previous/next person", "h", "l", "left", "right"),
			kb("1-9", "Pick a person", "1", "2", "3", "4", "5", "6", "7", "8", "9"),
			kb("j/k", "Scroll", "j", "k", "down", "up", "pgdown", "pgup"),
			kb("End or G", "Follow the feed", "end", "G"),
			kb("f", "Feed filter", "f"),
			kb("n", "Network: what to count", "n"),
			kb("g", "Everyone at once", "g"),
			kb("t", "Theater", "t"),
			kb("Space", "Start, pause, resume", "space"),
			kb("s, s", "Stop the run", "s"),
			kb("r", "Replay a finished run", "r"),
			kb("q/Esc", "Back", "q", "esc"),
		}
	case ScreenTheater:
		return []key.Binding{
			kb("Space", "Hold or follow", "space"),
			kb("h/l", "Previous/next person", "h", "l", "left", "right"),
			kb("1-9", "Only this person", "1", "2", "3", "4", "5", "6", "7", "8", "9"),
			kb("0", "Everybody", "0"),
			kb("j/k", "Scroll", "j", "k", "down", "up"),
			kb("q/Esc", "Back to dashboard", "q", "esc"),
		}
	case ScreenHistory:
		return []key.Binding{
			kb("Enter", "Open: replay, or live view", "enter"),
			kb("r", "Replay what is recorded", "r"),
			kb("↑/↓", "Navigate", "up", "down"),
			kb("/", "Filter", "/"),
			kb("a", "Analytics", "a"),
			kb("q/Esc", "Back", "q", "esc"),
		}
	case ScreenAnalytics:
		return []key.Binding{
			kb("s", "Next scenario", "s"),
			kb("j/k", "Select run", "j", "k", "down", "up"),
			kb("Enter", "Open in replay", "enter"),
			kb("q/Esc", "Back", "q", "esc"),
		}
	case ScreenReplay:
		return []key.Binding{
			kb("h/l", "Step back/forward", "h", "l", "left", "right"),
			kb("H/L", "Five steps", "H", "L"),
			kb("Home/End", "First/last step", "home", "end"),
			kb("Space", "Play or pause", "space"),
			kb("+/-", "Faster/slower", "+", "-"),
			kb("Tab", "Next panel", "tab"),
			kb("Shift+Tab", "Previous panel", "shift+tab"),
			kb("d", "What the step changed", "d"),
			kb("e", "Evaluation at the end", "e"),
			kb("1-9", "One person's contacts", "1", "2", "3", "4", "5", "6", "7", "8", "9"),
			kb("n", "Network: what to count", "n"),
			kb("j/k", "Scroll the step", "j", "k", "down", "up"),
			kb("q/Esc", "Back", "q", "esc"),
		}
	}
	return nil
}

// footerBindingsForScreen returns the terse bindings the footer hint bar shows,
// most useful first, because a narrow window drops them from the end. They cover
// the same keys as bindingsForScreen for the same screen; a test asserts that,
// so the two views cannot drift apart.
func footerBindingsForScreen(screen Screen) []key.Binding {
	help := kb("F1", "help", "f1")
	switch screen {
	case ScreenScenarios:
		return []key.Binding{
			kb("Enter", "choose", "enter"),
			kb("h", "past runs", "h"),
			kb("a", "analytics", "a"),
			kb("q/Esc", "back", "q", "esc"),
			kb("/", "filter", "/"),
			help,
		}
	case ScreenLauncher:
		return []key.Binding{
			kb("Enter", "next, then start", "enter"),
			kb("Tab", "next field", "tab"),
			kb("q/Esc", "back", "q", "esc"),
			kb("←/→", "change", "left", "right"),
			help,
		}
	case ScreenHistory:
		return []key.Binding{
			kb("Enter", "open", "enter"),
			kb("r", "replay", "r"),
			kb("a", "analytics", "a"),
			kb("q/Esc", "back", "q", "esc"),
			kb("/", "filter", "/"),
			help,
		}
	case ScreenAnalytics:
		return []key.Binding{
			kb("j/k", "select", "j", "k"),
			kb("Enter", "replay", "enter"),
			kb("s", "scenario", "s"),
			kb("q/Esc", "back", "q", "esc"),
			help,
		}
	case ScreenTheater:
		return []key.Binding{
			kb("Space", "hold", "space"),
			kb("h/l", "person", "h", "l"),
			kb("0", "everybody", "0"),
			kb("q/Esc", "back", "q", "esc"),
			kb("j/k", "scroll", "j", "k"),
			help,
		}
	case ScreenReplay:
		return []key.Binding{
			kb("h/l", "step", "h", "l"),
			kb("Space", "play", "space"),
			kb("Tab", "panel", "tab"),
			kb("d", "changes", "d"),
			kb("e", "evaluation", "e"),
			kb("q/Esc", "back", "q", "esc"),
			help,
			kb("H/L", "five", "H", "L"),
			kb("+/-", "speed", "+", "-"),
			kb("n", "network", "n"),
		}
	}
	return nil
}

// SplashHintBindings returns the splash footer for the current connection state.
// The splash is the one screen whose hints change with state rather than only
// with the screen, which is why it is not covered by footerBindingsForScreen.
func SplashHintBindings(connected bool) []key.Binding {
	if connected {
		return []key.Binding{
			kb("Enter", "browse scenarios", "enter"),
			kb("h", "past runs", "h"),
			kb("q", "quit", "q"),
			kb("F1", "help", "f1"),
		}
	}
	return []key.Binding{kb("q", "quit", "q"), kb("F1", "help", "f1")}
}
