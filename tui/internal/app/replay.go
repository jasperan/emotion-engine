package app

import (
	"fmt"
	"math"
	"sort"
	"strings"
	"time"

	tea "charm.land/bubbletea/v2"
	"charm.land/lipgloss/v2"
	"github.com/jasperan/emotion-engine/tui/internal/api"
	"github.com/jasperan/emotion-engine/tui/internal/components"
	"github.com/jasperan/emotion-engine/tui/internal/live"
	"github.com/jasperan/emotion-engine/tui/internal/panels"
	"github.com/jasperan/emotion-engine/tui/internal/theme"
)

type replayLoadedMsg struct {
	runID string
	data  sessionLoadedMsg
}

type replayTickMsg struct{ gen int }

// replayPanel is what the right side of the replay shows.
type replayPanel int

const (
	replayPeople replayPanel = iota
	replayMap
	replayRelationships
	replayNegotiations
	replaySocial
	replayNetwork
	replayEvaluation
	replayPanelCount
)

const (
	fastest = 250 * time.Millisecond
	slowest = 5 * time.Second
)

// ReplayModel steps through the recorded steps of a run.
type ReplayModel struct {
	client *api.Client
	runID  string
	back   Screen

	run      *api.RunResponse
	title    string
	agents   []api.AgentStatus
	steps    []api.StepResponse
	messages map[int][]api.MessageResponse
	err      error

	state *live.State // the run as it stood after steps[pos]
	pos   int

	playing  bool
	gen      int // discards ticks scheduled before the last pause or speed change
	speed    time.Duration
	showDiff bool
	panel    replayPanel
	selected int
	network  panels.NetworkMode
	scroll   int
	width    int
	height   int
}

// NewReplayModel creates a new replay model for the given run ID.
func NewReplayModel(client *api.Client, runID string) ReplayModel {
	return ReplayModel{client: client, runID: runID, back: ScreenHistory, speed: time.Second, state: live.New()}
}

// Init fetches the run's records.
func (m ReplayModel) Init() tea.Cmd {
	client, runID := m.client, m.runID
	return func() tea.Msg { return replayLoadedMsg{runID: runID, data: loadRun(client, runID)} }
}

// tick schedules the next automatic step.
func (m ReplayModel) tick() tea.Cmd {
	gen := m.gen
	return tea.Tick(m.speed, func(time.Time) tea.Msg { return replayTickMsg{gen} })
}

// Update processes messages for the replay screen.
func (m ReplayModel) Update(msg tea.Msg) (ReplayModel, tea.Cmd) {
	switch msg := msg.(type) {
	case replayLoadedMsg:
		if msg.runID != m.runID {
			return m, nil
		}
		if msg.data.err != nil {
			m.err = msg.data.err
			return m, nil
		}
		d := msg.data
		m.run, m.title, m.agents, m.steps = d.run, d.title, d.agents, d.steps
		m.messages = map[int][]api.MessageResponse{}
		for _, x := range d.messages {
			m.messages[x.StepIndex] = append(m.messages[x.StepIndex], x)
		}
		return m.seek(0), nil

	case replayTickMsg:
		if !m.playing || msg.gen != m.gen {
			return m, nil
		}
		m = m.seek(m.pos + 1)
		if m.pos >= len(m.steps)-1 {
			m.playing = false
			return m, nil
		}
		return m, m.tick()

	case tea.WindowSizeMsg:
		m.width, m.height = msg.Width, msg.Height

	case tea.KeyPressMsg:
		return m.handleKey(msg)
	}
	return m, nil
}

// seek moves to a step. Everything shown is accumulated from step 1, so going
// back rebuilds the state and going forward only adds the steps in between.
func (m ReplayModel) seek(to int) ReplayModel {
	if len(m.steps) == 0 {
		return m
	}
	to = min(max(to, 0), len(m.steps)-1)
	from := m.pos + 1
	if m.state.StepsCounted == 0 || to < m.pos {
		m.state = live.New()
		m.state.SetAgents(m.agents)
		m.state.Status, m.state.MaxSteps = m.run.Status, m.run.MaxSteps
		from = 0
	}
	for i := from; i <= to; i++ {
		m.state.Record(m.steps[i], m.messages[m.steps[i].StepIndex])
	}
	if to != m.pos {
		m.scroll = 0
	}
	m.pos = to
	return m
}

func (m ReplayModel) handleKey(msg tea.KeyPressMsg) (ReplayModel, tea.Cmd) {
	last := len(m.steps) - 1
	jump := func(to int) (ReplayModel, tea.Cmd) {
		m.playing = false
		return m.seek(to), nil
	}
	switch k := msg.String(); k {
	case "left", "h":
		return jump(m.pos - 1)
	case "right", "l":
		return jump(m.pos + 1)
	case "H", "shift+left":
		return jump(m.pos - 5)
	case "L", "shift+right":
		return jump(m.pos + 5)
	case "home":
		return jump(0)
	case "end":
		return jump(last)
	case "e":
		m.panel = replayEvaluation
		return jump(last)

	// v2 renders the space key as "space", not " "; accept both.
	case " ", "space":
		m.gen++
		if m.playing = !m.playing; !m.playing || last < 1 {
			m.playing = false
			return m, nil
		}
		if m.pos >= last {
			m = m.seek(0) // play again from the start
		}
		return m, m.tick()
	case "+", "=":
		return m.setSpeed(m.speed / 2)
	case "-":
		return m.setSpeed(m.speed * 2)

	case "d":
		m.showDiff = !m.showDiff
	case "tab":
		m.panel = (m.panel + 1) % replayPanelCount
	case "shift+tab":
		m.panel = (m.panel - 1 + replayPanelCount) % replayPanelCount
	case "n":
		if m.panel == replayNetwork {
			m.network = (m.network + 1) % panels.NetworkModes
		}
		m.panel = replayNetwork
	case "1", "2", "3", "4", "5", "6", "7", "8", "9":
		if i := int(k[0] - '1'); i < len(m.state.People) {
			m.selected, m.panel = i, replayRelationships
		}
	case "down", "j":
		_, end := panels.Step(m.state, 0, replayLeft(m.width), m.height-3)
		m.scroll = min(m.scroll+1, end)
	case "up", "k":
		m.scroll = max(m.scroll-1, 0)
	case "q", "esc":
		return m, switchTo(m.back)
	}
	return m, nil
}

func (m ReplayModel) setSpeed(d time.Duration) (ReplayModel, tea.Cmd) {
	m.speed = min(max(d, fastest), slowest)
	if !m.playing {
		return m, nil
	}
	m.gen++
	return m, m.tick()
}

// View renders the replay screen.
func (m ReplayModel) View(width, height int) string {
	if m.err != nil {
		return failure(width, height, "This run could not be opened", m.err)
	}
	if m.run == nil {
		return lipgloss.Place(width, height, lipgloss.Center, lipgloss.Center, theme.MutedText.Render("Loading the recording..."))
	}
	if len(m.steps) == 0 {
		return lipgloss.Place(width, height, lipgloss.Center, lipgloss.Center,
			theme.MutedText.Render("This run has no recorded steps, so there is nothing to replay.")+
				"\n\n"+theme.KeyName.Render("q/Esc")+theme.KeyHint.Render(" back"))
	}

	h := height - 3
	lw := replayLeft(width)
	rw := width - lw
	var left string
	if m.showDiff {
		left = panels.Changes(m.state, lw, h)
	} else {
		left, _ = panels.Step(m.state, m.scroll, lw, h)
	}
	body := lipgloss.JoinHorizontal(lipgloss.Top, left, m.right(rw, h))
	foot := bar(" "+hintBar(width-2, footerBindingsForScreen(ScreenReplay)), width)
	return m.transport(width) + "\n" + m.timeline(width) + "\n" + body + "\n" + foot
}

// replayLeft is the width of the step's story. In a small window the panels
// need the larger half, because tables cannot wrap.
func replayLeft(width int) int {
	if width < wideFrom {
		return width * 44 / 100
	}
	return width * 55 / 100
}

func (m ReplayModel) right(w, h int) string {
	s := m.state
	sel := min(m.selected, max(len(s.People)-1, 0))
	switch m.panel {
	case replayMap:
		return panels.Map(s, w, h)
	case replayRelationships:
		return panels.Relationships(s, sel, w, h)
	case replayNegotiations:
		view, _ := panels.Negotiations(s, 0, w, h)
		return view
	case replaySocial:
		return panels.Social(s, true, w, h)
	case replayNetwork:
		return panels.Network(s, m.network, w, h)
	case replayEvaluation:
		return m.evaluation(w, h)
	}
	worldH := panels.WorldHeight(s, w, h)
	return panels.PeopleTable(s, w, h-worldH) + "\n" + panels.World(s, w, worldH)
}

// transport is the top line: which run, where in it, and how fast it plays.
func (m ReplayModel) transport(width int) string {
	state := "paused"
	if m.playing {
		state = "playing"
	}
	id := "#" + shortID(m.runID)
	if m.title != "" {
		id = m.title + " " + id
	}
	kind := "replay"
	if canned(m.run) {
		kind = cannedNote
	}
	left := " " + theme.Title.Render(id) + "  " + theme.HazardMedium.Render(kind) + "  " +
		fmt.Sprintf("step %d of %d", m.steps[m.pos].StepIndex, m.steps[len(m.steps)-1].StepIndex)
	if mode := modeName(m.run); mode != "" {
		left += "  " + theme.TokenText.Render(mode)
	}
	right := theme.MutedText.Render(fmt.Sprintf("%s, %.2g s/step ", state, m.speed.Seconds()))
	return bar(components.Sides(left, right, width), width)
}

// timeline draws the average stress of every step and marks the current one.
func (m ReplayModel) timeline(width int) string {
	label := " average stress "
	room := width - len(label) - 8
	n := len(m.steps)
	cols := min(n, room)
	var sb strings.Builder
	at := m.pos * cols / n
	for i := 0; i < cols; i++ {
		// Several steps share a column on long runs; the highest one shows.
		peak := -1.0
		for j := i * n / cols; j < max((i+1)*n/cols, i*n/cols+1); j++ {
			if v, ok := m.steps[j].StepMetrics["avg_stress"].(float64); ok {
				peak = math.Max(peak, v)
			}
		}
		glyph := " "
		if peak >= 0 {
			glyph = string([]rune("▁▂▃▄▅▆▇█")[min(int(peak/10*8), 7)])
		}
		st := theme.MutedText
		switch {
		case i == at:
			st = lipgloss.NewStyle().Foreground(theme.Bg).Background(theme.Primary)
		case i < at:
			st = theme.Subtitle
		}
		sb.WriteString(st.Render(glyph))
	}
	now := ""
	if v, ok := m.steps[m.pos].StepMetrics["avg_stress"].(float64); ok {
		now = fmt.Sprintf(" %.1f/10", v)
	}
	return components.Pad(theme.MutedText.Render(label)+sb.String()+theme.TokenText.Render(now), width)
}

// evaluation shows what the evaluator wrote when the run ended.
func (m ReplayModel) evaluation(w, h int) string {
	iw, _ := components.BoxInner(w, h)
	ev := m.run.Evaluation
	var lines []string
	if e, ok := ev["error"].(string); ok && e != "" {
		lines = append(lines, components.Styled(components.Wrap("The evaluation failed: "+live.Clean(e), iw), theme.ErrorText)...)
	}
	if scores, ok := ev["scores"].(map[string]interface{}); ok && len(scores) > 0 {
		lines = append(lines, theme.Subtitle.Render("Scores the language model gave, out of 10"))
		for _, k := range sortedKeys(scores) {
			lines = append(lines, components.Sides(theme.TokenText.Render(live.Words(k)), fmt.Sprint(scores[k]), iw))
		}
	}
	if s, ok := ev["narrative"].(string); ok && s != "" {
		lines = append(lines, "", theme.Subtitle.Render("Its account of the run"))
		lines = append(lines, components.Styled(components.Wrap(live.Clean(s), iw), theme.TokenText)...)
	}
	for _, k := range []string{"highlights", "concerns", "recommendations"} {
		list, _ := ev[k].([]interface{})
		if len(list) == 0 {
			continue
		}
		lines = append(lines, "", theme.Subtitle.Render(strings.ToUpper(k[:1])+k[1:]))
		for _, x := range list {
			lines = append(lines, components.Styled(components.Wrap("- "+live.Clean(fmt.Sprint(x)), iw), theme.TokenText)...)
		}
	}
	if len(lines) == 0 {
		why := "The evaluator returned nothing for this run."
		if m.run.Status != "completed" {
			why = "Runs are only evaluated when they complete; this one is " + m.run.Status + "."
		}
		lines = components.Styled(components.Wrap(why, iw), theme.MutedText)
	}
	return components.Box(theme.Subtitle.Render("Evaluation"), "", lines, w, h, theme.Dim)
}

// sortedKeys returns the keys of a map in sorted order.
func sortedKeys(m map[string]interface{}) []string {
	keys := make([]string, 0, len(m))
	for k := range m {
		keys = append(keys, k)
	}
	sort.Strings(keys)
	return keys
}
