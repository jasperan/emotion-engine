package panels

import (
	"encoding/json"
	"fmt"
	"strings"
	"testing"

	"charm.land/lipgloss/v2"
	"github.com/charmbracelet/x/ansi"
	"github.com/jasperan/emotion-engine/tui/internal/api"
	"github.com/jasperan/emotion-engine/tui/internal/live"
)

// crowd builds a run with the content that breaks layouts: long names,
// namesakes, wide characters, an endless word and very long speech.
func crowd(t *testing.T, people, steps int) *live.State {
	t.Helper()
	var agents []map[string]any
	world := map[string]any{}
	names := []string{"Dr. Sarah Chen", `Robert "Bobby" Bartholomew-Williamson III`, "山田 花子", "Dr. Sarah Chen"}
	for i := range people {
		id := fmt.Sprintf("p%d", i)
		name := fmt.Sprintf("%s #%d", names[i%len(names)], i+1)
		agents = append(agents, map[string]any{"id": id, "name": name, "role": "human",
			"persona":      map[string]any{"occupation": "High School Student (Exchange)", "age": 17, "openness": 6, "empathy_level": 9, "health": 10, "stress_level": 2, "location": "a", "backstory": strings.Repeat("Grew up by the river. ", 30)},
			"current_plan": map[string]any{"goal": strings.Repeat("reach the hill ", 9), "current_step": "climb", "step_progress": "1/3"}})
		world[id] = map[string]any{"role": "human", "name": name, "location": []string{"a", "a_very_long_location_name_indeed"}[i%2], "health": 9 - i%9, "stress_level": 1 + i%10, "inventory": []string{"rope"}}
	}
	raw, _ := json.Marshal(agents)
	var list []api.AgentStatus
	if err := json.Unmarshal(raw, &list); err != nil {
		t.Fatal(err)
	}
	s := live.New()
	s.SetAgents(list)
	speech := "Sarah, 花子! " + strings.Repeat("we have to go up the hill before the water takes the road ", 60) + strings.Repeat("x", 300)
	for n := 1; n <= steps; n++ {
		var actions []any
		for i := range people {
			actions = append(actions, map[string]any{"agent_id": fmt.Sprintf("p%d", i), "action_type": "cinematic",
				"parameters": map[string]any{"speech": speech, "action": "climbs", "thought": speech, "emotion": "fear"}})
		}
		payload, _ := json.Marshal(map[string]any{"event": "step_completed", "data": map[string]any{"step": n, "actions": actions,
			"world_state":       map[string]any{"hazard_level": 7, "weather": "heavy_rain", "locations": map[string]any{"a": map[string]any{"nearby": []string{"b", "c"}, "hazard_affected": true}, "b": map[string]any{}}, "agents": world},
			"agent_telemetry":   map[string]any{"p0": map[string]any{"tick_count": n, "consecutive_failures": 2, "last_error": strings.Repeat("connection refused ", 9), "status": "failed"}},
			"emotion_contagion": map[string]any{"recent_events": []any{map[string]any{"source_id": "p0", "target_id": "p1", "step": n}}},
			"social_dynamics":   map[string]any{"influence_data": map[string]any{"nodes": []any{map[string]any{"id": "p0", "influence_exerted": 0.4}}, "edges": []any{map[string]any{"source": "p0", "target": "p1", "weight": 0.4}}}}}})
		var evt api.WSMessage
		if err := json.Unmarshal(payload, &evt); err != nil {
			t.Fatal(err)
		}
		s.Apply(evt)
	}
	return s
}

func all(s *live.State) map[string]func(w, h int) string {
	n := max(len(s.People)-1, 0)
	out := map[string]func(w, h int) string{
		"feed":          func(w, h int) string { return Feed(s, FilterAll, -1, w, h) },
		"feed-speech":   func(w, h int) string { return Feed(s, FilterSpeech, s.First()+1, w, h) },
		"feed-moves":    func(w, h int) string { return Feed(s, FilterMovement, -1, w, h) },
		"step":          func(w, h int) string { v, _ := Step(s, 3, w, h); return v },
		"world":         func(w, h int) string { return World(s, w, h) },
		"map":           func(w, h int) string { return Map(s, w, h) },
		"relationships": func(w, h int) string { return Relationships(s, n, w, h) },
		"negotiations":  func(w, h int) string { v, _ := Negotiations(s, 1, w, h); return v },
		"social":        func(w, h int) string { return Social(s, false, w, h) },
		"social-replay": func(w, h int) string { return Social(s, true, w, h) },
		"network":       func(w, h int) string { return Network(s, NetworkTogether, w, h) },
		"influence":     func(w, h int) string { return Network(s, NetworkInfluence, w, h) },
		"telemetry":     func(w, h int) string { return Telemetry(s, false, w, h) },
		"changes":       func(w, h int) string { return Changes(s, w, h) },
		"panes":         func(w, h int) string { return Panes(s, n, w, h) },
		"grid":          func(w, h int) string { return Grid(s, n, w, h) },
		"roster":        func(w, h int) string { return Roster(s, n, w, h) },
		"table":         func(w, h int) string { return PeopleTable(s, w, h) },
	}
	if len(s.People) > 0 {
		out["mind"] = func(w, h int) string { v, _ := Mind(s, n, 2, w, h); return v }
	}
	return out
}

// Every panel must fill exactly the space it was given. A panel one row too
// tall pushes the status line off the screen; one column too wide wraps every
// line below it.
func TestPanelsFillExactlyTheirSpace(t *testing.T) {
	for label, s := range map[string]*live.State{"empty": live.New(), "one": crowd(t, 1, 1), "crowd": crowd(t, 12, 3), "many": crowd(t, 40, 1), "not started": crowd(t, 5, 0)} {
		for name, draw := range all(s) {
			for _, size := range [][2]int{{28, 14}, {35, 21}, {52, 22}, {62, 33}, {104, 48}} {
				out := draw(size[0], size[1])
				if h := lipgloss.Height(out); h != size[1] {
					t.Errorf("%s/%s at %v is %d rows", label, name, size, h)
				}
				for i, l := range strings.Split(out, "\n") {
					if w := ansi.StringWidth(l); w != size[0] {
						t.Errorf("%s/%s at %v: line %d is %d cells: %q", label, name, size, i, w, ansi.Strip(l))
						break
					}
				}
			}
		}
	}
}

func TestSelectedPersonIsAlwaysVisible(t *testing.T) {
	s := crowd(t, 40, 1)
	for _, sel := range []int{0, 7, 39} {
		mark := fmt.Sprintf("▸%d ", sel+1)
		if out := ansi.Strip(Panes(s, sel, 60, 30)); !strings.Contains(out, mark) {
			t.Errorf("cards do not show person %d", sel+1)
		}
		if out := ansi.Strip(Grid(s, sel, 120, 30)); !strings.Contains(out, mark) {
			t.Errorf("grid does not show person %d", sel+1)
		}
		if out := ansi.Strip(Roster(s, sel, 28, 20)); !strings.Contains(out, "▸") {
			t.Errorf("list does not show person %d", sel+1)
		}
	}
}

func TestLongSpeechIsCutInTheFeedAndWholeInTheMindView(t *testing.T) {
	s := crowd(t, 1, 1)
	feed := ansi.Strip(Feed(s, FilterSpeech, -1, 60, 30))
	if !strings.Contains(feed, "…") {
		t.Error("the feed does not show that a long speech was cut")
	}
	_, end := Mind(s, 0, 0, 80, 24)
	bottom, _ := Mind(s, 0, end, 80, 24)
	if !strings.Contains(ansi.Strip(bottom), "Grew up by the river.") {
		t.Error("the end of the mind view cannot be reached by scrolling")
	}
	var whole strings.Builder
	for i := 0; i <= end; i++ {
		v, _ := Mind(s, 0, i, 80, 24)
		whole.WriteString(ansi.Strip(v))
	}
	if !strings.Contains(whole.String(), "xxx”") {
		t.Error("the end of the speech is not in the mind view")
	}
}

// Nothing the engine never produced may look like a reading.
func TestPanelsWithoutDataSaySo(t *testing.T) {
	s := crowd(t, 3, 0)
	for name, want := range map[string]string{
		"negotiations": "No proposals or votes", "social": "Nobody's stress has spread", "map": "nobody has changed place yet",
		"network": "when the first step finishes", "changes": "no step has finished yet", "telemetry": "Sent by the engine",
	} {
		out := strings.Join(strings.Fields(strings.NewReplacer("│", "", "\n", " ").Replace(ansi.Strip(all(s)[name](60, 24)))), " ")
		if !strings.Contains(out, want) {
			t.Errorf("%s does not say %q:\n%s", name, want, out)
		}
	}
}

// Two namesakes differ only in the number at the end of their names, so that is
// the part a narrow row must not cut.
func TestNarrowRowsKeepNamesakesApart(t *testing.T) {
	s := crowd(t, 4, 1)
	s.Contagions = []live.Contagion{{Step: 1, From: s.People[0].Display, To: s.People[3].Display, Before: 3, After: 4}}
	if out := ansi.Strip(Social(s, false, 44, 20)); !strings.Contains(out, "#1 to") || !strings.Contains(out, "#4") {
		t.Errorf("the numbers were cut:\n%s", out)
	}
}

func TestFeedPutsThePlaceBesideTheTurn(t *testing.T) {
	out := ansi.Strip(Feed(crowd(t, 2, 1), FilterAll, -1, 80, 40))
	for _, l := range strings.Split(out, "\n") {
		if strings.TrimSpace(strings.Trim(l, "│")) == "a" {
			t.Errorf("a row holds nothing but a place:\n%s", out)
		}
	}
	if !strings.Contains(out, "fear") || !strings.Contains(out, " a │") {
		t.Errorf("the place is missing:\n%s", out)
	}
}

func TestFailingModelIsNotReportedAsWaiting(t *testing.T) {
	s := crowd(t, 2, 0)
	s.Telemetry = []live.Telemetry{{Name: "Ann", Failures: 1, LastError: "connection refused"}}
	out := ansi.Strip(Feed(s, FilterAll, -1, 100, 20))
	if !strings.Contains(out, "connection refused") || strings.Contains(out, "Waiting for the first turn") {
		t.Errorf("%s", out)
	}
}

func TestSocialDoesNotSpeakForStepsItNeverSaw(t *testing.T) {
	s := crowd(t, 2, 0)
	s.LoadedAt = 4
	if out := ansi.Strip(Social(s, false, 110, 20)); !strings.Contains(out, "since this view was opened at step 4") {
		t.Errorf("%s", out)
	}
}
