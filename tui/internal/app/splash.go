package app

import (
	"errors"
	"fmt"
	"strings"
	"time"

	tea "charm.land/bubbletea/v2"
	"charm.land/lipgloss/v2"
	"github.com/charmbracelet/harmonica"
	"github.com/jasperan/emotion-engine/tui/internal/api"
	"github.com/jasperan/emotion-engine/tui/internal/backend"
	"github.com/jasperan/emotion-engine/tui/internal/components"
	"github.com/jasperan/emotion-engine/tui/internal/theme"
)

const banner = ` ███████╗███╗   ███╗ ██████╗ ████████╗██╗ ██████╗ ███╗   ██╗
 ██╔════╝████╗ ████║██╔═══██╗╚══██╔══╝██║██╔═══██╗████╗  ██║
 █████╗  ██╔████╔██║██║   ██║   ██║   ██║██║   ██║██╔██╗ ██║
 ██╔══╝  ██║╚██╔╝██║██║   ██║   ██║   ██║██║   ██║██║╚██╗██║
 ███████╗██║ ╚═╝ ██║╚██████╔╝   ██║   ██║╚██████╔╝██║ ╚████║
 ╚══════╝╚═╝     ╚═╝ ╚═════╝    ╚═╝   ╚═╝ ╚═════╝ ╚═╝  ╚═══╝
      ███████╗███╗   ██╗ ██████╗ ██╗███╗   ██╗███████╗
      ██╔════╝████╗  ██║██╔════╝ ██║████╗  ██║██╔════╝
      █████╗  ██╔██╗ ██║██║  ███╗██║██╔██╗ ██║█████╗
      ██╔══╝  ██║╚██╗██║██║   ██║██║██║╚██╗██║██╔══╝
      ███████╗██║ ╚████║╚██████╔╝██║██║ ╚████║███████╗
      ╚══════╝╚═╝  ╚═══╝ ╚═════╝ ╚═╝╚═╝  ╚═══╝╚══════╝`

const compactBanner = `Emotion Engine
People in a disaster, step by step`

// --- Messages ---

type connectionCheckMsg struct {
	err           error
	scenarioCount int
	modelReady    bool // the vLLM server started here answers
}

type fadeTickMsg time.Time
type retryTickMsg struct{}

// retryEvery is how often an unreachable backend is tried again. There is no
// limit: whoever starts a backend in another window should not have to come
// back and press a key.
const retryEvery = 2 * time.Second

// --- Model ---

// SplashModel implements the splash/connection screen.
type SplashModel struct {
	client        *api.Client
	opts          Options
	connected     bool
	modelReady    bool
	err           error
	scenarioCount int
	opacity       float64
	velocity      float64
	spring        harmonica.Spring
}

// NewSplashModel creates a fresh splash screen model.
func NewSplashModel(client *api.Client, opts Options) SplashModel {
	return SplashModel{
		client: client,
		opts:   opts,
		spring: harmonica.NewSpring(harmonica.FPS(60), 5.0, 0.4),
	}
}

// Init starts the connection check and fade animation.
func (m SplashModel) Init() tea.Cmd {
	return tea.Batch(
		m.checkConnection(),
		m.fadeTick(),
	)
}

// Update handles connection results, fade ticks, and key input.
func (m SplashModel) Update(msg tea.Msg) (SplashModel, tea.Cmd) {
	switch msg := msg.(type) {
	case connectionCheckMsg:
		m.err, m.connected, m.modelReady = msg.err, msg.err == nil, msg.modelReady
		if m.connected {
			m.scenarioCount = msg.scenarioCount
		}
		if m.connected && (m.modelReady || !m.opts.VLLM.Running()) {
			return m, nil
		}
		return m, tea.Tick(retryEvery, func(time.Time) tea.Msg { return retryTickMsg{} })

	case retryTickMsg:
		return m, m.checkConnection()

	case fadeTickMsg:
		if m.opacity < 1.0 {
			m.opacity, m.velocity = m.spring.Update(m.opacity, m.velocity, 1.0)
			if m.opacity > 1.0 {
				m.opacity = 1.0
			}
			return m, m.fadeTick()
		}
		return m, nil

	case tea.KeyPressMsg:
		switch msg.String() {
		case "enter":
			if m.connected {
				return m, switchTo(ScreenScenarios)
			}
		case "h":
			if m.connected {
				return m, switchTo(ScreenHistory)
			}
		case "q":
			return m, tea.Quit
		}
	}

	return m, nil
}

// View renders the splash screen.
func (m SplashModel) View(width, height int) string {
	w := min(width-4, 84)
	parts := []string{renderSplashBanner(m.opacity, width, height), "", m.status(w)}
	add := func(st lipgloss.Style, lines ...string) {
		for _, l := range lines {
			parts = append(parts, components.Styled(components.Wrap(l, w), st)...)
		}
	}
	if help := m.guidance(); len(help) > 0 {
		parts = append(parts, "")
		add(theme.TokenText, help...)
	}
	if line := m.model(); line != "" {
		parts = append(parts, "")
		add(theme.HazardMedium, line)
	}
	if len(m.opts.Notes) > 0 {
		parts = append(parts, "")
		add(theme.MutedText, m.opts.Notes...)
	}
	parts = append(parts, "", hintBar(width, SplashHintBindings(m.connected)), "",
		theme.MutedText.Render(strings.TrimPrefix("v"+m.opts.Version, "vdev")))
	return lipgloss.Place(width, height, lipgloss.Center, lipgloss.Center, lipgloss.JoinVertical(lipgloss.Center, parts...))
}

// status is the one line that says whether the program can be used yet.
func (m SplashModel) status(w int) string {
	dot := func(st lipgloss.Style, s string) string {
		return st.Render(theme.StatusDot) + " " + theme.Title.Render(components.Cut(s, w-2))
	}
	own := m.opts.Backend
	switch {
	case m.connected && m.scenarioCount == 1:
		return dot(theme.StatusActive, "Connected, 1 scenario")
	case m.connected:
		return dot(theme.StatusActive, fmt.Sprintf("Connected, %d scenarios", m.scenarioCount))
	case own.Failed():
		return dot(theme.StatusError, "The backend stopped right after it was started")
	case own.Running():
		return dot(theme.HazardMedium, fmt.Sprintf("Starting the backend, %s so far", own.Uptime()))
	case m.err == nil:
		return dot(theme.StatusIdle, "Connecting to "+m.client.BaseURL())
	case errors.Is(m.err, api.ErrNotBackend):
		return dot(theme.StatusError, "The service at "+m.client.BaseURL()+" is not EmotionSim")
	}
	return dot(theme.StatusError, "No backend at "+m.client.BaseURL()+", trying again")
}

// guidance is what to do about a backend that is not there.
func (m SplashModel) guidance() []string {
	own := m.opts.Backend
	switch {
	case m.connected:
		return nil
	case own.Failed():
		return []string{own.LastLine(), "Full log: " + own.LogPath(), "If a Python package is missing: pip install -e . in the repository, or choose an interpreter with --python."}
	case own.Running():
		return []string{"Log: " + own.LogPath()}
	case errors.Is(m.err, api.ErrNotBackend):
		return []string{"Give the right address with --server http://host:port.", "Without --server, a backend is started on a free port."}
	case m.err != nil:
		return []string{
			"Check it: curl " + m.client.HealthURL(),
			"Start one: docker compose up -d oracle-db backend",
			"Or connect elsewhere: emotionsim-tui --server http://host:port",
		}
	}
	return nil
}

// model reports on a vLLM server started for this session.
func (m SplashModel) model() string {
	v := m.opts.VLLM
	switch {
	case v.Failed():
		return "vLLM stopped: " + v.LastLine() + " Full log: " + v.LogPath()
	case v.Running() && !m.modelReady:
		return fmt.Sprintf("vLLM is loading its model, %s so far. Runs started before it is ready will fail.", v.Uptime())
	}
	return ""
}

func renderSplashBanner(opacity float64, width, height int) string {
	if opacity < 0 {
		opacity = 0
	} else if opacity > 1 {
		opacity = 1
	}
	bannerColor := lerpColor("#181825", "#89b4fa", opacity)
	bannerStyle := lipgloss.NewStyle().Foreground(lipgloss.Color(bannerColor))
	if width < 88 || height < 30 {
		return bannerStyle.Bold(true).Render(compactBanner)
	}
	return bannerStyle.Render(banner)
}

// --- Commands ---

func (m SplashModel) checkConnection() tea.Cmd {
	client, vllm, address := m.client, m.opts.VLLM, m.opts.VLLMURL
	return func() tea.Msg {
		ready := vllm.Running() && backend.Answers(address+"/health")
		if err := client.Ping(); err != nil {
			return connectionCheckMsg{err: err, modelReady: ready}
		}
		scenarios, err := client.ListScenarios()
		return connectionCheckMsg{err: err, scenarioCount: len(scenarios), modelReady: ready}
	}
}

func (m SplashModel) fadeTick() tea.Cmd {
	return tea.Tick(time.Second/60, func(t time.Time) tea.Msg {
		return fadeTickMsg(t)
	})
}

// lerpColor linearly interpolates between two hex colors.
func lerpColor(from, to string, t float64) string {
	fr, fg, fb := hexToRGB(from)
	tr, tg, tb := hexToRGB(to)

	r := fr + int(float64(tr-fr)*t)
	g := fg + int(float64(tg-fg)*t)
	b := fb + int(float64(tb-fb)*t)

	return fmt.Sprintf("#%02x%02x%02x", r, g, b)
}

func hexToRGB(hex string) (int, int, int) {
	if len(hex) == 7 && hex[0] == '#' {
		var r, g, b int
		fmt.Sscanf(hex[1:], "%02x%02x%02x", &r, &g, &b)
		return r, g, b
	}
	return 0, 0, 0
}
