// Package panels draws the parts of the run screens. Every function takes the
// run state and the outer size of the space it may use, and returns exactly
// that many rows and columns.
//
// Panels only show what the backend reported or what live counted from it. When
// a run has nothing for a panel, the panel says why instead of showing zeros.
package panels

import (
	"fmt"
	"image/color"
	"strings"

	"charm.land/lipgloss/v2"
	"github.com/charmbracelet/x/ansi"
	c "github.com/jasperan/emotion-engine/tui/internal/components"
	"github.com/jasperan/emotion-engine/tui/internal/live"
	"github.com/jasperan/emotion-engine/tui/internal/theme"
)

var (
	muted   = theme.MutedText
	text    = lipgloss.NewStyle().Foreground(theme.Text)
	soft    = lipgloss.NewStyle().Foreground(theme.Subtext)
	name    = theme.AgentName
	head    = theme.Subtitle
	place   = lipgloss.NewStyle().Foreground(theme.Info)
	good    = lipgloss.NewStyle().Foreground(theme.Accent)
	warn    = lipgloss.NewStyle().Foreground(theme.Warning)
	bad     = lipgloss.NewStyle().Foreground(theme.Danger)
	thought = lipgloss.NewStyle().Foreground(theme.Secondary).Italic(true)
)

// note wraps an explanation shown where data is missing.
func note(s string, w int) []string { return c.Styled(c.Wrap(s, w), muted) }

func healthColor(v int) color.Color {
	switch {
	case v <= 2:
		return theme.Danger
	case v <= 5:
		return theme.Warning
	}
	return theme.Accent
}

func stressColor(v int) color.Color {
	switch {
	case v >= 7:
		return theme.Danger
	case v >= 5:
		return theme.Warning
	}
	return theme.Accent
}

func paint(col color.Color, s string) string { return lipgloss.NewStyle().Foreground(col).Render(s) }

// diff shows a change since the previous step, or nothing.
func diff(d int, goodWhenUp bool) string {
	if d == 0 {
		return ""
	}
	st := good
	if (d > 0) != goodWhenUp {
		st = bad
	}
	return st.Render(fmt.Sprintf("%+d", d))
}

func steps(n int) string {
	if n == 1 {
		return "1 step"
	}
	return fmt.Sprintf("%d steps", n)
}

// Hazard is the one-line hazard reading used in several places.
func Hazard(s *live.State, barWidth int) string {
	col := theme.HazardColor(s.Hazard / 10)
	out := soft.Render("Hazard ") + paint(col, live.Num(s.Hazard)+"/10")
	if barWidth > 0 {
		out += " " + c.Meter(s.Hazard, 10, barWidth, col)
	}
	if s.HazardDiff != 0 {
		st := bad
		if s.HazardDiff < 0 {
			st = good
		}
		out += " " + st.Render(fmt.Sprintf("%+g", s.HazardDiff))
	}
	return out
}

// called fits a person's name into w cells: the full name, then the short one,
// then a cut one that keeps the number telling two namesakes apart.
func called(p *live.Person, w int) string {
	if ansi.StringWidth(p.Display) <= w {
		return p.Display
	}
	if ansi.StringWidth(p.Short) <= w {
		return p.Short
	}
	if i := strings.LastIndex(p.Short, " #"); i > 0 && w > len(p.Short)-i+2 {
		return c.Cut(p.Short[:i], w-(len(p.Short)-i)) + p.Short[i:]
	}
	return c.Cut(p.Short, w)
}

// fitted is called for a name that was already resolved to text.
func fitted(s *live.State, display string, w int) string {
	for _, p := range s.People {
		if p.Display == display {
			return called(p, w)
		}
	}
	return c.Cut(display, w)
}
