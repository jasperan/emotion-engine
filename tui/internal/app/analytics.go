package app

import (
	"fmt"
	"sort"
	"strings"

	tea "charm.land/bubbletea/v2"
	"charm.land/lipgloss/v2"
	"github.com/jasperan/emotion-engine/tui/internal/api"
	c "github.com/jasperan/emotion-engine/tui/internal/components"
	"github.com/jasperan/emotion-engine/tui/internal/theme"
)

type analyticsLoadedMsg struct {
	runs  []api.RunResponse
	names map[string]string
	err   error
}

// datalakeMsg arrives on its own: the datalake is optional, often off, and
// slow to give up when its database is down.
type datalakeMsg struct {
	stats map[string]interface{}
	err   error
}

// AnalyticsModel compares runs with each other: the same scenario run again
// with another seed or model is one row below the first.
type AnalyticsModel struct {
	client *api.Client
	back   Screen

	loaded    bool
	runs      []api.RunResponse
	names     map[string]string
	datalake  string   // one line about the datalake, if it is switched on
	scenarios []string // "" first, for all of them
	filter    int
	selected  int
	err       error
}

// NewAnalyticsModel creates a fresh analytics screen.
func NewAnalyticsModel(client *api.Client) AnalyticsModel {
	return AnalyticsModel{client: client, back: ScreenScenarios}
}

// Init fetches the runs, and the datalake totals where there are any.
func (m AnalyticsModel) Init() tea.Cmd {
	client := m.client
	return tea.Batch(
		func() tea.Msg {
			runs, names, err := listRuns(client, 200)
			return analyticsLoadedMsg{runs: runs, names: names, err: err}
		},
		func() tea.Msg {
			stats, err := client.DatalakeStats()
			return datalakeMsg{stats, err}
		},
	)
}

// listRuns returns recent runs with the names of their scenarios.
func listRuns(client *api.Client, limit int) ([]api.RunResponse, map[string]string, error) {
	runs, err := client.ListRuns(limit)
	if err != nil {
		return nil, nil, err
	}
	names := map[string]string{}
	if list, err := client.ListScenarios(); err == nil {
		for _, s := range list {
			names[s.ID] = scenarioName(s.Name)
		}
	}
	return runs, names, nil
}

// nameOfScenario falls back to the id, for runs whose scenario was deleted.
func nameOfScenario(names map[string]string, id string) string {
	if n := names[id]; n != "" {
		return n
	}
	return "scenario " + shortID(id)
}

// scenarioOf is what a run's scenario was called when it ran, or else is called now.
func scenarioOf(r api.RunResponse, names map[string]string) string {
	if r.Scenario != "" {
		return scenarioName(r.Scenario)
	}
	return nameOfScenario(names, r.ScenarioID)
}

// shown returns the runs the filter lets through.
func (m AnalyticsModel) shown() []api.RunResponse {
	if m.filter == 0 || m.filter >= len(m.scenarios) {
		return m.runs
	}
	var out []api.RunResponse
	for _, r := range m.runs {
		if r.ScenarioID == m.scenarios[m.filter] {
			out = append(out, r)
		}
	}
	return out
}

// Update handles messages and key input.
func (m AnalyticsModel) Update(msg tea.Msg) (AnalyticsModel, tea.Cmd) {
	switch msg := msg.(type) {
	case analyticsLoadedMsg:
		m.loaded, m.err = true, msg.err
		m.runs, m.names = msg.runs, msg.names
		m.scenarios = []string{""}
		seen := map[string]bool{}
		for _, r := range m.runs {
			if !seen[r.ScenarioID] {
				seen[r.ScenarioID] = true
				m.scenarios = append(m.scenarios, r.ScenarioID)
			}
		}
		rest := m.scenarios[1:]
		sort.Slice(rest, func(i, j int) bool {
			return nameOfScenario(m.names, rest[i]) < nameOfScenario(m.names, rest[j])
		})

	case datalakeMsg:
		if n, ok := msg.stats["total_runs"].(float64); ok {
			m.datalake = fmt.Sprintf("The datalake holds %.0f runs.", n)
		} else if msg.err != nil && !strings.Contains(msg.err.Error(), "not enabled") {
			m.datalake = "The datalake is switched on but did not answer."
		}

	case tea.KeyPressMsg:
		runs := m.shown()
		switch msg.String() {
		case "q", "esc":
			return m, switchTo(m.back)
		case "s":
			if len(m.scenarios) > 0 {
				m.filter, m.selected = (m.filter+1)%len(m.scenarios), 0
			}
		case "j", "down":
			m.selected = min(m.selected+1, max(len(runs)-1, 0))
		case "k", "up":
			m.selected = max(m.selected-1, 0)
		case "enter":
			if m.selected < len(runs) {
				return m, switchToData(ScreenReplay, runs[m.selected].ID)
			}
		}
	}
	return m, nil
}

// metric reads one number from a run's final metrics.
func metric(r api.RunResponse, key string) (float64, bool) {
	v, ok := r.Metrics[key].(float64)
	return v, ok
}

func metricText(r api.RunResponse, key string) string {
	if v, ok := metric(r, key); ok {
		return fmt.Sprintf("%.3g", v)
	}
	return "-"
}

// View renders the analytics screen.
func (m AnalyticsModel) View(width, height int) string {
	if m.err != nil {
		return failure(width, height, "The runs could not be loaded", m.err)
	}
	if !m.loaded {
		return lipgloss.Place(width, height, lipgloss.Center, lipgloss.Center, theme.MutedText.Render("Loading runs..."))
	}
	runs := m.shown()
	if len(runs) == 0 {
		return noRuns(width, height)
	}

	which := "all scenarios"
	if m.filter > 0 {
		which = nameOfScenario(m.names, m.scenarios[m.filter])
	}
	top := bar(c.Sides(" "+theme.Title.Render("Analytics")+"  "+which, theme.MutedText.Render(count(len(runs), "run")+" "), width), width)
	foot := bar(" "+hintBar(width-2, footerBindingsForScreen(ScreenAnalytics)), width)

	sumH := 9
	listH := height - 2 - sumH
	iw, ih := c.BoxInner(width, listH)

	// Everything but the scenario has a fixed width; the scenario gives way.
	const cols = "%-9s %-*s %6s %-9s %5s %6s %6s %6s %5s"
	nameW := min(max(iw-60, 6), 40)
	lines := []string{theme.MutedText.Render(fmt.Sprintf(cols, "run", nameW, c.Cut("scenario", nameW), "seed", "status", "steps", "health", "stress", "hazard", "said"))}
	from := 0
	if room := ih - 1; m.selected >= room {
		from = m.selected - room + 1
	}
	for i := from; i < len(runs) && len(lines) < ih; i++ {
		r := runs[i]
		seed := "-"
		if r.Seed != nil {
			seed = fmt.Sprint(*r.Seed)
		}
		name := scenarioOf(r, m.names)
		row := fmt.Sprintf(cols, "#"+shortID(r.ID), nameW, c.Pad(name, nameW), c.Cut(seed, 6), r.Status, fmt.Sprint(r.CurrentStep),
			metricText(r, "avg_health"), metricText(r, "avg_stress"), metricText(r, "hazard_level"), metricText(r, "message_count"))
		st := theme.TokenText
		if i == m.selected {
			st = lipgloss.NewStyle().Foreground(theme.Bg).Background(theme.Primary)
		}
		lines = append(lines, st.Render(c.Cut(row, iw)))
	}
	list := c.Box(theme.Subtitle.Render("Runs")+theme.MutedText.Render(" · final averages, 0-10"), "", lines, width, listH, theme.Dim)
	return top + "\n" + list + "\n" + m.summary(runs[min(m.selected, len(runs)-1)], width, sumH) + "\n" + foot
}

// summary sets the selected run against the other completed runs of its
// scenario, which is the comparison the screen is for.
func (m AnalyticsModel) summary(sel api.RunResponse, w, h int) string {
	iw, _ := c.BoxInner(w, h)
	peers := 0
	for _, r := range m.runs {
		if r.ID != sel.ID && r.ScenarioID == sel.ScenarioID && r.Status == "completed" {
			peers++
		}
	}
	lines := []string{theme.MutedText.Render("Against " + count(peers, "other completed run") + " of the same scenario:")}
	labelW := 16
	for _, row := range [][2]string{{"avg_health", "average health"}, {"avg_stress", "average stress"}, {"message_count", "messages"}} {
		lo, hi, sum, n := 0.0, 0.0, 0.0, 0
		for _, r := range m.runs {
			v, ok := metric(r, row[0])
			if r.ID == sel.ID || r.ScenarioID != sel.ScenarioID || r.Status != "completed" || !ok {
				continue
			}
			if n == 0 || v < lo {
				lo = v
			}
			if n == 0 || v > hi {
				hi = v
			}
			sum += v
			n++
		}
		if n == 0 {
			continue
		}
		others := fmt.Sprintf("   mean %.3g, from %.3g to %.3g", sum/float64(n), lo, hi)
		switch {
		case n > 1 && lo == hi:
			others = fmt.Sprintf("   all others: %.3g", lo)
		case n == 1:
			others = fmt.Sprintf("   the other run: %.3g", lo)
		}
		lines = append(lines, c.Cut(theme.TokenText.Render(c.Pad(row[1], labelW))+
			theme.Title.Render(fmt.Sprintf("%8s", metricText(sel, row[0])))+
			theme.MutedText.Render(others), iw))
	}
	if len(lines) == 1 {
		lines = []string{theme.MutedText.Render("No other completed run of this scenario yet, so there is nothing to compare with.")}
	} else {
		lines = append(lines, theme.MutedText.Render(c.Cut("Each run had its own disaster. For a fair comparison: emotionsim whatif", iw)))
	}
	if !sel.CreatedAt.IsZero() {
		lines = append(lines, theme.MutedText.Render("started "+when(sel)))
	}
	if m.datalake != "" {
		lines = append(lines, theme.MutedText.Render(m.datalake))
	}
	return c.Box(theme.Subtitle.Render("#"+shortID(sel.ID))+" "+theme.AgentName.Render(scenarioOf(sel, m.names)), "", lines, w, h, theme.Dim)
}

// when formats a run's creation time. The backend stores UTC without a zone.
func when(r api.RunResponse) string { return r.CreatedAt.Local().Format("Jan 2 15:04") }

func count(n int, noun string) string {
	if n == 1 {
		return "1 " + noun
	}
	return fmt.Sprintf("%d %ss", n, noun)
}

// noRuns is what the screens about past runs show before there are any.
func noRuns(width, height int) string {
	body := lipgloss.JoinVertical(lipgloss.Center,
		theme.Title.Render("No runs yet"),
		theme.MutedText.Render("Pick a scenario and start one; it will be listed here."),
		"",
		theme.KeyName.Render("q/Esc")+theme.KeyHint.Render(" back"))
	return lipgloss.Place(width, height, lipgloss.Center, lipgloss.Center, body)
}
