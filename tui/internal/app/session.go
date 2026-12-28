package app

import (
	"fmt"
	"time"

	tea "charm.land/bubbletea/v2"
	"github.com/jasperan/emotion-engine/tui/internal/api"
	"github.com/jasperan/emotion-engine/tui/internal/components"
	"github.com/jasperan/emotion-engine/tui/internal/live"
)

// charsPerToken converts streamed text to an approximate token rate. The
// backend streams text and reports no token counts while it does.
const charsPerToken = 4

// session is a live connection to one run: its records, its event stream, and
// the state built from both. The dashboard and the theater share one session,
// so switching between them loses nothing and opens no second connection.
type session struct {
	client *api.Client
	runID  string

	title  string // scenario name
	run    *api.RunResponse
	state  *live.State
	speed  *components.ThroughputTracker
	stream *api.Stream

	loaded    bool
	connected bool
	closed    bool
	retries   int
	pending   []api.WSMessage // events that arrived before the records did

	err    error  // the run could not be loaded at all
	notice string // shown in the footer until the next key
	intent string // "pausing" or "stopping" until the engine confirms
}

type sessionOpenedMsg struct {
	s      *session
	stream *api.Stream
	err    error
}

type sessionLoadedMsg struct {
	s        *session
	run      *api.RunResponse
	title    string
	agents   []api.AgentStatus
	steps    []api.StepResponse
	messages []api.MessageResponse
	err      error
}

type sessionEventsMsg struct {
	s      *session
	stream *api.Stream
	batch  []api.WSMessage
	err    error
	ok     bool
}

type sessionRetryMsg struct{ s *session }

type sessionCastMsg struct {
	s      *session
	agents []api.AgentStatus
}

type controlDoneMsg struct {
	s      *session
	action string
	err    error
}

func newSession(client *api.Client, runID string) *session {
	return &session{client: client, runID: runID, state: live.New(), speed: components.NewThroughputTracker()}
}

// open subscribes first and reads the records second, so nothing that happens
// in between is missed; the state ignores whatever arrives twice.
func (s *session) open() tea.Cmd {
	client, runID := s.client, s.runID
	return func() tea.Msg {
		stream, err := api.OpenStream(client.BaseURL(), runID)
		return sessionOpenedMsg{s: s, stream: stream, err: err}
	}
}

func (s *session) load() tea.Cmd {
	client, runID := s.client, s.runID
	return func() tea.Msg {
		m := loadRun(client, runID)
		m.s = s
		return m
	}
}

// loadRun reads everything recorded about a run.
func loadRun(client *api.Client, runID string) (m sessionLoadedMsg) {
	if m.run, m.err = client.GetRun(runID); m.err != nil {
		return m
	}
	if m.agents, m.err = client.GetRunAgents(runID); m.err != nil {
		return m
	}
	if m.steps, m.err = client.GetRunSteps(runID); m.err != nil {
		return m
	}
	if m.messages, m.err = client.GetRunMessages(runID); m.err != nil {
		return m
	}
	// The name is decoration: without it the run still opens. A run keeps its own
	// from the moment it starts, whatever is done to the scenario later.
	if m.title = scenarioName(m.run.Scenario); m.title == "" {
		if sc, err := client.GetScenario(m.run.ScenarioID); err == nil {
			m.title = scenarioName(sc.Name)
		}
	}
	return m
}

func (s *session) next() tea.Cmd {
	stream := s.stream
	return func() tea.Msg {
		batch, err, ok := stream.Next()
		return sessionEventsMsg{s: s, stream: stream, batch: batch, err: err, ok: ok}
	}
}

func (s *session) close() {
	if s != nil {
		s.closed = true
		s.stream.Close()
	}
}

// retry waits a little longer after every failed attempt, up to ten seconds.
func (s *session) retry() tea.Cmd {
	s.retries++
	wait := min(time.Duration(s.retries)*2*time.Second, 10*time.Second)
	return tea.Tick(wait, func(time.Time) tea.Msg { return sessionRetryMsg{s} })
}

// control sends an action to the engine.
func (s *session) control(action string) tea.Cmd {
	client, runID := s.client, s.runID
	return func() tea.Msg {
		return controlDoneMsg{s: s, action: action, err: client.ControlRun(runID, action)}
	}
}

// update handles the session's own messages. Messages from a session that was
// closed, or from a connection that was replaced, are dropped.
func (s *session) update(msg tea.Msg) tea.Cmd {
	switch msg := msg.(type) {
	case sessionOpenedMsg:
		if s.closed {
			msg.stream.Close()
			return nil
		}
		if msg.err != nil {
			s.connected = false
			if !s.loaded && s.err == nil {
				return tea.Batch(s.load(), s.retry())
			}
			return s.retry()
		}
		s.stream, s.connected, s.loaded, s.retries = msg.stream, true, false, 0
		s.notice = ""
		s.pending = nil
		return tea.Batch(s.next(), s.load())

	case sessionLoadedMsg:
		if s.closed {
			return nil
		}
		if msg.err != nil {
			if s.run == nil {
				s.err = msg.err
				return nil
			}
			// Go on with what was there, or the events would pile up unread.
			s.notice = "Could not refresh the run: " + msg.err.Error()
			s.loaded = true
			cmd := s.apply(s.pending)
			s.pending = nil
			return cmd
		}
		was := s.state.Status
		s.err, s.run, s.title = nil, msg.run, msg.title
		s.state = live.New()
		s.state.Load(msg.run, msg.agents, msg.steps, msg.messages)
		if s.state.Status != was {
			s.intent = ""
		}
		s.loaded = true
		cmd := s.apply(s.pending)
		s.pending = nil
		return cmd

	case sessionEventsMsg:
		if s.closed || msg.stream != s.stream {
			return nil
		}
		if !msg.ok {
			s.connected = false
			if live.Finished(s.state.Status) {
				return nil
			}
			return s.retry()
		}
		if !s.loaded {
			s.pending = append(s.pending, msg.batch...)
			return s.next()
		}
		return tea.Batch(s.apply(msg.batch), s.next())

	case sessionRetryMsg:
		if s.closed || s.connected || live.Finished(s.state.Status) {
			return nil
		}
		return s.open()

	case sessionCastMsg:
		s.state.SetAgents(msg.agents)

	case controlDoneMsg:
		if msg.err != nil {
			s.intent = ""
			s.notice = fmt.Sprintf("Could not %s the run: %v", msg.action, msg.err)
		} else if msg.action == "start" {
			// The people are only created when a run starts, so read them now.
			// Events wait in pending until the records are in.
			s.loaded = false
			return s.load()
		}
	}
	return nil
}

func (s *session) apply(events []api.WSMessage) tea.Cmd {
	castChanged := false
	for _, e := range events {
		if e.Event == "token_stream" {
			text, _ := e.Data["tokens"].(string)
			s.speed.Add(len(text))
		}
		was := s.state.Status
		castChanged = s.state.Apply(e) || castChanged
		if s.state.Status != was {
			s.intent = ""
		}
	}
	if !castChanged {
		return nil
	}
	client, runID := s.client, s.runID
	return func() tea.Msg {
		agents, err := client.GetRunAgents(runID)
		if err != nil {
			return nil // the newcomer is already listed by name; details stay blank
		}
		return sessionCastMsg{s: s, agents: agents}
	}
}

// label is the run's identity on screen.
func (s *session) label() string {
	id := "#" + shortID(s.runID)
	if s.title == "" {
		return "Run " + id
	}
	return s.title + " " + id
}

func shortID(id string) string {
	if len(id) > 8 {
		return id[:8]
	}
	return id
}
