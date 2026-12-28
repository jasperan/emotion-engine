package app

import (
	"fmt"
	"regexp"
	"strings"

	tea "charm.land/bubbletea/v2"
	"charm.land/huh/v2"
	"charm.land/lipgloss/v2"
	"github.com/jasperan/emotion-engine/tui/internal/api"
	"github.com/jasperan/emotion-engine/tui/internal/components"
	"github.com/jasperan/emotion-engine/tui/internal/huhstyle"
	"github.com/jasperan/emotion-engine/tui/internal/live"
	"github.com/jasperan/emotion-engine/tui/internal/theme"
)

// --- Messages ---

type scenariosLoadedMsg struct {
	scenarios []api.ScenarioResponse
	err       error
}

const keyScenario = "scenario"

// scenarioSelection is the storage the scenario Select is bound to. It is a
// pointer for the same reason launcherAnswers is: the Elm architecture copies
// models by value, so a bound field must live where every copy can see it.
type scenarioSelection struct {
	id string
}

// scenarioOptionLabel is the option text for a scenario. The old list delegate
// drew the name, the agent count and the description on three lines; a Select
// option is a single line, so the count joins the label and the description is
// rendered beneath the form for the option under the cursor.
func scenarioOptionLabel(s api.ScenarioResponse) string {
	return scenarioName(s.Name) + "  (" + people(s) + ")"
}

// agentCount matches the head count the built-in scenarios carry in their name.
var agentCount = regexp.MustCompile(` \(\d+ agents?\)$`)

// scenarioName is a scenario's name without that head count, which the screens
// show themselves.
func scenarioName(name string) string {
	return agentCount.ReplaceAllString(live.Clean(name), "")
}

// people counts the humans in a scenario. The templates also hold the
// environment, which nobody would call a person.
func people(s api.ScenarioResponse) string {
	n := headCount(s)
	if n == 1 {
		return "1 person"
	}
	return fmt.Sprintf("%d people", n)
}

func headCount(s api.ScenarioResponse) int {
	n := 0
	for _, t := range s.AgentTemplates {
		if role, _ := t["role"].(string); role == "" || role == "human" {
			n++
		}
	}
	return n
}

// buildScenarioForm builds the scenario browser as a huh form.
func buildScenarioForm(scenarios []api.ScenarioResponse, sel *scenarioSelection) (*huh.Form, *huh.Select[string]) {
	opts := make([]huh.Option[string], 0, len(scenarios))
	for _, s := range scenarios {
		opts = append(opts, huh.NewOption(scenarioOptionLabel(s), s.ID))
	}

	selectField := huh.NewSelect[string]().
		Key(keyScenario).
		Title("Scenarios").
		Description("Pick a scenario to configure and launch.").
		Options(opts...).
		Value(&sel.id)

	form := huh.NewForm(huh.NewGroup(selectField)).
		WithTheme(huh.ThemeFunc(huhstyle.Theme)).
		WithAccessible(huhstyle.Accessible()).
		// The screen draws its own hint bar from footerBindingsForScreen, and
		// the F1 overlay documents the same keys. huh's footer would be a
		// second, differently-worded copy of the same hints.
		WithShowHelp(false)

	return form, selectField
}

// --- ScenarioModel ---

// ScenarioModel is the scenario browser screen.
type ScenarioModel struct {
	client    *api.Client
	scenarios []api.ScenarioResponse
	selection *scenarioSelection
	form      *huh.Form
	selectF   *huh.Select[string]
	loaded    bool
	readOnly  bool
	notice    string
	err       error

	// width and height are the last size reported by tea.WindowSizeMsg. The
	// form is sized from these in Update, because huh rebuilds a form's content
	// on Update and a width applied during View would land a frame too late.
	width  int
	height int
}

// NewScenarioModel creates a new scenario browser.
func NewScenarioModel(client *api.Client) ScenarioModel {
	return ScenarioModel{
		client:    client,
		selection: &scenarioSelection{},
	}
}

// Init fetches scenarios from the backend.
func (m ScenarioModel) Init() tea.Cmd {
	client := m.client
	return func() tea.Msg {
		scenarios, err := client.ListScenarios()
		return scenariosLoadedMsg{scenarios: scenarios, err: err}
	}
}

// Update handles list navigation and key input.
func (m ScenarioModel) Update(msg tea.Msg) (ScenarioModel, tea.Cmd) {
	switch msg := msg.(type) {
	case scenariosLoadedMsg:
		if msg.err != nil {
			m.err = msg.err
			return m, nil
		}
		// The options only exist once the scenarios are known, so the form is
		// built here rather than in the constructor.
		m.scenarios = msg.scenarios
		m.form, m.selectF = buildScenarioForm(msg.scenarios, m.selection)
		m.loaded = true
		m.resizeForm()
		return m, m.form.Init()

	case tea.WindowSizeMsg:
		m.width = msg.Width
		m.height = msg.Height
		m.resizeForm()
		// Still delegated to the form below, which is what rebuilds its content.

	case tea.KeyPressMsg:
		m.notice = ""
		if m.err != nil || len(m.scenarios) == 0 {
			// There is no form to take keys, but leaving must still work.
			switch msg.String() {
			case "h":
				return m, switchTo(ScreenHistory)
			case "a":
				return m, switchTo(ScreenAnalytics)
			case "r":
				m.err, m.loaded = nil, false
				return m, m.Init()
			case "q", "esc":
				return m, switchTo(ScreenSplash)
			}
			return m, nil
		}
		if m.readOnly && msg.String() == "enter" && m.selectF != nil && !m.selectF.GetFiltering() {
			m.notice = "This is a read-only session: h opens past and running runs."
			return m, nil
		}
		// The Select owns every key while its "/" filter is capturing input, so
		// the screen bindings only apply once filtering has stopped.
		if m.selectF != nil && !m.selectF.GetFiltering() {
			switch msg.String() {
			case "h":
				return m, switchTo(ScreenHistory)
			case "a":
				return m, switchTo(ScreenAnalytics)
			case "q", "esc":
				return m, switchTo(ScreenSplash)
			}
		}
	}

	if m.form == nil {
		return m, nil
	}

	model, cmd := m.form.Update(msg)
	if form, ok := model.(*huh.Form); ok {
		m.form = form
	}
	if m.form.State == huh.StateCompleted {
		return m, switchToData(ScreenLauncher, m.selection.id)
	}
	return m, cmd
}

// resizeForm applies the last reported terminal size to the form. It is a
// no-op until the form exists, so a size that arrives before the scenarios load
// is applied when the form is built.
func (m *ScenarioModel) resizeForm() {
	if m.form == nil {
		return
	}
	m.form.WithWidth(formContentWidth(m.width))
	m.form.WithHeight(formHeight(m.height))
	m.selectF.Height(selectHeight(m.height, len(m.scenarios)))
}

// hoveredScenario returns the scenario under the cursor.
func (m ScenarioModel) hoveredScenario() (api.ScenarioResponse, bool) {
	if m.selectF == nil {
		return api.ScenarioResponse{}, false
	}
	id, ok := m.selectF.Hovered()
	if !ok {
		return api.ScenarioResponse{}, false
	}
	for _, s := range m.scenarios {
		if s.ID == id {
			return s, true
		}
	}
	return api.ScenarioResponse{}, false
}

// View renders the scenario browser.
func (m ScenarioModel) View(width, height int) string {
	if m.err != nil {
		return failure(width, height, "The scenarios could not be loaded", m.err)
	}
	if !m.loaded {
		return lipgloss.Place(width, height, lipgloss.Center, lipgloss.Center,
			theme.MutedText.Render("Loading scenarios..."))
	}
	if len(m.scenarios) == 0 {
		return lipgloss.Place(width, height, lipgloss.Center, lipgloss.Center, lipgloss.JoinVertical(lipgloss.Center,
			theme.Title.Render("This backend has no scenarios"),
			theme.MutedText.Render("Add the built-in ones with: emotionsim scenarios --create-builtin"),
			"", theme.KeyName.Render("r")+theme.KeyHint.Render(" look again  ")+theme.KeyName.Render("q/Esc")+theme.KeyHint.Render(" back")))
	}

	contentWidth := formContentWidth(width)

	form := trimFormPad(m.form.View())
	// The description takes the rows the list leaves and no more, so a long one
	// cannot push the frame of the list off the screen.
	body := form
	if room := height - 1 - lipgloss.Height(form) - 1; room > 0 {
		if s, ok := m.hoveredScenario(); ok && s.Description != "" {
			lines := components.WrapMax(live.Clean(s.Description), contentWidth, room)
			body = lipgloss.JoinVertical(lipgloss.Left, body, "", theme.TokenText.Render(strings.Join(lines, "\n")))
		}
	}

	foot := " " + hintBar(width-2, footerBindingsForScreen(ScreenScenarios))
	if m.notice != "" {
		foot = " " + theme.HazardMedium.Render(components.Cut(m.notice, width-2))
	}
	return lipgloss.Place(width, height-1, lipgloss.Center, lipgloss.Center, body) + "\n" + bar(foot, width)
}
