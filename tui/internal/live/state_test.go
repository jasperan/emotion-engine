package live

import (
	"encoding/json"
	"strings"
	"testing"

	"github.com/jasperan/emotion-engine/tui/internal/api"
)

// The payloads in this file have the shape the backend sends, including the
// parts that are easy to get wrong: messages arrive in an envelope, location
// changes are not a list, and one turn is reported three times.

func event(t *testing.T, name, data string) api.WSMessage {
	t.Helper()
	m := api.WSMessage{Event: name}
	if err := json.Unmarshal([]byte(data), &m.Data); err != nil {
		t.Fatalf("bad fixture for %s: %v", name, err)
	}
	return m
}

func cast(t *testing.T) *State {
	t.Helper()
	var agents []api.AgentStatus
	raw := `[
	 {"id":"env","name":"Flood System","role":"environment","dynamic_state":{},"persona":{}},
	 {"id":"s1","name":"Dr. Sarah Chen #1","role":"human","persona":{"health":10,"stress_level":2,"location":"shelter","age":40,"occupation":"ER Doctor","openness":6}},
	 {"id":"m2","name":"Marcus Thompson #2","role":"human","persona":{"health":10,"stress_level":3,"location":"street"}},
	 {"id":"b3","name":"Robert \"Bobby\" Williams #3","role":"human","persona":{"health":7,"stress_level":2,"location":"street"}},
	 {"id":"s4","name":"Dr. Sarah Chen #4","role":"human","persona":{"health":10,"stress_level":2,"location":"rooftop"}}]`
	if err := json.Unmarshal([]byte(raw), &agents); err != nil {
		t.Fatal(err)
	}
	s := New()
	s.SetAgents(agents)
	return s
}

func said(from, content string, step int) string {
	b, _ := json.Marshal(map[string]any{"type": "message", "data": map[string]any{
		"from_agent": from, "from_agent_name": "ignored", "to_target": "broadcast",
		"message_type": "broadcast", "content": content, "step_index": step}})
	return string(b)
}

const step1 = `{"step":1,
 "actions":[{"agent_id":"m2","agent_name":"Marcus Thompson #2","action_type":"cinematic","parameters":{
   "action":"grabs the rope","thought":"I can hold them both","emotion":"resolve","speech":"Bobby, take this end.","location":"street"}}],
 "world_state":{"hazard_level":4,"locations":{"street":{"hazard_affected":true,"nearby":["shelter"]},"shelter":{},"rooftop":{}},
  "agents":{"env":{"name":"Flood System","role":"environment","location":"unknown"},
   "s1":{"role":"human","name":"Dr. Sarah Chen #1","location":"street","health":9,"stress_level":5,"inventory":["rope"]},
   "m2":{"role":"human","name":"Marcus Thompson #2","location":"street","health":10,"stress_level":3},
   "b3":{"role":"human","name":"Bobby","location":"street","health":7,"stress_level":2},
   "s4":{"role":"human","name":"Dr. Sarah Chen #4","location":"rooftop","health":10,"stress_level":2}}}}`

func TestOneTurnReportedThreeTimesIsOneEntry(t *testing.T) {
	s := cast(t)
	s.Apply(event(t, "message", said("m2", "Bobby, take this end.", 1)))
	s.Apply(event(t, "scene_turn", `{"agent_id":"m2","agent_name":"Marcus Thompson #2","location":"street","step":1,
	  "action":"grabs the rope","speech":"Bobby, take this end.","thought":"I can hold them both","emotion":"resolve"}`))
	s.Apply(event(t, "step_completed", step1))

	var turns []Entry
	for _, e := range s.Entries {
		if e.Kind == KindTurn {
			turns = append(turns, e)
		}
	}
	if len(turns) != 1 {
		t.Fatalf("got %d turns, want 1: %+v", len(turns), turns)
	}
	e := turns[0]
	if e.Name != "Marcus Thompson" || e.Speech != "Bobby, take this end." || e.Action != "grabs the rope" ||
		e.Thought != "I can hold them both" || e.Emotion != "resolve" || e.Step != 1 || e.Location != "street" {
		t.Errorf("turn was not completed from its three reports: %+v", e)
	}
	if got := s.Addressed[[2]string{"m2", "b3"}]; got != 1 {
		t.Errorf("Marcus called Bobby by name once, counted %d", got)
	}
}

func TestEnvironmentSpeaksAsTheWorld(t *testing.T) {
	s := cast(t)
	s.Apply(event(t, "message", said("env", "The water is rising.", 1)))
	if len(s.Entries) != 1 || s.Entries[0].Kind != KindWorld || s.Entries[0].Name != "Flood System" || s.Entries[0].Text != "The water is rising." {
		t.Fatalf("narration was recorded as %+v", s.Entries)
	}
	if len(s.People) != 4 {
		t.Errorf("the environment was counted as a person: %d people", len(s.People))
	}
}

func TestStepComparesWithTheStepBefore(t *testing.T) {
	s := cast(t)
	s.Apply(event(t, "step_completed", step1))
	sarah := s.Person("s1")
	if sarah.Health != 9 || sarah.HealthDiff != -1 || sarah.Stress != 5 || sarah.StressDiff != 3 {
		t.Errorf("vitals: %+v", sarah)
	}
	all := strings.Join(s.Changes, "\n")
	for _, want := range []string{"Dr. Sarah Chen #1 health 10 -> 9", "Dr. Sarah Chen #1 stress 2 -> 5",
		"Dr. Sarah Chen #1 picked up rope", "Dr. Sarah Chen #1 moved from shelter to street"} {
		if !strings.Contains(all, want) {
			t.Errorf("changes lack %q:\n%s", want, all)
		}
	}
	if s.Joined[[2]string{"s1", "m2"}] != 1 || s.Joined[[2]string{"s1", "s4"}] != 0 {
		t.Errorf("joined: %v", s.Joined)
	}
	if s.Together[pairOf("s1", "m2")] != 1 || s.Together[pairOf("s1", "s4")] != 0 {
		t.Errorf("together: %v", s.Together)
	}

	// The recorded step arriving after the live one must not count twice.
	s.Apply(event(t, "step_completed", step1))
	if s.StepsCounted != 1 || s.Together[pairOf("s1", "m2")] != 1 || s.Joined[[2]string{"s1", "m2"}] != 1 {
		t.Errorf("a repeated step was counted again: %d steps", s.StepsCounted)
	}
}

func TestLiveMoveAndItsStepRecordAreOneMove(t *testing.T) {
	s := cast(t)
	s.Apply(event(t, "agent_moved", `{"agent_id":"s1","agent_name":"Dr. Sarah Chen #1","from":"shelter","to":"street","step":1}`))
	if s.Person("s1").Location != "street" {
		t.Fatal("the move did not take effect")
	}
	s.Apply(event(t, "step_completed", step1))
	n := 0
	for _, e := range s.Entries {
		if e.Kind == KindMove {
			n++
		}
	}
	if n != 1 || s.Joined[[2]string{"s1", "b3"}] != 1 {
		t.Errorf("%d move entries, joined %v", n, s.Joined)
	}
	if !strings.Contains(strings.Join(s.Changes, "\n"), "moved from shelter to street") {
		t.Errorf("the step's changes lost the move: %v", s.Changes)
	}
}

func TestCallingSomebodyByName(t *testing.T) {
	for _, tc := range []struct {
		name, speech string
		want         []string
	}{
		{"nickname", "Bobby, come here!", []string{"b3"}},
		{"surname", "Mr. Williams, sit down.", []string{"b3"}},
		{"nobody", "We need to move now.", nil},
		{"lower case is not a name", "that chen of events", nil},
		{"inside another word", "Bobbysocks everywhere", nil},
		// Two people are called Sarah Chen and neither is on the street.
		{"namesakes out of earshot", "Where is Sarah?", nil},
	} {
		t.Run(tc.name, func(t *testing.T) {
			s := cast(t)
			s.Apply(event(t, "message", said("m2", tc.speech, 1)))
			if len(s.Addressed) != len(tc.want) {
				t.Fatalf("addressed %v, want %v", s.Addressed, tc.want)
			}
			for _, id := range tc.want {
				if s.Addressed[[2]string{"m2", id}] != 1 {
					t.Errorf("addressed %v, want %s", s.Addressed, id)
				}
			}
		})
	}

	// With one of the two in the same place, that one is meant.
	s := cast(t)
	s.Person("s1").Location = "street"
	s.Apply(event(t, "message", said("m2", "Sarah, over here!", 1)))
	if s.Addressed[[2]string{"m2", "s1"}] != 1 || len(s.Addressed) != 1 {
		t.Errorf("the namesake within earshot was not chosen: %v", s.Addressed)
	}
}

func TestNumbersOnlyStayOnNamesakes(t *testing.T) {
	s := cast(t)
	for id, want := range map[string]string{"s1": "Dr. Sarah Chen #1", "s4": "Dr. Sarah Chen #4", "m2": "Marcus Thompson", "b3": `Robert "Bobby" Williams`} {
		if got := s.Person(id).Display; got != want {
			t.Errorf("%s is shown as %q, want %q", id, got, want)
		}
	}
	if got := s.Person("b3").Short; got != "Robert Williams" {
		t.Errorf("short name %q", got)
	}
}

func TestRunStatusFollowsTheEngine(t *testing.T) {
	s := cast(t)
	for _, tc := range [][2]string{{"run_started", "running"}, {"run_paused", "paused"}, {"run_started", "running"}, {"run_stopped", "cancelled"}, {"run_completed", "completed"}} {
		s.Apply(event(t, tc[0], `{"step":1}`))
		if s.Status != tc[1] {
			t.Errorf("%s left the status at %q, want %q", tc[0], s.Status, tc[1])
		}
	}
	s.Status = "paused"
	s.Apply(event(t, "connected", `{"status":"not_found"}`))
	if s.LoadedInEngine || s.Status != "paused" {
		t.Errorf("a run without an engine: loaded=%v status=%q", s.LoadedInEngine, s.Status)
	}
}

func TestStreamingAndFailure(t *testing.T) {
	s := cast(t)
	s.Apply(event(t, "token_stream", `{"agent_id":"m2","tokens":"{\"action\": \"runs"}`))
	p := s.Person("m2")
	if !p.Generating || Readable(p.Stream.String()) != "action: runs" {
		t.Errorf("streaming: %v %q", p.Generating, Readable(p.Stream.String()))
	}
	s.Apply(event(t, "token_done", `{"agent_id":"m2","latency_ms":1200}`))
	if p.Generating || p.LatencyMs != 1200 {
		t.Errorf("after token_done: %v %d", p.Generating, p.LatencyMs)
	}
	s.Apply(event(t, "token_stream", `{"agent_id":"m2","tokens":"new"}`))
	if p.Stream.String() != "new" {
		t.Errorf("the next answer was appended to the last: %q", p.Stream.String())
	}
	s.Apply(event(t, "agent_error", `{"agent_id":"m2","agent_name":"x","error":"model not found","step":2}`))
	last := s.Entries[len(s.Entries)-1]
	if last.Kind != KindError || last.Name != "Marcus Thompson" || last.Text != "model not found" {
		t.Errorf("failure recorded as %+v", last)
	}
}

func TestContagionArrivesTwiceButCountsOnce(t *testing.T) {
	s := cast(t)
	one := `{"source_id":"m2","target_id":"b3","target_stress_before":2,"target_stress_after":3,"location":"street","step":1,"mechanism":"panic_spread"}`
	s.Apply(event(t, "emotion_contagion", one))
	s.Apply(event(t, "step_completed", `{"step":1,"world_state":{},"emotion_contagion":{"recent_events":[`+one+`]}}`))
	if len(s.Contagions) != 1 {
		t.Errorf("%d transfers, want 1", len(s.Contagions))
	}
}

func TestHelpIsTheSameLiveAndRecorded(t *testing.T) {
	s := cast(t)
	s.Apply(event(t, "agent_helped", `{"agent_id":"m2","target_id":"b3","step":1}`))
	s.Apply(event(t, "step_completed", `{"step":1,"world_state":{},"actions":[{"agent_id":"m2","action_type":"help","target":"Robert \"Bobby\" Williams #3","parameters":{}}]}`))
	if s.Helped[[2]string{"m2", "b3"}] != 1 {
		t.Errorf("helped %v", s.Helped)
	}
	recorded := cast(t)
	recorded.ApplyStep(1, nil, []map[string]interface{}{{"agent_id": "m2", "action_type": "help", "target": `Robert "Bobby" Williams #3`}})
	if recorded.Helped[[2]string{"m2", "b3"}] != 1 {
		t.Errorf("the recorded help was lost: %v", recorded.Helped)
	}
}

func TestTimelineKeepsItsPlaceWhenTrimmed(t *testing.T) {
	s := cast(t)
	for i := 1; i <= maxEntries+10; i++ {
		s.Apply(event(t, "message", said("env", "tick", i)))
	}
	if len(s.Entries) > maxEntries {
		t.Fatalf("timeline grew to %d", len(s.Entries))
	}
	if s.Seq() != maxEntries+10 {
		t.Errorf("sequence %d, want %d", s.Seq(), maxEntries+10)
	}
	if e, ok := s.At(s.Seq() - 1); !ok || e.Step != maxEntries+10 {
		t.Errorf("newest entry %+v", e)
	}
	if _, ok := s.At(0); ok {
		t.Error("a trimmed entry is still reachable")
	}
}

// Malformed events must be ignored rather than bring the screen down.
func TestOddEventsAreHarmless(t *testing.T) {
	names := []string{"", "ping", "unknown", "message", "scene_turn", "step_completed", "token_stream", "token_done", "agent_moved",
		"travel_started", "agent_travelling", "movement_failed", "emotion_contagion", "opinion_tipping_point", "agent_error", "agent_spawned",
		"agent_left", "agent_helped", "vouch_for", "proposal_created", "proposal_accepted", "proposal_rejected", "counter_proposal", "proposal_expired", "connected"}
	for _, data := range []map[string]interface{}{nil, {}, {"step": "three", "data": 7, "agent_id": 4.0, "world_state": []interface{}{1.0}, "actions": "x", "agent_telemetry": "y"}} {
		s := cast(t)
		for _, n := range names {
			s.Apply(api.WSMessage{Event: n, Data: data})
		}
	}
}

func TestCleanKeepsTextAndDropsControls(t *testing.T) {
	if got := Clean("a\x1b[31mred\x1b[0m\tb\x07\x1b]0;title\x07 \nc "); got != "ared b \nc" {
		t.Errorf("%q", got)
	}
}

func TestReadable(t *testing.T) {
	for _, tc := range [][2]string{
		{"plain words", "plain words"},
		{`{"action": "She lifts`, "action: She lifts"},
		{`{"move_to": null, "speech": "Say \"go\"", "stress_level": 6, "thought": "no`, "speech: Say \"go\"\nthought: no"},
		{"```json\n{\"speech\": \"Hi\"}\n```", "speech: Hi"},
		{`{"speech": "cut \`, "speech: cut"},
		{`{"spee`, ""},
	} {
		if got := Readable(tc[0]); got != tc[1] {
			t.Errorf("Readable(%q) = %q, want %q", tc[0], got, tc[1])
		}
	}
}

// The engine announces a move before the turn that caused it, but the person
// spoke where they still were.
func TestATurnComesBeforeTheMoveItLedTo(t *testing.T) {
	s := cast(t)
	s.Apply(event(t, "agent_moved", `{"agent_id":"s1","to":"street","from":"shelter","step":1}`))
	s.Apply(event(t, "scene_turn", `{"agent_id":"s1","location":"shelter","step":1,"speech":"I will look outside."}`))
	s.Apply(event(t, "scene_turn", `{"agent_id":"s1","location":"shelter","step":1,"action":"opens the door"}`))
	if len(s.Entries) != 2 || s.Entries[0].Kind != KindTurn || s.Entries[1].Kind != KindMove || s.Entries[0].Action != "opens the door" {
		t.Errorf("%+v", s.Entries)
	}
}
