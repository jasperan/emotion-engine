package app

import (
	"fmt"
	"strings"

	tea "charm.land/bubbletea/v2"
	"charm.land/lipgloss/v2"
	"github.com/jasperan/emotion-engine/tui/internal/api"
	"github.com/jasperan/emotion-engine/tui/internal/backend"
	"github.com/jasperan/emotion-engine/tui/internal/theme"
)

// The smallest window the screens are laid out for.
const (
	minWidth  = 60
	minHeight = 16
)

// Screen identifies the active screen.
type Screen int

const (
	ScreenSplash Screen = iota
	ScreenScenarios
	ScreenLauncher
	ScreenDashboard
	ScreenTheater
	ScreenHistory
	ScreenReplay
	ScreenAnalytics
)

// SwitchScreenMsg requests a transition to a different screen.
type SwitchScreenMsg struct {
	Screen Screen
	Data   interface{}
}

// switchTo requests a screen transition with no payload.
func switchTo(screen Screen) tea.Cmd {
	return func() tea.Msg { return SwitchScreenMsg{Screen: screen} }
}

// switchToData requests a screen transition carrying a screen payload, which
// the router reads back as the scenario or run id.
func switchToData(screen Screen, data interface{}) tea.Cmd {
	return func() tea.Msg { return SwitchScreenMsg{Screen: screen, Data: data} }
}

// formContentWidth is the usable width for a huh form: the terminal less the
// margins the screens place around the body, clamped so a form stays readable
// on a narrow terminal and does not sprawl on a wide one.
func formContentWidth(width int) int {
	if width <= 0 {
		return 64
	}
	contentWidth := width - 10
	if contentWidth < 36 {
		contentWidth = 36
	}
	if contentWidth > 84 {
		contentWidth = 84
	}
	return contentWidth
}

// selectHeight returns the height to set on a Select, or 0 when every option
// fits.
//
// huh sizes a Select's viewport to the option count when no height is set, and
// pads it out to the height when one is. Sizing it for a short list would
// therefore leave a hole inside the field's border, so the height is only set
// when the options would otherwise overflow.
func selectHeight(screenHeight, options int) int {
	// Rows left for options after the footer, the field's border, title and
	// description, and four rows about the highlighted option.
	rows := max(screenHeight-9, 1)
	if options <= rows {
		return 0
	}
	// The height also covers the title and description the viewport is offset by.
	return rows + 2
}

// formHeight is the height for a form that has the screen to itself apart from
// the footer.
//
// A form needs one because huh sizes each group's viewport from the height of
// its fields BEFORE the theme is applied: the rounded field cards are taller
// than the built-in styles assume, so without it the last rows are scrolled out
// of view. Groups pad themselves out to this height, which trimFormPad removes
// again.
func formHeight(height int) int { return max(height-1, 9) }

// trimFormPad drops the blank rows a huh group pads itself out to the height
// set by formHeight. Without this the pad sits between the last field and the
// screen's own hint bar, which reads as a hole in the layout. The forms hide
// huh's help footer (the screens already draw one), so the pad is always the
// trailing run of blank lines.
func trimFormPad(view string) string {
	lines := strings.Split(view, "\n")
	for len(lines) > 0 && strings.TrimSpace(lines[len(lines)-1]) == "" {
		lines = lines[:len(lines)-1]
	}
	return strings.Join(lines, "\n")
}

// Options configures the application.
type Options struct {
	ServerURL string
	ReadOnly  bool // no launching, pausing or stopping (SSH visitors)
	Version   string

	// Processes this program started, if any. The splash reports on them, since
	// a backend that fails to start would otherwise just look unreachable.
	Backend *backend.Process
	VLLM    *backend.Process
	VLLMURL string
	Notes   []string // what the start-up decided, for the splash
}

// App is the root Bubble Tea model.
type App struct {
	opts   Options
	client *api.Client
	width  int
	height int
	screen Screen

	splash    SplashModel
	scenarios ScenarioModel
	launcher  LauncherModel
	dashboard DashboardModel
	theater   TheaterModel
	history   HistoryModel
	replay    ReplayModel
	analytics AnalyticsModel

	// session is the run the live screens are attached to, or nil.
	session *session

	showHelp bool
	help     HelpModel
}

// NewApp creates the root application model.
func NewApp(opts Options) App {
	client := api.NewClient(opts.ServerURL)
	return App{
		opts:   opts,
		client: client,
		screen: ScreenSplash,
		splash: NewSplashModel(client, opts),
	}
}

// Init delegates to the splash screen.
func (a App) Init() tea.Cmd {
	return a.splash.Init()
}

// Update handles global keys, screen switching, and delegates to sub-models.
func (a App) Update(msg tea.Msg) (tea.Model, tea.Cmd) {
	switch msg := msg.(type) {
	case tea.WindowSizeMsg:
		a.width = msg.Width
		a.height = msg.Height
		// Deliberately no return: the size is also delegated to the current
		// screen below. An embedded huh form rebuilds its content on Update,
		// not on View, so a screen that only learned its size while rendering
		// would draw one mis-sized frame and then reflow on the next keystroke.

	case tea.KeyPressMsg:
		if msg.String() == "ctrl+c" {
			a.session.close()
			return a, tea.Quit
		}
		if a.showHelp {
			// The overlay covers the screen, so keys must not act on what is
			// hidden underneath it.
			switch msg.String() {
			case "f1", "?", "esc", "q", "enter":
				a.showHelp = false
			}
			return a, nil
		}
		if k := msg.String(); k == "f1" || (k == "?" && !a.typing()) {
			a.showHelp = true
			return a, nil
		}

	case SwitchScreenMsg:
		return a.switchScreen(msg)

	case sessionOpenedMsg:
		return a, msg.s.update(msg)
	case sessionLoadedMsg:
		return a, msg.s.update(msg)
	case sessionEventsMsg:
		return a, msg.s.update(msg)
	case sessionRetryMsg:
		return a, msg.s.update(msg)
	case sessionCastMsg:
		return a, msg.s.update(msg)
	case controlDoneMsg:
		return a, msg.s.update(msg)
	}

	return a.delegate(msg)
}

// typing reports that a text filter is capturing keys on the current screen.
func (a App) typing() bool {
	switch a.screen {
	case ScreenScenarios:
		return a.scenarios.selectF != nil && a.scenarios.selectF.GetFiltering()
	case ScreenHistory:
		return a.history.selectF != nil && a.history.selectF.GetFiltering()
	}
	return false
}

// delegate passes a message to the current screen.
func (a App) delegate(msg tea.Msg) (App, tea.Cmd) {
	var cmd tea.Cmd
	switch a.screen {
	case ScreenSplash:
		a.splash, cmd = a.splash.Update(msg)
	case ScreenScenarios:
		a.scenarios, cmd = a.scenarios.Update(msg)
	case ScreenLauncher:
		a.launcher, cmd = a.launcher.Update(msg)
	case ScreenDashboard:
		a.dashboard, cmd = a.dashboard.Update(msg)
	case ScreenTheater:
		a.theater, cmd = a.theater.Update(msg)
	case ScreenHistory:
		a.history, cmd = a.history.Update(msg)
	case ScreenReplay:
		a.replay, cmd = a.replay.Update(msg)
	case ScreenAnalytics:
		a.analytics, cmd = a.analytics.Update(msg)
	}
	return a, cmd
}

// View renders the current screen, with an optional help overlay.
//
// AltScreen is declared HERE rather than as a program option. v2 removed the
// alt-screen program option, so terminal features moved onto the returned tea.View.
// That is also what makes the SSH entry point work: internal/ssh hands a model
// to a Wish middleware and cannot pass the terminal a program option, so the
// model has to declare the alternate screen itself. Both entry points
// (cmd/root.go for local, internal/ssh for remote) therefore get it from here.
func (a App) View() tea.View {
	v := tea.NewView(a.render())
	v.AltScreen = true
	v.WindowTitle = "EmotionSim"
	return v
}

func (a App) render() string {
	if a.width == 0 || a.height == 0 {
		return "Starting..."
	}
	if a.width < minWidth || a.height < minHeight {
		msg := fmt.Sprintf("This window is %dx%d.\nEmotionSim needs at least %dx%d.\nCtrl+C quits.", a.width, a.height, minWidth, minHeight)
		return lipgloss.Place(a.width, a.height, lipgloss.Center, lipgloss.Center, theme.MutedText.Render(msg))
	}
	if a.showHelp {
		return a.help.View(a.width, a.height, a.screen)
	}
	switch a.screen {
	case ScreenScenarios:
		return a.scenarios.View(a.width, a.height)
	case ScreenLauncher:
		return a.launcher.View(a.width, a.height)
	case ScreenDashboard:
		return a.dashboard.View(a.width, a.height)
	case ScreenTheater:
		return a.theater.View(a.width, a.height)
	case ScreenHistory:
		return a.history.View(a.width, a.height)
	case ScreenReplay:
		return a.replay.View(a.width, a.height)
	case ScreenAnalytics:
		return a.analytics.View(a.width, a.height)
	}
	return a.splash.View(a.width, a.height)
}

// switchScreen creates a fresh sub-model for the target screen and initialises it.
func (a App) switchScreen(msg SwitchScreenMsg) (tea.Model, tea.Cmd) {
	from := a.screen
	live := msg.Screen == ScreenDashboard || msg.Screen == ScreenTheater
	if !live {
		a.session.close()
		a.session = nil
	}
	a.screen = msg.Screen
	id, _ := msg.Data.(string)

	var cmd tea.Cmd
	switch msg.Screen {
	case ScreenSplash:
		a.splash = NewSplashModel(a.client, a.opts)
		cmd = a.splash.Init()

	case ScreenScenarios:
		a.scenarios = NewScenarioModel(a.client)
		a.scenarios.readOnly = a.opts.ReadOnly
		cmd = a.scenarios.Init()

	case ScreenLauncher:
		a.launcher = NewLauncherModel(a.client, id)
		cmd = a.launcher.Init()

	case ScreenDashboard:
		if a.session != nil && a.session.runID == id {
			break // back from the theater: same run, same view of it
		}
		a.session.close()
		a.session = newSession(a.client, id)
		a.dashboard = NewDashboardModel(a.session, a.opts.ReadOnly)
		cmd = a.session.open()

	case ScreenTheater:
		if a.session == nil {
			a.session = newSession(a.client, id)
			a.dashboard = NewDashboardModel(a.session, a.opts.ReadOnly)
			cmd = a.session.open()
		}
		a.theater = NewTheaterModel(a.session)

	case ScreenHistory:
		a.history = NewHistoryModel(a.client)
		cmd = a.history.Init()

	case ScreenReplay:
		a.replay = NewReplayModel(a.client, id)
		if from == ScreenAnalytics {
			a.replay.back = ScreenAnalytics
		}
		cmd = a.replay.Init()

	case ScreenAnalytics:
		back := ScreenScenarios
		if from == ScreenHistory || (from == ScreenReplay && a.analytics.back == ScreenHistory) {
			back = ScreenHistory
		}
		a.analytics = NewAnalyticsModel(a.client)
		a.analytics.back = back
		cmd = a.analytics.Init()
	}

	// A new screen has never seen a WindowSizeMsg, and its form would stay at
	// the default size until the window changed.
	a, sized := a.delegate(tea.WindowSizeMsg{Width: a.width, Height: a.height})
	return a, tea.Batch(cmd, sized)
}

// failure is the full-screen message for a screen whose data did not load.
func failure(width, height int, what string, err error) string {
	body := theme.ErrorText.Render(what) + "\n" +
		theme.MutedText.Width(min(width-8, 76)).Align(lipgloss.Center).Render(err.Error()) +
		"\n\n" + theme.KeyName.Render("q/Esc") + theme.KeyHint.Render(" back")
	return lipgloss.Place(width, height, lipgloss.Center, lipgloss.Center,
		lipgloss.JoinVertical(lipgloss.Center, strings.Split(body, "\n")...))
}
