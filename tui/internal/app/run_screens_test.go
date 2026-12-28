package app

import (
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	tea "charm.land/bubbletea/v2"
	"charm.land/lipgloss/v2"
	"github.com/charmbracelet/x/ansi"
	"github.com/jasperan/emotion-engine/tui/internal/api"
	"github.com/jasperan/emotion-engine/tui/internal/panels"
)

func press(s string) tea.KeyPressMsg {
	switch s {
	case "enter":
		return tea.KeyPressMsg{Code: tea.KeyEnter}
	case "esc":
		return tea.KeyPressMsg{Code: tea.KeyEscape}
	case "tab":
		return tea.KeyPressMsg{Code: tea.KeyTab}
	case "f1":
		return tea.KeyPressMsg{Code: tea.KeyF1}
	case "space":
		return spacePress()
	}
	return tea.KeyPressMsg{Code: []rune(s)[0], Text: s}
}

// decode builds typed records from the JSON the backend would send.
func decode[T any](t *testing.T, raw string) T {
	t.Helper()
	var v T
	if err := json.Unmarshal([]byte(raw), &v); err != nil {
		t.Fatalf("bad fixture: %v", err)
	}
	return v
}

// records is a run of three recorded steps in which Ann walks to Ben, and the
// persona still holds where everybody was before step 1.
func records(t *testing.T, status string) sessionLoadedMsg {
	t.Helper()
	step := func(n int, annAt string, annStress int) string {
		return fmt.Sprintf(`{"step_index":%d,"actions":[{"agent_id":"a","agent_name":"Ann Lee #1","action_type":"cinematic",
		  "parameters":{"action":"looks around","speech":"Ben, step %d!","thought":"thought %d","emotion":"calm","location":%q}}],
		 "state_snapshot":{"hazard_level":%d,"locations":{"hall":{},"yard":{"hazard_affected":true}},"agents":{
		  "a":{"role":"human","name":"Ann Lee #1","location":%q,"health":10,"stress_level":%d},
		  "b":{"role":"human","name":"Ben Roy #2","location":"yard","health":8,"stress_level":4}}},
		 "step_metrics":{"avg_stress":%d}}`, n, n, n, annAt, n, annAt, annStress, annStress)
	}
	return sessionLoadedMsg{
		title: "Rising Flood",
		run:   decode[*api.RunResponse](t, fmt.Sprintf(`{"id":"run-12345678","scenario_id":"s","status":%q,"current_step":3,"max_steps":9,"evaluation":{"scores":{"empathy":7},"narrative":"They kept together."}}`, status)),
		agents: decode[[]api.AgentStatus](t, `[{"id":"env","name":"Flood System","role":"environment"},
		 {"id":"a","name":"Ann Lee #1","role":"human","persona":{"location":"hall","health":10,"stress_level":2}},
		 {"id":"b","name":"Ben Roy #2","role":"human","persona":{"location":"yard","health":8,"stress_level":4}}]`),
		steps: decode[[]api.StepResponse](t, "["+step(1, "hall", 2)+","+step(2, "yard", 5)+","+step(3, "yard", 5)+"]"),
		messages: decode[[]api.MessageResponse](t, `[{"from_agent_id":"env","step_index":1,"content":"Water at the door."},
		 {"from_agent_id":"a","step_index":1,"content":"Ben, step 1!"}]`),
	}
}

func openDashboard(t *testing.T, status string, w, h int) App {
	t.Helper()
	a := NewApp(Options{ServerURL: "http://127.0.0.1:1", Version: "test"})
	a.width, a.height = w, h
	m, _ := a.Update(SwitchScreenMsg{Screen: ScreenDashboard, Data: "run-12345678"})
	a = m.(App)
	msg := records(t, status)
	msg.s = a.session
	a.session.connected = true
	m, _ = a.Update(msg)
	return m.(App)
}

func keys(t *testing.T, a App, ks ...string) (App, tea.Cmd) {
	t.Helper()
	var cmd tea.Cmd
	for _, k := range ks {
		var m tea.Model
		m, cmd = a.Update(press(k))
		a = m.(App)
	}
	return a, cmd
}

func follow(t *testing.T, a App, cmd tea.Cmd) App {
	t.Helper()
	m, _ := a.Update(requireSwitch(t, cmd))
	return m.(App)
}

func fits(t *testing.T, what, out string, w, h int) {
	t.Helper()
	if got := lipgloss.Height(out); got != h {
		t.Errorf("%s at %dx%d is %d rows", what, w, h, got)
	}
	for i, l := range strings.Split(out, "\n") {
		if got := ansi.StringWidth(l); got > w {
			t.Errorf("%s at %dx%d: line %d is %d cells: %q", what, w, h, i, got, ansi.Strip(l))
			return
		}
	}
}

var windows = [][2]int{{60, 16}, {80, 24}, {120, 35}, {200, 50}}

// The live screens used to draw more rows than the window has, which pushed the
// status line, and with it the run's state, out of sight.
func TestRunScreensFitTheWindow(t *testing.T) {
	for _, size := range windows {
		w, h := size[0], size[1]
		a := openDashboard(t, "running", w, h)
		for range panelModeCount {
			fits(t, "dashboard "+a.dashboard.panel.String(), a.render(), w, h)
			a, _ = keys(t, a, "tab")
		}
		for _, k := range []string{"enter", "j", "g", "f1"} {
			a, _ = keys(t, a, k)
			fits(t, "dashboard after "+k, a.render(), w, h)
		}
		a, _ = keys(t, a, "esc")
		a, cmd := keys(t, a, "t")
		a = follow(t, a, cmd)
		fits(t, "theater", a.render(), w, h)

		r := NewReplayModel(nil, "run-12345678")
		r, _ = r.Update(replayLoadedMsg{runID: "run-12345678", data: records(t, "completed")})
		for range replayPanelCount {
			fits(t, "replay", r.View(w, h), w, h)
			r, _ = r.Update(press("tab"))
		}
		an := NewAnalyticsModel(nil)
		an, _ = an.Update(analyticsLoadedMsg{runs: twoRuns(), names: map[string]string{"s1": strings.Repeat("Long name ", 20)}})
		fits(t, "analytics", an.View(w, h), w, h)
		for s := ScreenSplash; s <= ScreenAnalytics; s++ {
			fits(t, "help", HelpModel{}.View(w, h, s), w, h)
		}
	}
	for _, size := range windows[1:] {
		sc := scenarioScreen(twoScenarios())
		sc, _ = sc.Update(tea.WindowSizeMsg{Width: size[0], Height: size[1]})
		fits(t, "scenarios", sc.View(size[0], size[1]), size[0], size[1])
		hi := historyScreen(twoRuns())
		hi, _ = hi.Update(tea.WindowSizeMsg{Width: size[0], Height: size[1]})
		fits(t, "history", hi.View(size[0], size[1]), size[0], size[1])
		l := resized(newFocusedLauncher(), size[0], size[1])
		l.scenario = &twoScenarios()[0]
		fits(t, "launcher", l.View(size[0], size[1]), size[0], size[1])
		s := NewSplashModel(api.NewClient("http://127.0.0.1:1"), Options{Notes: []string{strings.Repeat("note ", 40)}})
		s.err = errors.New("refused")
		fits(t, "splash", s.View(size[0], size[1]), size[0], size[1])
	}
}

func resized(m LauncherModel, w, h int) LauncherModel { return size(m, w, h) }

func TestATinyWindowSaysSo(t *testing.T) {
	a := openDashboard(t, "running", 40, 10)
	if out := a.render(); !strings.Contains(out, "at least 60x16") {
		t.Errorf("%q", out)
	}
}

func TestDashboardOpensWithWhatAlreadyHappened(t *testing.T) {
	a := openDashboard(t, "running", 120, 40)
	out := ansi.Strip(a.render())
	for _, want := range []string{"Rising Flood #run-1234", "running", "step 3/9", "Hazard 3/10", "“Ben, step 3!”", "yard 2", "Ann Lee to Ben Roy"} {
		if !strings.Contains(out, want) {
			t.Errorf("the dashboard lacks %q:\n%s", want, out)
		}
	}
	if strings.Contains(out, "Flood System (") || len(a.session.state.People) != 2 {
		t.Error("the environment is listed among the people")
	}
}

// Events that arrive while the records load belong after them.
func TestEventsDuringLoadingAreNotLost(t *testing.T) {
	s := newSession(api.NewClient("http://127.0.0.1:1"), "r")
	stream := &api.Stream{}
	s.stream, s.connected = stream, true
	s.update(sessionEventsMsg{s: s, stream: stream, ok: true, batch: []api.WSMessage{
		{Event: "message", Data: map[string]interface{}{"data": map[string]interface{}{"from_agent": "b", "content": "I hear you.", "step_index": 4.0}}},
		{Event: "run_paused", Data: map[string]interface{}{"step": 3.0}},
	}})
	msg := records(t, "running")
	msg.s = s
	s.update(msg)
	last, _ := s.state.At(s.state.Seq() - 1)
	if last.Speech != "I hear you." || last.Name != "Ben Roy" || s.state.Status != "paused" {
		t.Errorf("after loading: %+v, status %q", last, s.state.Status)
	}
	// A batch from a connection that was replaced must not reach the state.
	s.update(sessionEventsMsg{s: s, stream: &api.Stream{}, ok: true, batch: []api.WSMessage{{Event: "run_completed"}}})
	if s.state.Status != "paused" {
		t.Error("an event from an old connection was applied")
	}
}

func TestStoppingNeedsASecondPress(t *testing.T) {
	a := openDashboard(t, "running", 120, 40)
	a, cmd := keys(t, a, "s")
	if cmd != nil {
		t.Fatal("one press of s stopped the run")
	}
	if !strings.Contains(ansi.Strip(a.render()), "Press s again to stop") {
		t.Error("nothing asks for confirmation")
	}
	a, _ = keys(t, a, "j")
	a, cmd = keys(t, a, "s")
	if cmd != nil {
		t.Fatal("s, another key, s stopped the run")
	}
	if _, cmd = keys(t, a, "s"); cmd == nil {
		t.Error("s, s did not stop the run")
	}
}

func TestPauseSaysWhatItWillDo(t *testing.T) {
	a := openDashboard(t, "running", 120, 40)
	a, cmd := keys(t, a, "space")
	if cmd == nil || !strings.Contains(ansi.Strip(a.render()), "pausing after this step") {
		t.Error("space gave no sign that the run will pause")
	}
	for status, want := range map[string]string{"completed": "The run has finished", "paused": "cannot be resumed"} {
		a := openDashboard(t, status, 120, 40)
		a.session.state.LoadedInEngine = false
		if a, cmd = keys(t, a, "space"); cmd != nil || !strings.Contains(ansi.Strip(a.render()), want) {
			t.Errorf("space on a %s run: want %q", status, want)
		}
	}
}

func TestFeedStaysWhereItIsRead(t *testing.T) {
	a := openDashboard(t, "running", 120, 40)
	a, _ = keys(t, a, "k", "k")
	at := a.dashboard.anchor
	if at < 0 {
		t.Fatal("k did not leave the newest entry")
	}
	a.session.state.Message(4, "b", "", "", "A new line")
	// Ben's own card shows what he says at once; only the feed holds still.
	if out := ansi.Strip(a.render()); strings.Count(out, "A new line") != 1 || !strings.Contains(out, "3 newer below") {
		t.Errorf("the feed moved under the reader:\n%s", out)
	}
	a, _ = keys(t, a, "j", "j", "j")
	if a.dashboard.anchor != -1 || strings.Count(ansi.Strip(a.render()), "A new line") != 2 {
		t.Error("scrolling down to the end does not follow the run again")
	}
	a, _ = keys(t, a, "k", "k", "k", "k", "k", "k", "k", "k", "k", "k", "k", "k")
	if a.dashboard.anchor <= a.session.state.First() {
		t.Error("scrolling up ran past the first entry")
	}
}

func TestFilterAppliesToTheFeed(t *testing.T) {
	a := openDashboard(t, "running", 120, 40)
	a, _ = keys(t, a, "f", "f", "f")
	if a.dashboard.filter != panels.FilterMovement {
		t.Fatalf("filter %v", a.dashboard.filter)
	}
	out := ansi.Strip(a.render())
	if !strings.Contains(out, "Ann Lee moved from hall to yard") || strings.Contains(out, "Water at the door") {
		t.Errorf("movement filter shows:\n%s", out)
	}
}

func TestTheaterSharesTheDashboardsRun(t *testing.T) {
	a := openDashboard(t, "running", 120, 40)
	a, _ = keys(t, a, "tab", "2")
	s := a.session
	a, cmd := keys(t, a, "t")
	a = follow(t, a, cmd)
	if out := ansi.Strip(a.render()); !strings.Contains(out, "“Ben, step 3!”") || !strings.Contains(out, "thought 3") {
		t.Errorf("the theater opened empty:\n%s", out)
	}
	a, cmd = keys(t, a, "q")
	a = follow(t, a, cmd)
	if a.session != s || s.closed || a.dashboard.panel != PanelMap || a.dashboard.selected != 1 {
		t.Error("coming back from the theater started over")
	}
	a, cmd = keys(t, a, "q")
	a = follow(t, a, cmd)
	if !s.closed || a.session != nil {
		t.Error("leaving the live screens left the connection open")
	}
}

func TestTheaterHoldsWhileReading(t *testing.T) {
	a := openDashboard(t, "running", 120, 40)
	m := NewTheaterModel(a.session)
	m, _ = m.Update(spacePress())
	a.session.state.Message(4, "b", "", "", "Later words")
	if strings.Contains(m.View(120, 40), "Later words") {
		t.Error("a held stage moved on")
	}
	m, _ = m.Update(spacePress())
	if !strings.Contains(m.View(120, 40), "Later words") {
		t.Error("the stage does not follow after releasing it")
	}
	m, _ = m.Update(press("2"))
	if out := m.View(120, 40); strings.Contains(out, "step 3!") || !strings.Contains(out, "Later words") {
		t.Error("focus on one person shows others, or not them")
	}
}

func TestHelpCoversTheScreenBelow(t *testing.T) {
	a := openDashboard(t, "running", 80, 24)
	a, _ = keys(t, a, "f1")
	a, cmd := keys(t, a, "s")
	a, cmd2 := keys(t, a, "s")
	if cmd != nil || cmd2 != nil || !a.showHelp {
		t.Error("keys reached the screen hidden by the help")
	}
	if a, cmd = keys(t, a, "q"); cmd != nil || a.showHelp || a.screen != ScreenDashboard {
		t.Error("q did not simply close the help")
	}
}

// A screen that is opened after the window size was reported has to be told,
// or its form is laid out for a default size.
func TestNewScreensLearnTheWindowSize(t *testing.T) {
	a := NewApp(Options{ServerURL: "http://127.0.0.1:1"})
	m, _ := a.Update(tea.WindowSizeMsg{Width: 100, Height: 30})
	m, _ = m.(App).Update(SwitchScreenMsg{Screen: ScreenScenarios})
	if s := m.(App).scenarios; s.width != 100 || s.height != 30 {
		t.Errorf("the scenario list believes the window is %dx%d", s.width, s.height)
	}
}

func TestReadOnlySessionsCannotChangeAnything(t *testing.T) {
	sc := scenarioScreen(twoScenarios())
	sc.readOnly = true
	sc, cmd := sc.Update(press("enter"))
	if _, switched := switchMsg(cmd); switched || !strings.Contains(sc.View(100, 30), "read-only") {
		t.Error("a read-only visitor reached the launcher")
	}
	a := openDashboard(t, "running", 120, 40)
	a.dashboard.readOnly = true
	for _, k := range []string{"space", "s", "s"} {
		if a, cmd = keys(t, a, k); cmd != nil {
			t.Errorf("%s acted on the run in a read-only session", k)
		}
	}
}

func TestReplayShowsEachStepAsItWas(t *testing.T) {
	m := NewReplayModel(nil, "run-12345678")
	m, _ = m.Update(replayLoadedMsg{runID: "run-12345678", data: records(t, "completed")})
	see := func() string { return ansi.Strip(m.View(140, 40)) }

	if out := see(); !strings.Contains(out, "step 1 of 3") || !strings.Contains(out, "Water at the door.") || !strings.Contains(out, "“Ben, step 1!”") {
		t.Errorf("the first step is not shown when the replay opens:\n%s", out)
	}
	m, _ = m.Update(press("l"))
	if out := see(); !strings.Contains(out, "“Ben, step 2!”") || strings.Contains(out, "step 1!") || !strings.Contains(out, "5 +3") || !strings.Contains(out, "Ann Lee moved from hall to yard") {
		t.Errorf("step 2:\n%s", out)
	}
	m, _ = m.Update(press("d"))
	if out := see(); !strings.Contains(out, "Ann Lee stress 2 -> 5") || !strings.Contains(out, "Hazard 1 -> 2") {
		t.Errorf("changes in step 2:\n%s", out)
	}
	m, _ = m.Update(press("d"))
	forward := see()
	m, _ = m.Update(press("L"))
	m, _ = m.Update(press("h"))
	if back := see(); back != forward {
		t.Errorf("step 2 looks different when reached from the other side:\n%s\n--\n%s", forward, back)
	}
	m, _ = m.Update(press("e"))
	if out := see(); !strings.Contains(out, "step 3 of 3") || !strings.Contains(out, "They kept together.") || !strings.Contains(out, "empathy") {
		t.Errorf("evaluation:\n%s", out)
	}
	m, _ = m.Update(press("l"))
	if m.pos != 2 {
		t.Error("stepped past the end")
	}
}

func TestReplayPlayback(t *testing.T) {
	m := NewReplayModel(nil, "r")
	m, _ = m.Update(replayLoadedMsg{runID: "r", data: records(t, "completed")})
	m, cmd := m.Update(spacePress())
	if !m.playing || cmd == nil {
		t.Fatal("space did not start playback")
	}
	old := m.gen
	m, _ = m.Update(press("+")) // reschedules, so the tick already under way is void
	m, _ = m.Update(replayTickMsg{old})
	if m.pos != 0 {
		t.Error("a tick from before the speed change still advanced the replay")
	}
	for range 5 {
		m, _ = m.Update(replayTickMsg{m.gen})
	}
	if m.pos != 2 || m.playing {
		t.Errorf("playback ended at %d, playing=%v", m.pos, m.playing)
	}
	m, _ = m.Update(spacePress())
	if m.pos != 0 || !m.playing {
		t.Error("space at the end does not play again")
	}
	for range 9 {
		m, _ = m.Update(press("+"))
	}
	if m.speed != fastest {
		t.Errorf("fastest is %v", m.speed)
	}
	for range 9 {
		m, _ = m.Update(press("-"))
	}
	if m.speed != slowest {
		t.Errorf("slowest is %v", m.speed)
	}
}

func TestReplayOfARunWithoutSteps(t *testing.T) {
	d := records(t, "failed")
	d.steps, d.messages = nil, nil
	m := NewReplayModel(nil, "r")
	m, _ = m.Update(replayLoadedMsg{runID: "r", data: d})
	for _, k := range []string{"l", "L", "e", "space", "end"} {
		m, _ = m.Update(press(k))
	}
	if !strings.Contains(m.View(80, 24), "no recorded steps") {
		t.Error("an empty recording is not explained")
	}
	_, cmd := m.Update(press("q"))
	if sw := requireSwitch(t, cmd); sw.Screen != ScreenHistory {
		t.Errorf("q opened %v", sw.Screen)
	}
}

func TestAnalyticsComparesWithinAScenario(t *testing.T) {
	runs := decode[[]api.RunResponse](t, `[
	 {"id":"aaaaaaaa1","scenario_id":"s1","status":"completed","seed":1,"metrics":{"avg_health":9,"avg_stress":4}},
	 {"id":"bbbbbbbb1","scenario_id":"s1","status":"completed","seed":2,"metrics":{"avg_health":5,"avg_stress":8}},
	 {"id":"dddddddd1","scenario_id":"s1","status":"completed","seed":3,"metrics":{"avg_health":7,"avg_stress":6}},
	 {"id":"cccccccc1","scenario_id":"s2","status":"completed","metrics":{"avg_health":1}}]`)
	m := NewAnalyticsModel(nil)
	m, _ = m.Update(analyticsLoadedMsg{runs: runs, names: map[string]string{"s1": "Flood", "s2": "Blackout"}})
	m, _ = m.Update(datalakeMsg{err: errors.New("Datalake is not enabled (HTTP 503)")})
	if out := ansi.Strip(m.View(120, 30)); !strings.Contains(out, "mean 6, from 5 to 7") || strings.Contains(out, "datalake") {
		t.Errorf("comparison:\n%s", out)
	}
	m, _ = m.Update(press("s")) // Blackout sorts first
	if got := m.shown(); len(got) != 1 || got[0].ID != "cccccccc1" {
		t.Errorf("filtered to %v", got)
	}
	_, cmd := m.Update(press("enter"))
	if sw := requireSwitch(t, cmd); sw.Data != "cccccccc1" {
		t.Errorf("opened %v", sw.Data)
	}
	m, _ = m.Update(analyticsLoadedMsg{})
	m, _ = m.Update(press("s"))
	if !strings.Contains(m.View(80, 24), "No runs yet") {
		t.Error("no runs are not explained")
	}
}

// The launcher has to send what was typed, and leave the model server to the
// backend unless one was chosen.
func TestLauncherRequest(t *testing.T) {
	var got map[string]interface{}
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if strings.HasSuffix(r.URL.Path, "/control") {
			fmt.Fprint(w, `{}`)
			return
		}
		got = nil
		_ = json.NewDecoder(r.Body).Decode(&got)
		fmt.Fprint(w, `{"id":"new"}`)
	}))
	defer srv.Close()
	m := NewLauncherModel(api.NewClient(srv.URL), "s1")
	m.answers.maxSteps, m.answers.seed = "12", "0"
	if msg := m.createRun()().(runCreatedMsg); msg.err != nil {
		t.Fatal(msg.err)
	}
	if got["max_steps"] != 12.0 || got["seed"] != 0.0 || got["llm_backend"] != nil {
		t.Errorf("sent %v", got)
	}
	m.answers.provider = "vllm"
	m.createRun()()
	if got["llm_backend"] != "vllm" {
		t.Errorf("choosing vLLM sent %v", got)
	}
}
