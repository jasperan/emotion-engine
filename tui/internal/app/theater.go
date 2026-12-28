package app

import (
	"fmt"

	"charm.land/bubbles/v2/key"
	tea "charm.land/bubbletea/v2"
	"charm.land/lipgloss/v2"
	"github.com/jasperan/emotion-engine/tui/internal/components"
	"github.com/jasperan/emotion-engine/tui/internal/live"
	"github.com/jasperan/emotion-engine/tui/internal/panels"
	"github.com/jasperan/emotion-engine/tui/internal/theme"
)

// notesHeight is the rows given to the strip under the two columns.
const notesHeight = 5

// TheaterModel reads a run as a play: what everyone can hear and see on the
// left, what they keep to themselves on the right. It draws the same session as
// the dashboard, so it opens with everything that has happened so far.
type TheaterModel struct {
	s      *session
	focus  int // index into the people, or -1 for everybody
	anchor int // one past the newest entry shown, or -1 to follow
	held   bool
}

// NewTheaterModel creates a theater view on a session.
func NewTheaterModel(s *session) TheaterModel {
	return TheaterModel{s: s, focus: -1, anchor: -1}
}

// shows reports whether an entry belongs on stage under the current focus.
func (m TheaterModel) shows(e live.Entry) bool {
	if m.focus >= 0 && m.focus < len(m.s.state.People) {
		return e.PersonID == m.s.state.People[m.focus].ID
	}
	return true
}

// Update handles key input.
func (m TheaterModel) Update(msg tea.Msg) (TheaterModel, tea.Cmd) {
	press, ok := msg.(tea.KeyPressMsg)
	if !ok {
		return m, nil
	}
	m.s.notice = ""
	st := m.s.state
	switch k := press.String(); k {
	// v2 renders the space key as "space", not " "; accept both.
	case " ", "space":
		if m.held = !m.held; m.held {
			if m.anchor < 0 {
				m.anchor = st.Seq()
			}
		} else {
			m.anchor = -1
		}
	case "1", "2", "3", "4", "5", "6", "7", "8", "9":
		if i := int(k[0] - '1'); i < len(st.People) {
			if m.focus == i {
				i = -1
			}
			m.focus = i
		}
	case "right", "l":
		if n := len(st.People); n > 0 {
			m.focus = (m.focus+2)%(n+1) - 1
		}
	case "left", "h":
		if n := len(st.People); n > 0 {
			m.focus = (m.focus+n+1)%(n+1) - 1
		}
	case "0":
		m.focus = -1
	case "up", "k":
		m.scroll(-1)
	case "down", "j":
		m.scroll(1)
	case "q", "esc":
		return m, switchToData(ScreenDashboard, m.s.runID)
	}
	return m, nil
}

// scroll moves through entries that are on stage. Scrolling back holds the
// view; reaching the newest entry follows the run again.
func (m *TheaterModel) scroll(dir int) {
	st := m.s.state
	pos := m.anchor
	if pos < 0 {
		pos = st.Seq()
	}
	for i := pos - 1 + dir; i >= st.First() && i < st.Seq(); i += dir {
		if e, _ := st.At(i); m.shows(e) {
			m.anchor, m.held = i+1, true
			return
		}
	}
	if dir > 0 {
		m.anchor, m.held = -1, false
	}
}

// View renders the two columns and the notes.
func (m TheaterModel) View(width, height int) string {
	if m.s.err != nil {
		return failure(width, height, "This run could not be opened", m.s.err)
	}
	if m.s.run == nil {
		return lipgloss.Place(width, height, lipgloss.Center, lipgloss.Center, theme.MutedText.Render("Loading the run..."))
	}
	lw := width * 55 / 100
	h := height - 2 - notesHeight

	stageTitle := theme.Subtitle.Render("Stage")
	if m.focus >= 0 && m.focus < len(m.s.state.People) {
		stageTitle += theme.MutedText.Render(" · ") + theme.AgentName.Render(m.s.state.People[m.focus].Display)
	}
	note := ""
	if m.held {
		note = theme.HazardMedium.Render("held, Space follows")
	}
	stage, thoughts := m.lines(lw-4, width-lw-4, h-2)
	body := lipgloss.JoinHorizontal(lipgloss.Top,
		components.Box(stageTitle, note, stage, lw, h, theme.Primary),
		components.Box(theme.Subtitle.Render("Backstage")+theme.MutedText.Render(" · thoughts"), "", thoughts, width-lw, h, theme.Dim))
	return runHeader(m.s, width) + "\n" + body + "\n" + m.notes(width) + "\n" + runFooter(m.s, width, m.hints())
}

// lines builds both columns from the newest shown entry backwards. Each column
// fills its own space, so a long thought does not push dialogue off the stage.
func (m TheaterModel) lines(lw, rw, rows int) (stage, thoughts []string) {
	st := m.s.state
	end := st.Seq()
	if m.anchor >= 0 {
		end = min(m.anchor, end)
	}
	var left, right [][]string // blocks, newest first
	ln, rn := 0, 0
	step, where := -1, ""
	heading := func() []string {
		t := fmt.Sprintf("Step %d", step)
		if where != "" {
			t += " · " + live.Words(where)
		}
		return []string{theme.Subtitle.Render(components.Cut(t, lw))}
	}
	for i := end - 1; i >= st.First() && (ln < rows || rn < rows); i-- {
		e, _ := st.At(i)
		if !m.shows(e) {
			continue
		}
		if step >= 0 && (e.Step != step || e.Location != where) {
			left = append(left, heading())
			ln++
		}
		step, where = e.Step, e.Location

		var b []string
		who := theme.AgentName.Render(e.Name)
		if e.Kind == live.KindTurn {
			b = append(b, who+theme.MutedText.Render("  "+e.Emotion))
			if e.Speech != "" {
				b = append(b, components.Indented(components.Styled(components.WrapMax("“"+e.Speech+"”", lw-2, 10), lipgloss.NewStyle().Foreground(theme.Text)), "  ")...)
			}
			if e.Action != "" {
				b = append(b, components.Indented(components.Styled(components.WrapMax("("+e.Action+")", lw-2, 4), theme.TokenText), "  ")...)
			}
		} else {
			b = components.Styled(components.WrapMax(e.Name+" "+e.Text, lw, 6), theme.TokenText)
		}
		left = append(left, b)
		ln += len(b)

		if e.Thought != "" {
			t := append([]string{who + theme.MutedText.Render(fmt.Sprintf("  step %d", e.Step))},
				components.Indented(components.Styled(components.WrapMax(e.Thought, rw-2, 10), lipgloss.NewStyle().Foreground(theme.Secondary).Italic(true)), "  ")...)
			right = append(right, t)
			rn += len(t)
		}
	}
	if step >= 0 {
		left = append(left, heading())
	}
	if stage = tail(left, rows); len(stage) == 0 {
		stage = []string{theme.MutedText.Render("Nobody has said or done anything yet.")}
	}
	if thoughts = tail(right, rows); len(thoughts) == 0 {
		thoughts = components.Styled(components.Wrap("No thoughts recorded yet. They arrive with each finished turn.", rw), theme.MutedText)
	}
	return stage, thoughts
}

// tail puts blocks collected newest first back in order and keeps the last rows.
func tail(blocks [][]string, rows int) []string {
	var out []string
	for i := len(blocks) - 1; i >= 0; i-- {
		out = append(out, blocks[i]...)
	}
	if len(out) > rows {
		out = out[len(out)-rows:]
	}
	return out
}

// notes lists what the engine observed rather than what anyone said.
func (m TheaterModel) notes(width int) string {
	st := m.s.state
	var lines []string
	for i := len(st.Contagions) - 1; i >= 0 && len(lines) < notesHeight-2; i-- {
		c := st.Contagions[i]
		verb := "unsettled"
		if c.Calmed {
			verb = "calmed"
		}
		lines = append(lines, components.Sides(theme.MutedText.Render(fmt.Sprintf("step %-3d ", c.Step))+
			theme.TokenText.Render(fmt.Sprintf("%s %s %s", c.From, verb, c.To)),
			theme.TokenText.Render(fmt.Sprintf("stress %d -> %d", c.Before, c.After)), width-4))
	}
	if len(lines) == 0 {
		lines = []string{theme.MutedText.Render("Stress passing from one person to another is noted here.")}
	}
	return components.Box(theme.Subtitle.Render("Director's notes"), panels.Hazard(st, 10), lines, width, notesHeight, theme.Dim)
}

func (m TheaterModel) hints() []key.Binding {
	hold := kb("Space", "hold", "space")
	if m.held {
		hold = kb("Space", "follow", "space")
	}
	return append([]key.Binding{hold}, footerBindingsForScreen(ScreenTheater)[1:]...)
}
