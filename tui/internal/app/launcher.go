package app

import (
	"fmt"
	"strconv"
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

type scenarioDetailMsg struct {
	scenario *api.ScenarioResponse
	err      error
}

type runCreatedMsg struct {
	run *api.RunResponse
	err error
}

// --- Inference providers ---

// serverDefault leaves the choice to the backend, which uses LLM_BACKEND or
// whatever model server it finds.
const serverDefault = "default"

var inferenceProviders = []string{serverDefault, "vllm", "ollama", "openai"}

// providerLabels are the labels for the inline provider picker.
var providerLabels = map[string]string{
	serverDefault: "Backend default",
	"vllm":        "vLLM",
	"ollama":      "Ollama",
	"openai":      "OpenAI/OCA",
}

// The inline picker only shows the current choice, so the description names them all.
const providerDescription = "←/→ picks: Backend default, vLLM, Ollama, OpenAI/OCA (remote)."

// Form keys. The values are read back off the form on completion (and by tests)
// rather than off model fields, because LauncherModel is copied by value on
// every Update and bound field pointers would follow the copy, not the model.
const (
	keyMaxSteps = "maxsteps"
	keySeed     = "seed"
	keyMode     = "mode"
	keyProvider = "provider"
)

// usualSteps is how long a run is unless told otherwise. The built-in scenarios
// allow 100 steps, which is hours on a local model.
const usualSteps = 8

const modeDescription = "People know only what they see or hear, and can help each other."

// launcherAnswers holds the storage the huh fields are bound to.
//
// It is a pointer for the same reason App holds *ProgramRef: the Elm
// architecture copies models by value, so a bound field must live somewhere all
// copies share or the entered values would be written to a discarded copy.
type launcherAnswers struct {
	maxSteps string
	seed     string
	grounded bool
	provider string
}

// validateMaxSteps accepts a blank value (use the suggested number) or a whole
// number of steps in 1..10000.
func validateMaxSteps(s string) error {
	v := strings.TrimSpace(s)
	if v == "" {
		return nil
	}
	n, err := strconv.Atoi(v)
	if err != nil || n < 1 || n > 10000 {
		return fmt.Errorf("Max steps must be a whole number from 1 to 10000.")
	}
	return nil
}

// validateSeed accepts a blank value (random seed) or a whole number.
func validateSeed(s string) error {
	v := strings.TrimSpace(s)
	if v == "" {
		return nil
	}
	if _, err := strconv.Atoi(v); err != nil {
		return fmt.Errorf("Seed must be a whole number, or blank for random.")
	}
	return nil
}

// buildLauncherForm builds the run configuration form.
//
// huh owns what the screen used to hand-roll: a focusIndex cycled by Tab, manual
// Blur/Focus calls per input, a validationErr string rendered under the fields,
// and a provider pill row driven by a providerIndex. Field validators now report
// inline, and the inline Select reproduces the pill row.
//
// steps is what a blank Max Steps means for this scenario.
func buildLauncherForm(a *launcherAnswers, steps int) *huh.Form {
	opts := make([]huh.Option[string], 0, len(inferenceProviders))
	for _, p := range inferenceProviders {
		opts = append(opts, huh.NewOption(providerLabels[p], p))
	}

	return huh.NewForm(
		huh.NewGroup(
			huh.NewInput().
				Key(keyMaxSteps).
				Title("Max steps").
				Placeholder(strconv.Itoa(steps)).
				CharLimit(5).
				Validate(validateMaxSteps).
				Value(&a.maxSteps),
			huh.NewInput().
				Key(keySeed).
				Title("Seed").
				Placeholder("random").
				CharLimit(10).
				Validate(validateSeed).
				Value(&a.seed),
			huh.NewSelect[bool]().
				Key(keyMode).
				Title("Mode").
				Description(modeDescription).
				Inline(true).
				Options(huh.NewOption("Grounded", true), huh.NewOption("Older mode: everybody is told everything", false)).
				Value(&a.grounded),
			huh.NewSelect[string]().
				Key(keyProvider).
				Title("Model server").
				Description(providerDescription).
				Inline(true).
				Options(opts...).
				Value(&a.provider),
		),
	).
		WithTheme(huh.ThemeFunc(huhstyle.Theme)).
		WithAccessible(huhstyle.Accessible()).
		// The screen draws its own hint bar from footerBindingsForScreen, and
		// the F1 overlay documents the same keys. huh's footer would be a
		// second, differently-worded copy of the same hints.
		WithShowHelp(false)
}

// --- LauncherModel ---

// LauncherModel is the run configuration/launch screen.
type LauncherModel struct {
	client     *api.Client
	scenarioID string
	scenario   *api.ScenarioResponse
	err        error

	answers *launcherAnswers
	form    *huh.Form

	launching bool
	width     int
	height    int
}

// NewLauncherModel creates a launcher for the given scenario.
func NewLauncherModel(client *api.Client, scenarioID string) LauncherModel {
	answers := &launcherAnswers{provider: serverDefault, grounded: true}
	return LauncherModel{
		client:     client,
		scenarioID: scenarioID,
		answers:    answers,
		form:       buildLauncherForm(answers, usualSteps),
	}
}

// Init fetches the scenario detail and starts the form.
//
// Form.Init is what focuses the first field. A standalone form gets it from
// tea.Program; an embedded one has to schedule it itself, so it is batched with
// the scenario fetch rather than left to the caller.
func (m LauncherModel) Init() tea.Cmd {
	client := m.client
	id := m.scenarioID
	return tea.Batch(
		func() tea.Msg {
			s, err := client.GetScenario(id)
			return scenarioDetailMsg{scenario: s, err: err}
		},
		m.form.Init(),
	)
}

// Update handles form navigation, input, and launch.
func (m LauncherModel) Update(msg tea.Msg) (LauncherModel, tea.Cmd) {
	switch msg := msg.(type) {
	case scenarioDetailMsg:
		if msg.err != nil {
			m.err = msg.err
		} else {
			m.scenario = msg.scenario
			// The placeholder is part of the form, so the form is rebuilt with it;
			// anything already typed lives in answers and survives.
			if m.defaultSteps() != usualSteps {
				return m.rebuild()
			}
		}
		return m, nil

	case runCreatedMsg:
		m.launching = false
		if msg.err != nil {
			m.err = msg.err
			// A submitted form stays submitted, and would launch again on the
			// next key whatever it was. Start a fresh one with the same answers.
			return m.rebuild()
		}
		return m, func() tea.Msg {
			return SwitchScreenMsg{
				Screen: ScreenDashboard,
				Data:   msg.run.ID,
			}
		}

	case tea.WindowSizeMsg:
		// Sized here rather than in View: huh rebuilds a form's content on
		// Update, so a width applied while rendering would not take effect until
		// the next keystroke. Deliberately no return -- the form below still
		// needs the message to rebuild its content at the new size.
		m.width, m.height = msg.Width, msg.Height
		m.resizeForm()

	case tea.KeyPressMsg:
		// Back stays outside the form so the documented q/Esc binding keeps
		// working. Both launcher inputs are numeric, so reserving q here cannot
		// swallow a character the user needs to type.
		switch msg.String() {
		case "q", "esc":
			return m, func() tea.Msg {
				return SwitchScreenMsg{Screen: ScreenScenarios}
			}
		}
	}

	if m.launching {
		return m, nil
	}
	if _, ok := msg.(tea.KeyPressMsg); ok && m.scenario != nil {
		m.err = nil
	}

	model, cmd := m.form.Update(msg)
	if form, ok := model.(*huh.Form); ok {
		m.form = form
	}

	// huh completes the form on the message that follows the last field's
	// submit, so this fires on the update after Enter on the provider field.
	if m.form.State == huh.StateCompleted {
		m.launching = true
		return m, m.createRun()
	}
	return m, cmd
}

// defaultSteps is the usual length, or the scenario's own limit if that is shorter.
func (m LauncherModel) defaultSteps() int {
	if m.scenario != nil {
		if n, ok := m.scenario.Config["max_steps"].(float64); ok && n >= 1 && n < usualSteps {
			return int(n)
		}
	}
	return usualSteps
}

// steps is what the form asks for right now; ok is false while it is not a
// valid number.
func (m LauncherModel) steps() (n int, ok bool) {
	v := strings.TrimSpace(m.answers.maxSteps)
	if v == "" {
		return m.defaultSteps(), true
	}
	if validateMaxSteps(v) != nil {
		return 0, false
	}
	n, err := strconv.Atoi(v)
	return n, err == nil
}

// cost says how many model calls the run will take. A grounded person takes one
// per step and the environment one. In the older mode a person takes up to three
// per step, and not everybody gets a turn.
func (m LauncherModel) cost() string {
	steps, ok := m.steps()
	if m.scenario == nil || !ok {
		return ""
	}
	n := headCount(*m.scenario)
	if m.answers.grounded {
		return fmt.Sprintf("%s, %s: about %s", people(*m.scenario), count(steps, "step"), count(n*steps+steps, "model call"))
	}
	return fmt.Sprintf("%s, %s: up to about %s", people(*m.scenario), count(steps, "step"), count(3*n*steps+steps, "model call"))
}

func (m LauncherModel) rebuild() (LauncherModel, tea.Cmd) {
	m.form = buildLauncherForm(m.answers, m.defaultSteps())
	m.resizeForm()
	return m, m.form.Init()
}

func (m LauncherModel) resizeForm() {
	m.form.WithWidth(formContentWidth(m.width))
	m.form.WithHeight(launcherFormHeight(m.height))
}

// launcherFormHeight leaves a row each for the title, the line under the form
// and the footer. Four fields with borders take 21 rows, so all of them just fit
// a 24-line window; below that huh scrolls to the focused one.
func launcherFormHeight(height int) int {
	return min(max(height-3, 6), 30)
}

// View renders the launcher form.
func (m LauncherModel) View(width, height int) string {
	if m.err != nil && m.scenario == nil {
		return failure(width, height, "The scenario could not be loaded", m.err)
	}

	w := formContentWidth(width)
	form := trimFormPad(m.form.View())
	title := theme.MutedText.Render("Loading scenario...")
	var about []string
	if m.scenario != nil {
		title = theme.Title.Render(components.Cut("Run "+scenarioName(m.scenario.Name), w))
		// The description only gets rows the form can spare.
		if room := height - 6 - lipgloss.Height(form); room > 0 {
			about = components.WrapMax(live.Clean(m.scenario.Description), w, min(room, 5))
		}
	}
	parts := []string{title}
	if len(about) > 0 {
		parts = append(parts, theme.TokenText.Render(strings.Join(about, "\n")), "")
	}
	parts = append(parts, form)
	switch {
	case m.launching:
		parts = append(parts, theme.HazardMedium.Render("Starting the run..."))
	case m.err != nil:
		parts = append(parts, theme.ErrorText.Render(components.Cut("Not started: "+m.err.Error(), w)))
	default:
		parts = append(parts, theme.TokenText.Render(" "+m.cost()))
	}

	// No outer frame: every huh field already renders a rounded focus ring, and
	// nesting those inside a second border reads as double framing.
	foot := bar(" "+hintBar(width-2, footerBindingsForScreen(ScreenLauncher)), width)
	return lipgloss.Place(width, height-1, lipgloss.Center, lipgloss.Center, lipgloss.JoinVertical(lipgloss.Left, parts...)) + "\n" + foot
}

// createRun builds the RunCreate request and posts it.
func (m LauncherModel) createRun() tea.Cmd {
	client := m.client
	scenarioID := m.scenarioID
	answers := m.answers
	steps, _ := m.steps()

	return func() tea.Msg {
		req := api.RunCreate{ScenarioID: scenarioID, MaxSteps: &steps, Grounded: &answers.grounded}
		if v := strings.TrimSpace(answers.seed); v != "" {
			if n, err := strconv.Atoi(v); err == nil {
				req.Seed = &n
			}
		}

		if answers.provider != serverDefault {
			provider := answers.provider
			req.LLMBackend = &provider
		}

		run, err := client.CreateRun(req)
		if err != nil {
			return runCreatedMsg{err: err}
		}

		// Start the run
		if err := client.ControlRun(run.ID, "start"); err != nil {
			return runCreatedMsg{err: fmt.Errorf("created but failed to start: %w", err)}
		}

		return runCreatedMsg{run: run}
	}
}
