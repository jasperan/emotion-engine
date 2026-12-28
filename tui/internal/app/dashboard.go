package app

import (
	"fmt"
	"strconv"
	"strings"

	"charm.land/bubbles/v2/key"
	tea "charm.land/bubbletea/v2"
	"charm.land/lipgloss/v2"
	"github.com/jasperan/emotion-engine/tui/internal/api"
	"github.com/jasperan/emotion-engine/tui/internal/components"
	"github.com/jasperan/emotion-engine/tui/internal/live"
	"github.com/jasperan/emotion-engine/tui/internal/panels"
	"github.com/jasperan/emotion-engine/tui/internal/theme"
)

// wideFrom is the width from which person cards fit beside a panel. Below it
// the left side becomes a plain list of people.
const wideFrom = 110

// PanelMode selects what the right side of the dashboard shows.
type PanelMode int

const (
	PanelFeed PanelMode = iota
	PanelMap
	PanelRelationships
	PanelNegotiations
	PanelSocialDynamics
	PanelNetwork
	PanelTelemetry
	panelModeCount // sentinel for modulo arithmetic
)

var panelModeNames = [...]string{"Feed", "Map", "Relationships", "Negotiations", "Social", "Network", "Telemetry"}

func (p PanelMode) String() string { return panelModeNames[p] }

// DashboardModel is the live view of one run.
type DashboardModel struct {
	s        *session
	readOnly bool

	grid     bool
	panel    PanelMode
	selected int
	mind     bool // the selected person fills the left side
	scroll   int  // of the mind view
	filter   panels.Filter
	network  panels.NetworkMode
	anchor   int // feed position being read, or -1 to follow the run
	negTop   int
	width    int
	height   int
	stopping bool // s was pressed once and waits for confirmation
}

// NewDashboardModel creates a dashboard on a session.
func NewDashboardModel(s *session, readOnly bool) DashboardModel {
	return DashboardModel{s: s, readOnly: readOnly, anchor: -1}
}

// Update handles key input; the session handles everything the backend sends.
func (m DashboardModel) Update(msg tea.Msg) (DashboardModel, tea.Cmd) {
	switch msg := msg.(type) {
	case tea.WindowSizeMsg:
		m.width, m.height = msg.Width, msg.Height
	case tea.KeyPressMsg:
		m.s.notice = ""
		return m.handleKey(msg)
	}
	return m, nil
}

func (m DashboardModel) handleKey(msg tea.KeyPressMsg) (DashboardModel, tea.Cmd) {
	pressed := msg.String()
	confirmed := m.stopping && pressed == "s"
	m.stopping = false
	st := m.s.state

	switch pressed {
	case "tab":
		m.panel = (m.panel + 1) % panelModeCount
	case "shift+tab":
		m.panel = (m.panel - 1 + panelModeCount) % panelModeCount

	case "f":
		// The filter belongs to the feed; pressing it elsewhere goes there
		// instead of changing something out of sight.
		if m.panel == PanelFeed {
			m.filter = (m.filter + 1) % panels.FilterCount
		}
		m.panel, m.anchor = PanelFeed, -1
	case "n":
		if m.panel == PanelNetwork {
			m.network = (m.network + 1) % panels.NetworkModes
		}
		m.panel = PanelNetwork
	case "g":
		m.grid, m.mind = !m.grid, false

	case "t":
		return m, switchToData(ScreenTheater, m.s.runID)
	case "r":
		if live.Finished(st.Status) {
			return m, switchToData(ScreenReplay, m.s.runID)
		}
		m.s.notice = "Replay opens when the run has finished."

	// v2 renders the space key as "space", not " "; accept both.
	case " ", "space":
		return m.pause()
	case "s":
		return m.stop(confirmed)

	case "1", "2", "3", "4", "5", "6", "7", "8", "9":
		if i := int(pressed[0] - '1'); i < len(st.People) {
			m.selected, m.scroll = i, 0
		}
	case "left", "h":
		m = m.cycle(-1)
	case "right", "l":
		m = m.cycle(1)
	case "enter":
		if len(st.People) > 0 {
			m.mind, m.scroll, m.grid = !m.mind, 0, false
		}

	case "up", "k":
		m = m.move(-1)
	case "down", "j":
		m = m.move(1)
	case "pgup":
		m = m.move(-10)
	case "pgdown":
		m = m.move(10)
	case "end", "G":
		m.anchor = -1

	case "q", "esc":
		if m.mind {
			m.mind = false
			return m, nil
		}
		return m, switchTo(ScreenScenarios)
	}
	return m, nil
}

// cycle selects the next or previous person, wrapping around.
func (m DashboardModel) cycle(by int) DashboardModel {
	if n := len(m.s.state.People); n > 0 {
		m.selected, m.scroll = (m.selected+by+n)%n, 0
	}
	return m
}

// move scrolls whatever j/k applies to: the open mind view, the negotiations,
// or the feed.
func (m DashboardModel) move(by int) DashboardModel {
	st := m.s.state
	left, h := m.leftWidth(m.width), m.height-2
	switch {
	case m.mind && len(st.People) > 0:
		_, end := panels.Mind(st, m.person(), 0, left, h)
		m.scroll = min(max(m.scroll+by, 0), end)
	case m.panel == PanelNegotiations:
		_, end := panels.Negotiations(st, 0, m.width-left, h)
		m.negTop = min(max(m.negTop+by, 0), end)
	case m.panel == PanelFeed:
		m.anchor = moveAnchor(m.s.state, m.filter, m.anchor, by)
	}
	return m
}

// person is the selected index, kept inside the cast.
func (m DashboardModel) person() int {
	return min(m.selected, max(len(m.s.state.People)-1, 0))
}

// leftWidth is the share of the window the people get.
func (m DashboardModel) leftWidth(width int) int {
	switch {
	case width >= wideFrom:
		return width * 52 / 100
	case m.mind:
		return width
	}
	return 28
}

// moveAnchor moves the reading position over entries the filter shows. Reaching
// the newest entry goes back to following the run.
func moveAnchor(s *live.State, f panels.Filter, anchor, by int) int {
	pos, dir := anchor, 1
	if pos < 0 {
		pos = s.Seq()
	}
	pos = max(pos, s.First()+1)
	if by < 0 {
		dir, by = -1, -by
	}
	for ; by > 0; by-- {
		// pos-1 is the newest visible entry; look for the next one that shows.
		i := pos - 1 + dir
		for ; i >= s.First() && i < s.Seq(); i += dir {
			if e, _ := s.At(i); f.Shows(e) {
				break
			}
		}
		if i < s.First() {
			return pos
		}
		if i >= s.Seq() {
			return -1
		}
		pos = i + 1
	}
	if pos >= s.Seq() {
		return -1
	}
	return pos
}

func (m DashboardModel) pause() (DashboardModel, tea.Cmd) {
	st := m.s.state
	switch {
	case m.readOnly:
		m.s.notice = "This is a read-only session."
	case m.s.run == nil:
	case st.Status == "pending":
		m.s.intent = "starting"
		return m, m.s.control("start")
	case live.Finished(st.Status):
		m.s.notice = "The run has finished. r replays it."
	case st.Status == "paused" && !st.LoadedInEngine:
		m.s.notice = "The backend was restarted and no longer holds this run, so it cannot be resumed."
	case st.Status == "paused":
		m.s.intent = "resuming"
		return m, m.s.control("resume")
	default:
		m.s.intent = "pausing after this step"
		return m, m.s.control("pause")
	}
	return m, nil
}

func (m DashboardModel) stop(confirmed bool) (DashboardModel, tea.Cmd) {
	switch {
	case m.readOnly:
		m.s.notice = "This is a read-only session."
	case m.s.run == nil:
	case m.s.state.Status == "pending":
		m.s.notice = "This run has not started yet. Space starts it."
	case live.Finished(m.s.state.Status):
		m.s.notice = "The run has already finished. r replays it."
	case !confirmed:
		m.stopping = true
		m.s.notice = "Stop this run for good? Press s again to stop, any other key to keep it running."
	default:
		m.s.intent = "stopping"
		return m, m.s.control("stop")
	}
	return m, nil
}

// View renders the dashboard.
func (m DashboardModel) View(width, height int) string {
	if m.s.err != nil {
		return failure(width, height, "This run could not be opened", m.s.err)
	}
	if m.s.run == nil {
		return lipgloss.Place(width, height, lipgloss.Center, lipgloss.Center, theme.MutedText.Render("Loading the run..."))
	}
	st := m.s.state
	h := height - 2
	sel, lw := m.person(), m.leftWidth(width)

	var body string
	switch {
	case m.mind && lw == width && len(st.People) > 0:
		body, _ = panels.Mind(st, sel, m.scroll, width, h)
	case m.grid:
		body = panels.Grid(st, sel, width, h)
	default:
		var left string
		switch {
		case m.mind && len(st.People) > 0:
			left, _ = panels.Mind(st, sel, m.scroll, lw, h)
		case width >= wideFrom:
			left = panels.Panes(st, sel, lw, h)
		default:
			left = panels.Roster(st, sel, lw, h)
		}
		body = lipgloss.JoinHorizontal(lipgloss.Top, left, m.right(sel, width-lw, h))
	}
	return runHeader(m.s, width) + "\n" + body + "\n" + m.footer(width)
}

func (m DashboardModel) right(sel, w, h int) string {
	st := m.s.state
	switch m.panel {
	case PanelMap:
		return panels.Map(st, w, h)
	case PanelRelationships:
		return panels.Relationships(st, sel, w, h)
	case PanelNegotiations:
		view, _ := panels.Negotiations(st, m.negTop, w, h)
		return view
	case PanelSocialDynamics:
		return panels.Social(st, false, w, h)
	case PanelNetwork:
		return panels.Network(st, m.network, w, h)
	case PanelTelemetry:
		return panels.Telemetry(st, false, w, h)
	}
	worldH := panels.WorldHeight(st, w, h)
	feed := ""
	if st.Status == "pending" {
		feed = panels.NotStarted(!m.readOnly, w, h-worldH)
	} else {
		feed = panels.Feed(st, m.filter, m.anchor, w, h-worldH)
	}
	return feed + "\n" + panels.World(st, w, worldH)
}

// runHeader is the top line of the live screens: which run, how far, and
// whether the connection and the model are working.
func runHeader(s *session, width int) string {
	st := s.state
	status, step := st.Status, "step "+progress(st.Step, st.MaxSteps)
	if status == "pending" {
		status, step = "not started", "up to "+count(st.MaxSteps, "step")
		if st.MaxSteps < 1 {
			step = ""
		}
	}
	status = lipgloss.NewStyle().Foreground(theme.StatusColor(st.Status)).Render(status)
	if s.intent != "" {
		status = theme.HazardMedium.Render(s.intent)
	}
	left := " " + theme.Title.Render(s.label())
	for _, part := range []string{status, step, panels.Hazard(st, 0), theme.TokenText.Render(modeName(s.run))} {
		if part != "" {
			left += "  " + part
		}
	}

	var right []string
	if canned(s.run) {
		right = append(right, theme.HazardMedium.Render(cannedNote))
	}
	if n, _ := panels.Failing(st); n > 0 {
		right = append(right, theme.ErrorText.Render(fmt.Sprintf("model failing for %d of %d", n, len(st.People))))
	}
	if rate := s.speed.CurrentRate() / charsPerToken; rate > 0 {
		right = append(right, theme.StatusActive.Render(s.speed.Sparkline(12))+fmt.Sprintf(" ~%.0f tok/s", rate))
	}
	if !s.connected && !live.Finished(st.Status) {
		right = append(right, theme.ErrorText.Render("connection lost, retrying"))
	}
	return bar(components.Sides(left, strings.Join(right, "  ")+" ", width), width)
}

// progress is "3/8", or just the step when the run has no usable limit.
func progress(step, limit int) string {
	if limit < 1 {
		return strconv.Itoa(step)
	}
	return fmt.Sprintf("%d/%d", step, limit)
}

// cannedNote is short because the top line has to fit 80 columns with everything else.
const cannedNote = "no model"

// canned reports that no language model answered for the people of a run.
func canned(r *api.RunResponse) bool { return r != nil && r.LLMBackend == "stub" }

// modeName is the mode a run used, or "" when the server does not say.
func modeName(r *api.RunResponse) string {
	switch {
	case r == nil || r.Grounded == nil:
		return ""
	case *r.Grounded:
		return "grounded"
	}
	return "older mode"
}

// bar paints one full-width line with the bar background.
func bar(content string, width int) string {
	return theme.StatusBar.Width(width).MaxWidth(width).Render(content)
}

func (m DashboardModel) footer(width int) string {
	return runFooter(m.s, width, m.hints())
}

// runFooter shows a notice when there is one, and the keys otherwise.
func runFooter(s *session, width int, hints []key.Binding) string {
	if s.notice != "" {
		return bar(" "+theme.HazardMedium.Render(components.Cut(s.notice, width-2)), width)
	}
	return bar(" "+hintBar(width-2, hints), width)
}

// hints lists the keys that do something right now, most useful first.
func (m DashboardModel) hints() []key.Binding {
	if m.mind {
		return []key.Binding{
			kb("h/l", "next person", "h", "l"),
			kb("j/k", "scroll", "j", "k"),
			kb("q/Esc", "close", "q", "esc"),
			kb("Tab", "panel", "tab"),
			kb("F1", "help", "f1"),
		}
	}
	out := []key.Binding{kb("Tab", "panel", "tab"), kb("Enter", "mind", "enter")}
	switch {
	case m.s.state.Status == "pending":
		if !m.readOnly {
			out = append([]key.Binding{kb("Space", "start", "space")}, out...)
		}
	case live.Finished(m.s.state.Status):
		out = append(out, kb("r", "replay", "r"))
	case m.readOnly:
	case m.s.state.Status == "paused":
		out = append(out, kb("Space", "resume", "space"), kb("s", "stop", "s"))
	default:
		out = append(out, kb("Space", "pause", "space"), kb("s", "stop", "s"))
	}
	out = append(out, kb("q/Esc", "back", "q", "esc"), kb("F1", "help", "f1"))
	switch m.panel {
	case PanelFeed:
		out = append(out, kb("f", "filter", "f"), kb("j/k", "scroll", "j", "k"))
	case PanelNetwork:
		out = append(out, kb("n", "switch", "n"))
	case PanelNegotiations:
		out = append(out, kb("j/k", "scroll", "j", "k"))
	}
	return append(out, kb("h/l", "person", "h", "l"), kb("g", "grid", "g"), kb("t", "theater", "t"))
}
