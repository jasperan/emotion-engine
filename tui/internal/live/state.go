// Package live turns what the backend reports about a run into one picture of
// it: who is where, how they are, what they said and did, and who dealt with
// whom.
//
// The live dashboard feeds it WebSocket events and the replay screen feeds it
// recorded steps. Both end up in the same State, so the two screens cannot
// disagree about what a step contained. Everything the panels show beyond the
// raw records (time spent together, who was addressed by name, who joined whom)
// is counted here from those records and never estimated.
package live

import (
	"fmt"
	"sort"
	"strings"
	"time"

	"github.com/jasperan/emotion-engine/tui/internal/api"
)

// maxEntries bounds the timeline so a long run cannot grow without limit.
const maxEntries = 4000

// Kind says what a timeline entry is about.
type Kind int

const (
	KindTurn        Kind = iota // a person acted, spoke or thought
	KindWorld                   // narration from the environment
	KindMove                    // somebody changed place, or failed to
	KindNegotiation             // a proposal or the answer to one
	KindHelp                    // one person physically helped another
	KindError                   // the engine reported a failure
	KindNotice                  // arrivals, departures, stress passed on
)

// Entry is one thing that happened, in the order it happened.
type Entry struct {
	Kind     Kind
	Step     int
	PersonID string
	Name     string
	Location string

	Action  string
	Speech  string
	Thought string
	Emotion string

	Text string   // everything that is not a turn
	To   []string // names of the people addressed by name or directly

	key string
}

// Person is one human participant as of the latest step.
type Person struct {
	ID         string
	Name       string // as the engine reports it
	Display    string // Name without the "#n" suffix when that is unambiguous
	Short      string // Display without title and nickname, for narrow columns
	Occupation string
	Backstory  string
	Age        int
	Traits     []Trait

	Known      bool // health and stress have been reported
	Health     int  // 0-10
	Stress     int  // 1-10
	HealthDiff int  // change during the latest step
	StressDiff int
	Location   string
	Emotion    string
	Inventory  []string

	Goal     string
	PlanStep string
	Progress string
	Deadline int

	LastThought string
	Gone        bool // left the run

	// Live generation.
	Generating bool
	Stream     strings.Builder
	LatencyMs  int
	LastStep   int // last step this person took a turn in

	tokens []string // words that count as addressing this person
}

// Trait is a persona score on the 1-10 scale.
type Trait struct {
	Name  string
	Value int
}

// Place is a location and what the scenario says about it.
type Place struct {
	Name     string
	AtRisk   bool
	Nearby   []string
	People   []string // display names
	Occupied bool
}

// Travel is a move that takes more than one step.
type Travel struct {
	Name     string
	To       string
	Progress float64 // 0-1
}

// Pair is an unordered pair of person ids.
type Pair struct{ A, B string }

func pairOf(a, b string) Pair {
	if a > b {
		a, b = b, a
	}
	return Pair{a, b}
}

// Contagion is one transfer of stress between two people.
type Contagion struct {
	Step          int
	From, To      string
	Before, After int
	Place         string
	Calmed        bool
}

// Influence is the engine's estimate of how far one person moved others.
type Influence struct {
	ID                string
	Exerted, Received float64
}

// Tipping is a point where a group's opinions converged or split.
type Tipping struct {
	Step          int
	Topic         string
	Type          string
	Before, After float64
}

// Telemetry is the engine's bookkeeping for one person.
type Telemetry struct {
	ID        string
	Name      string
	Status    string
	Turns     int
	AvgMs     float64
	Tokens    int
	Sent      int
	Received  int
	Failures  int
	LastError string
}

// Proposal is a negotiation and where it stands.
type Proposal struct {
	ID, From, To, Terms, Status string
	Step                        int
	Answers                     []string
}

// Bond is an explicit tie the engine reported (a vouch or an agreement).
type Bond struct {
	Step     int
	From, To string
	Label    string
}

// State is everything known about a run. The zero value is not usable; call New.
type State struct {
	Status   string
	Step     int
	MaxSteps int

	Hazard     float64 // 0-10
	HazardDiff float64
	Weather    string
	TimeOfDay  string

	People  []*Person
	Entries []Entry
	Places  []Place
	Travels []Travel

	Together     map[Pair]int      // steps two people ended in the same place
	StepsCounted int               // steps Together is counted over
	Addressed    map[[2]string]int // from -> to, by name or directly
	Joined       map[[2]string]int // from walked to where to already was
	Helped       map[[2]string]int // from physically helped to
	// LoadedAt is the step the records reached when the run was opened. What the
	// engine only sends live is unknown up to there.
	LoadedAt      int
	Contagions    []Contagion
	Influences    []Influence
	InfluenceEdge map[[2]string]float64
	Tippings      []Tipping
	Telemetry     []Telemetry
	Changes       []string // what differed between the last two steps
	Proposals     []Proposal
	Bonds         []Bond

	// LoadedInEngine is false when the backend says it holds no live engine for
	// this run, which makes pause and resume no-ops.
	LoadedInEngine bool

	names   map[string]string // every agent id, including the environment
	roles   map[string]string
	index   map[string]*Person
	keys    map[string]int // entry key -> absolute position
	dropped int            // entries trimmed from the front
	applied map[int]bool
	places  map[string]*Place
}

// New returns an empty state.
func New() *State {
	return &State{
		LoadedInEngine: true,
		Together:       map[Pair]int{},
		Addressed:      map[[2]string]int{},
		Joined:         map[[2]string]int{},
		Helped:         map[[2]string]int{},
		InfluenceEdge:  map[[2]string]float64{},
		names:          map[string]string{},
		roles:          map[string]string{},
		index:          map[string]*Person{},
		keys:           map[string]int{},
		applied:        map[int]bool{},
		places:         map[string]*Place{},
	}
}

// Person returns the person with the given id, or nil.
func (s *State) Person(id string) *Person { return s.index[id] }

// Seq is the absolute position one past the newest entry. It keeps counting
// when old entries are trimmed, so a reader can hold its place.
func (s *State) Seq() int { return s.dropped + len(s.Entries) }

// First is the absolute position of the oldest entry still held.
func (s *State) First() int { return s.dropped }

// At returns the entry at an absolute position.
func (s *State) At(seq int) (Entry, bool) {
	i := seq - s.dropped
	if i < 0 || i >= len(s.Entries) {
		return Entry{}, false
	}
	return s.Entries[i], true
}

// NameOf resolves an agent id to the name shown on screen.
func (s *State) NameOf(id string) string {
	if p := s.index[id]; p != nil {
		return p.Display
	}
	if n := s.names[id]; n != "" {
		return n
	}
	if len(id) > 8 {
		return id[:8]
	}
	return id
}

// Load builds the picture of a run from its records: the cast, every recorded
// step in order, and what was said in each. A step that is still running has
// messages but no record yet; those are kept too.
func (s *State) Load(run *api.RunResponse, agents []api.AgentStatus, steps []api.StepResponse, messages []api.MessageResponse) {
	s.SetAgents(agents)
	if len(steps) == 0 {
		s.readWorld(run.WorldState)
	}
	next := 0
	for _, st := range steps {
		from := next
		for next < len(messages) && messages[next].StepIndex <= st.StepIndex {
			next++
		}
		s.Record(st, messages[from:next])
	}
	for _, m := range messages[next:] {
		s.recorded(m)
	}
	s.Status, s.MaxSteps = run.Status, run.MaxSteps
	if run.CurrentStep > s.Step {
		s.Step = run.CurrentStep
	}
	s.LoadedAt = s.Step
}

// Record folds in one recorded step and what was said in it.
func (s *State) Record(st api.StepResponse, messages []api.MessageResponse) {
	for _, m := range messages {
		s.recorded(m)
	}
	s.ApplyStep(st.StepIndex, st.StateSnapshot, st.Actions)
	if sd, ok := st.StepMetrics["social_dynamics"].(map[string]interface{}); ok {
		s.ReadInfluence(sd)
	}
}

func (s *State) recorded(m api.MessageResponse) {
	from := ""
	if m.FromAgentID != nil {
		from = *m.FromAgentID
	}
	s.Message(m.StepIndex, from, "", m.ToTarget, m.Content)
}

// SetAgents registers the cast. It is safe to call again when people join.
//
// Vitals start from the persona: that is the state before step 1, which is what
// the first step has to be compared with.
func (s *State) SetAgents(agents []api.AgentStatus) {
	for _, a := range agents {
		s.names[a.ID] = Clean(a.Name)
		s.roles[a.ID] = a.Role
		if a.Role != "" && a.Role != "human" {
			continue
		}
		p := s.index[a.ID]
		if p == nil {
			p = &Person{ID: a.ID, Name: Clean(a.Name)}
			s.index[a.ID] = p
			s.People = append(s.People, p)
			readVitals(p, a.DynamicState)
			readVitals(p, a.Persona)
		}
		p.Occupation = Clean(str(a.Persona, "occupation"))
		p.Backstory = Clean(str(a.Persona, "backstory"))
		p.Age = int(num(a.Persona, "age"))
		p.Traits = p.Traits[:0]
		for _, t := range [...][2]string{
			{"Openness", "openness"}, {"Conscientiousness", "conscientiousness"},
			{"Extraversion", "extraversion"}, {"Agreeableness", "agreeableness"},
			{"Neuroticism", "neuroticism"}, {"Risk tolerance", "risk_tolerance"},
			{"Empathy", "empathy_level"}, {"Leadership", "leadership"},
		} {
			if v, ok := a.Persona[t[1]].(float64); ok {
				p.Traits = append(p.Traits, Trait{t[0], int(v)})
			}
		}
		if plan := a.CurrentPlan; plan != nil {
			p.Goal, p.PlanStep, p.Progress = Clean(plan.Goal), Clean(plan.CurrentStep), plan.StepProgress
			if plan.DeadlineStep != nil {
				p.Deadline = *plan.DeadlineStep
			}
		}
		if a.LastReasoning != "" && p.LastThought == "" {
			p.LastThought = Clean(a.LastReasoning)
		}
	}
	s.nameEveryone()
	s.seatPeople()
}

func readVitals(p *Person, m map[string]interface{}) {
	if v, ok := m["health"].(float64); ok {
		p.Health, p.Known = int(v), true
	}
	if v, ok := m["stress_level"].(float64); ok {
		p.Stress, p.Known = int(v), true
	}
	if v := str(m, "location"); v != "" && v != "unknown" {
		p.Location = Clean(v)
	}
	if inv, ok := m["inventory"].([]interface{}); ok {
		p.Inventory = p.Inventory[:0]
		for _, it := range inv {
			p.Inventory = append(p.Inventory, Clean(fmt.Sprint(it)))
		}
	}
}

// ApplyStep folds one finished step into the state. Steps already seen are
// ignored, so a recorded step and the live event for it can both arrive.
func (s *State) ApplyStep(step int, world map[string]interface{}, actions []map[string]interface{}) {
	if step <= 0 || s.applied[step] {
		return
	}
	s.applied[step] = true
	if step > s.Step {
		s.Step = step
	}

	before := map[string]Person{}
	for _, p := range s.People {
		before[p.ID] = Person{Known: p.Known, Health: p.Health, Stress: p.Stress, Location: p.Location, Inventory: append([]string(nil), p.Inventory...)}
	}
	hazard := s.Hazard

	for _, a := range actions {
		if str(a, "action_type") == "help" {
			for _, p := range s.People {
				if p.Name == Clean(str(a, "target")) {
					s.help(step, str(a, "agent_id"), p.ID)
				}
			}
			continue
		}
		params, _ := a["parameters"].(map[string]interface{})
		if str(a, "action_type") != "cinematic" || params == nil {
			continue
		}
		s.turn(step, str(a, "agent_id"), str(a, "agent_name"), str(params, "location"),
			str(params, "action"), str(params, "speech"), str(params, "thought"), str(params, "emotion"))
	}

	s.readWorld(world)
	if len(s.applied) == 1 {
		hazard = s.Hazard // nothing earlier to compare with
	}
	s.HazardDiff = s.Hazard - hazard

	s.Changes = nil
	if s.HazardDiff != 0 {
		s.Changes = append(s.Changes, fmt.Sprintf("Hazard %s -> %s", Num(hazard), Num(s.Hazard)))
	}
	for _, p := range s.People {
		old := before[p.ID]
		p.HealthDiff, p.StressDiff = 0, 0
		if !old.Known || !p.Known {
			continue
		}
		p.HealthDiff, p.StressDiff = p.Health-old.Health, p.Stress-old.Stress
		if p.HealthDiff != 0 {
			s.Changes = append(s.Changes, fmt.Sprintf("%s health %d -> %d", p.Display, old.Health, p.Health))
		}
		if p.StressDiff != 0 {
			s.Changes = append(s.Changes, fmt.Sprintf("%s stress %d -> %d", p.Display, old.Stress, p.Stress))
		}
		if old.Location != "" && old.Location != p.Location {
			s.move(step, p, old.Location, p.Location, before)
		}
		for _, it := range missing(p.Inventory, old.Inventory) {
			s.Changes = append(s.Changes, fmt.Sprintf("%s picked up %s", p.Display, Words(it)))
		}
		for _, it := range missing(old.Inventory, p.Inventory) {
			s.Changes = append(s.Changes, fmt.Sprintf("%s no longer has %s", p.Display, Words(it)))
		}
	}
	for _, e := range s.Entries {
		if (e.Kind == KindMove || e.Kind == KindHelp) && e.Step == step {
			s.Changes = append(s.Changes, e.Name+" "+e.Text)
		}
	}

	s.StepsCounted++
	for i, a := range s.People {
		for _, b := range s.People[i+1:] {
			if a.Location != "" && a.Location == b.Location && !a.Gone && !b.Gone {
				s.Together[pairOf(a.ID, b.ID)]++
			}
		}
	}
}

// missing returns the items of a that are not in b.
func missing(a, b []string) []string {
	var out []string
	for _, x := range a {
		found := false
		for _, y := range b {
			if x == y {
				found = true
				break
			}
		}
		if !found {
			out = append(out, x)
		}
	}
	return out
}

// move records that p walked from one place to another. who holds everybody's
// state before the move, which decides whom p joined.
func (s *State) move(step int, p *Person, from, to string, who map[string]Person) {
	key := fmt.Sprintf("m|%d|%s|%s", step, p.ID, to)
	if _, seen := s.keys[key]; seen {
		return
	}
	s.add(Entry{Kind: KindMove, Step: step, PersonID: p.ID, Name: p.Display, Location: to,
		Text: fmt.Sprintf("moved from %s to %s", Words(from), Words(to)), key: key})
	for id, o := range who {
		if id != p.ID && o.Location == to {
			s.Joined[[2]string{p.ID, id}]++
		}
	}
}

// help records that one person helped another; each can only help one person in
// a step.
func (s *State) help(step int, from, to string) {
	helper, helped := s.index[from], s.index[to]
	key := fmt.Sprintf("h|%d|%s", step, from)
	if _, seen := s.keys[key]; seen || helper == nil || helped == nil {
		return
	}
	s.add(Entry{Kind: KindHelp, Step: step, PersonID: from, Name: helper.Display, Location: helper.Location,
		Text: "helped " + helped.Display, key: key})
	s.Helped[[2]string{from, to}]++
}

// Message records something said that arrived outside a turn record. Recorded
// messages carry no name, so the id decides who spoke.
func (s *State) Message(step int, from, name, target, content string) {
	content = Clean(content)
	if content == "" {
		return
	}
	if from == "" || (s.roles[from] != "" && s.roles[from] != "human") {
		if n := s.names[from]; n != "" {
			name = n
		}
		if name == "" {
			name = "World"
		}
		s.add(Entry{Kind: KindWorld, Step: step, PersonID: from, Name: Clean(name), Text: content,
			key: fmt.Sprintf("w|%d|%s|%s", step, from, content)})
		return
	}
	s.turn(step, from, name, "", "", content, "", "")
	if _, ok := s.index[target]; ok {
		s.address(step, from, target)
	}
}

// turn adds a person's turn, or completes one already on the timeline. The
// backend reports the same turn up to three times (the message, the scene turn
// and the step record), each with different fields filled in.
func (s *State) turn(step int, id, name, location, action, speech, thought, emotion string) {
	action, speech, thought, emotion = Clean(action), Clean(speech), Clean(thought), Clean(emotion)
	location = Clean(location)
	reported := location != ""
	p := s.index[id]
	if p != nil {
		name = p.Display
		p.LastStep = step
		if location == "" {
			location = p.Location
		}
		if emotion != "" {
			p.Emotion = emotion
		}
		if thought != "" {
			p.LastThought = thought
		}
	}
	key := fmt.Sprintf("t|%d|%s", step, id)
	pos, seen := s.keys[key]
	if seen && pos >= s.dropped {
		e := &s.Entries[pos-s.dropped]
		if speech != "" && e.Speech != "" && e.Speech != speech {
			// A second utterance in the same step is its own entry.
			second := key + "|" + speech
			if _, dup := s.keys[second]; !dup {
				s.add(Entry{Kind: KindTurn, Step: step, PersonID: id, Name: name, Location: location, Speech: speech, key: second})
				s.hear(step, id, speech, second)
			}
			speech = ""
		}
		fill(&e.Action, action)
		fill(&e.Thought, thought)
		fill(&e.Emotion, emotion)
		if reported {
			e.Location = location
		}
		if e.Speech == "" && speech != "" {
			e.Speech = speech
			s.hear(step, id, speech, key)
		}
		return
	}
	if seen || (action == "" && speech == "" && thought == "") {
		return
	}
	s.add(Entry{Kind: KindTurn, Step: step, PersonID: id, Name: name, Location: location,
		Action: action, Speech: speech, Thought: thought, Emotion: emotion, key: key})
	s.beforeMove()
	if speech != "" {
		s.hear(step, id, speech, key)
	}
}

// beforeMove puts a turn that was just added ahead of the move it led to. The
// engine reports the move first, although the words were spoken where the person
// still was.
func (s *State) beforeMove() {
	n := len(s.Entries)
	if n < 2 {
		return
	}
	mv, turn := s.Entries[n-2], s.Entries[n-1]
	if mv.Kind != KindMove || mv.PersonID != turn.PersonID || mv.Step != turn.Step {
		return
	}
	s.Entries[n-2], s.Entries[n-1] = turn, mv
	s.keys[turn.key], s.keys[mv.key] = s.Seq()-2, s.Seq()-1
}

func fill(dst *string, v string) {
	if *dst == "" {
		*dst = v
	}
}

// hear finds who a speech was addressed to by name.
func (s *State) hear(step int, from, speech, key string) {
	speaker := s.index[from]
	if speaker == nil {
		return
	}
	said := wordSet(speech)
	for _, p := range s.People {
		if p.ID == from || !p.namedIn(said) {
			continue
		}
		if s.ambiguous(p, speaker, said) {
			continue
		}
		s.addressKey(key, from, p.ID)
	}
}

// ambiguous reports that the words used fit several people and that p is not
// the only one of them within earshot.
func (s *State) ambiguous(p, speaker *Person, said map[string]bool) bool {
	near, others := p.Location == speaker.Location, false
	for _, q := range s.People {
		if q.ID == p.ID || q.ID == speaker.ID || !q.namedIn(said) || !p.sharesName(q, said) {
			continue
		}
		others = true
		if q.Location == speaker.Location {
			return true
		}
	}
	return others && !near
}

func (s *State) address(step int, from, to string) {
	s.addressKey(fmt.Sprintf("t|%d|%s", step, from), from, to)
}

func (s *State) addressKey(key, from, to string) {
	name := s.NameOf(to)
	if pos, ok := s.keys[key]; ok && pos >= s.dropped {
		e := &s.Entries[pos-s.dropped]
		for _, n := range e.To {
			if n == name {
				return
			}
		}
		e.To = append(e.To, name)
	}
	s.Addressed[[2]string{from, to}]++
}

func (s *State) add(e Entry) {
	if e.key != "" {
		if _, dup := s.keys[e.key]; dup {
			return
		}
		s.keys[e.key] = s.Seq()
	}
	s.Entries = append(s.Entries, e)
	if len(s.Entries) > maxEntries {
		// Trim in blocks so the copy is rare.
		cut := maxEntries / 4
		s.Entries = append([]Entry(nil), s.Entries[cut:]...)
		s.dropped += cut
	}
}

// readWorld takes places, hazard and vitals from a world snapshot.
func (s *State) readWorld(ws map[string]interface{}) {
	if ws == nil {
		return
	}
	if v, ok := ws["hazard_level"].(float64); ok {
		s.Hazard = v
	}
	s.Weather = Clean(str(ws, "weather"))
	s.TimeOfDay = Clean(str(ws, "time_of_day"))

	if locs, ok := ws["locations"].(map[string]interface{}); ok {
		for name, raw := range locs {
			name = Clean(name)
			pl := s.places[name]
			if pl == nil {
				pl = &Place{Name: name}
				s.places[name] = pl
			}
			info, _ := raw.(map[string]interface{})
			pl.AtRisk, _ = info["hazard_affected"].(bool)
			pl.Nearby = pl.Nearby[:0]
			near, _ := info["nearby"].([]interface{})
			for _, n := range near {
				pl.Nearby = append(pl.Nearby, Clean(fmt.Sprint(n)))
			}
			sort.Strings(pl.Nearby)
		}
	}

	if agents, ok := ws["agents"].(map[string]interface{}); ok {
		for id, raw := range agents {
			info, _ := raw.(map[string]interface{})
			p := s.index[id]
			if p == nil {
				if str(info, "role") != "human" || len(s.index) == 0 {
					continue // the environment, or no cast loaded yet
				}
				p = &Person{ID: id, Name: Clean(str(info, "name"))}
				s.index[id] = p
				s.names[id], s.roles[id] = p.Name, "human"
				s.People = append(s.People, p)
				s.nameEveryone()
			}
			readVitals(p, info)
		}
	}

	if plans, ok := ws["agent_plans"].(map[string]interface{}); ok {
		for id, raw := range plans {
			plan, _ := raw.(map[string]interface{})
			if p := s.index[id]; p != nil && plan != nil {
				p.Goal, p.PlanStep = Clean(str(plan, "goal")), Clean(str(plan, "current_step"))
				p.Progress = str(plan, "step_progress")
			}
		}
	}
	s.seatPeople()
}

// seatPeople rebuilds the list of places with who is in each.
func (s *State) seatPeople() {
	for _, pl := range s.places {
		pl.People = nil
	}
	for _, p := range s.People {
		if p.Location == "" || p.Gone {
			continue
		}
		pl := s.places[p.Location]
		if pl == nil {
			pl = &Place{Name: p.Location}
			s.places[p.Location] = pl
		}
		pl.People = append(pl.People, p.Display)
	}
	s.Places = s.Places[:0]
	for _, pl := range s.places {
		pl.Occupied = len(pl.People) > 0
		s.Places = append(s.Places, *pl)
	}
	sort.Slice(s.Places, func(i, j int) bool { return s.Places[i].Name < s.Places[j].Name })
}

// Apply folds one WebSocket event into the state. It reports whether the cast
// changed, in which case the caller should fetch the agents again.
func (s *State) Apply(evt api.WSMessage) (castChanged bool) {
	d := evt.Data
	step := int(num(d, "step"))

	switch evt.Event {
	case "connected", "status":
		st := str(d, "status")
		s.LoadedInEngine = st != "not_found"
		// The engine reports its own state names; only the ones that map onto a
		// run status are taken, the run record supplies the rest.
		if st == "running" || st == "paused" {
			s.Status = st
		}
		if v := int(num(d, "current_step")); v > s.Step {
			s.Step = v
		}

	case "run_started", "resumed":
		s.Status, s.LoadedInEngine = "running", true
	case "run_paused":
		s.Status = "paused"
	case "run_stopped":
		s.Status = "cancelled"
		s.stopStreams()
	case "run_completed":
		s.Status = "completed"
		s.stopStreams()

	case "token_stream":
		if p := s.index[str(d, "agent_id")]; p != nil {
			if !p.Generating {
				p.Stream.Reset()
				p.Generating = true
			}
			p.Stream.WriteString(str(d, "tokens"))
		}
	case "token_done":
		if p := s.index[str(d, "agent_id")]; p != nil {
			p.Generating = false
			p.LatencyMs = int(num(d, "latency_ms"))
		}

	case "message":
		// The payload is an envelope: {"type", "data": {...}, "timestamp"}.
		m, ok := d["data"].(map[string]interface{})
		if !ok {
			return false
		}
		s.Message(int(num(m, "step_index")), str(m, "from_agent"), str(m, "from_agent_name"), str(m, "to_target"), str(m, "content"))

	case "scene_turn":
		s.turn(step, str(d, "agent_id"), str(d, "agent_name"), str(d, "location"),
			str(d, "action"), str(d, "speech"), str(d, "thought"), str(d, "emotion"))

	case "step_completed":
		actions, _ := d["actions"].([]interface{})
		list := make([]map[string]interface{}, 0, len(actions))
		for _, a := range actions {
			if m, ok := a.(map[string]interface{}); ok {
				list = append(list, m)
			}
		}
		world, _ := d["world_state"].(map[string]interface{})
		s.ApplyStep(step, world, list)
		s.readTelemetry(d["agent_telemetry"])
		if c, ok := d["emotion_contagion"].(map[string]interface{}); ok {
			events, _ := c["recent_events"].([]interface{})
			for _, e := range events {
				if m, ok := e.(map[string]interface{}); ok {
					s.contagion(m)
				}
			}
		}
		if sd, ok := d["social_dynamics"].(map[string]interface{}); ok {
			s.ReadInfluence(sd)
		}

	case "agent_moved":
		p := s.index[str(d, "agent_id")]
		if p == nil {
			return false
		}
		who := map[string]Person{}
		for _, q := range s.People {
			who[q.ID] = Person{Location: q.Location}
		}
		s.move(step, p, Clean(str(d, "from")), Clean(str(d, "to")), who)
		p.Location = Clean(str(d, "to"))
		s.dropTravel(p.Display)
		s.seatPeople()
	case "travel_started", "agent_travelling":
		p := s.index[str(d, "agent_id")]
		if p == nil {
			return false
		}
		to := Clean(str(d, "to"))
		if to == "" {
			to = Clean(str(d, "target"))
		}
		// The engine counts steps walked, not a fraction.
		progress := num(d, "progress")
		if dist := num(d, "distance"); dist > 0 {
			progress /= dist
		}
		s.setTravel(p.Display, to, progress)
		if evt.Event == "travel_started" {
			s.add(Entry{Kind: KindMove, Step: step, PersonID: p.ID, Name: p.Display, Location: p.Location,
				Text: fmt.Sprintf("set off from %s to %s", Words(Clean(str(d, "from"))), Words(to)),
				key:  fmt.Sprintf("s|%d|%s|%s", step, p.ID, to)})
		}
	case "movement_failed":
		if step == 0 {
			step = s.Step + 1 // the event carries no step; it belongs to the one running
		}
		id := str(d, "agent_id")
		s.add(Entry{Kind: KindMove, Step: step, PersonID: id, Name: s.NameOf(id), Location: Clean(str(d, "from")),
			Text: fmt.Sprintf("could not reach %s: %s", Words(Clean(str(d, "to"))), Clean(str(d, "reason"))),
			key:  fmt.Sprintf("f|%d|%s|%s", step, id, str(d, "to"))})

	case "agent_helped":
		s.help(step, str(d, "agent_id"), str(d, "target_id"))

	case "emotion_contagion":
		s.contagion(d)
	case "opinion_tipping_point":
		t := Tipping{Step: step, Topic: Clean(str(d, "topic")), Type: Clean(str(d, "type")), Before: num(d, "mean_before"), After: num(d, "mean_after")}
		for _, o := range s.Tippings {
			if o == t {
				return false
			}
		}
		s.Tippings = append(s.Tippings, t)

	case "agent_error":
		who := str(d, "agent_id")
		name := "Engine"
		if who != "" {
			name = s.NameOf(who)
		}
		msg := Clean(str(d, "error"))
		s.add(Entry{Kind: KindError, Step: step, PersonID: who, Name: name, Text: msg,
			key: fmt.Sprintf("e|%d|%s|%s", step, who, msg)})

	case "agent_spawned":
		s.add(Entry{Kind: KindNotice, Step: step, Name: Clean(str(d, "name")), Location: Clean(str(d, "location")),
			Text: "arrived at " + Words(Clean(str(d, "location"))), key: "a|" + str(d, "agent_id")})
		return true
	case "agent_left":
		id := str(d, "agent_id")
		if p := s.index[id]; p != nil {
			p.Gone = true
			s.seatPeople()
		}
		s.add(Entry{Kind: KindNotice, Step: step, Name: Clean(str(d, "name")), Text: "left the scene", key: "l|" + id})

	case "vouch_for":
		s.Bonds = append(s.Bonds, Bond{Step: step, From: s.NameOf(str(d, "voucher")), To: s.NameOf(str(d, "subject")), Label: "vouched for"})

	case "proposal_created", "proposal_accepted", "proposal_rejected", "counter_proposal", "proposal_expired":
		s.proposal(evt.Event, step, d)
	}
	return false
}

func (s *State) stopStreams() {
	for _, p := range s.People {
		p.Generating = false
	}
}

func (s *State) contagion(m map[string]interface{}) {
	c := Contagion{
		Step: int(num(m, "step")), From: s.NameOf(str(m, "source_id")), To: s.NameOf(str(m, "target_id")),
		Before: int(num(m, "target_stress_before")), After: int(num(m, "target_stress_after")),
		Place: Clean(str(m, "location")), Calmed: str(m, "mechanism") == "calm_anchor",
	}
	for i := len(s.Contagions) - 1; i >= 0; i-- {
		if s.Contagions[i] == c {
			return
		}
	}
	s.Contagions = append(s.Contagions, c)
	if len(s.Contagions) > 200 {
		s.Contagions = append([]Contagion(nil), s.Contagions[100:]...)
	}
}

// ReadInfluence takes the engine's influence summary, which both the step event
// and the recorded step metrics carry.
func (s *State) ReadInfluence(sd map[string]interface{}) {
	inf, ok := sd["influence_data"].(map[string]interface{})
	if !ok {
		return
	}
	nodes, _ := inf["nodes"].([]interface{})
	s.Influences = s.Influences[:0]
	for _, n := range nodes {
		m, _ := n.(map[string]interface{})
		id := str(m, "id")
		if s.index[id] == nil {
			continue
		}
		s.Influences = append(s.Influences, Influence{ID: id, Exerted: num(m, "influence_exerted"), Received: num(m, "influence_received")})
	}
	sort.SliceStable(s.Influences, func(i, j int) bool {
		a, b := s.Influences[i], s.Influences[j]
		if a.Exerted != b.Exerted {
			return a.Exerted > b.Exerted
		}
		return a.ID < b.ID
	})
	edges, _ := inf["edges"].([]interface{})
	clear(s.InfluenceEdge)
	for _, e := range edges {
		m, _ := e.(map[string]interface{})
		// One edge per topic; the matrix shows the sum over topics.
		s.InfluenceEdge[[2]string{str(m, "source"), str(m, "target")}] += num(m, "weight")
	}
}

func (s *State) readTelemetry(raw interface{}) {
	all, ok := raw.(map[string]interface{})
	if !ok {
		return
	}
	s.Telemetry = s.Telemetry[:0]
	for id, r := range all {
		m, _ := r.(map[string]interface{})
		s.Telemetry = append(s.Telemetry, Telemetry{
			ID: id, Name: s.NameOf(id), Status: str(m, "status"),
			Turns: int(num(m, "tick_count")), AvgMs: num(m, "avg_tick_duration_ms"),
			Tokens: int(num(m, "llm_tokens_used")), Sent: int(num(m, "messages_sent")),
			Received: int(num(m, "messages_received")), Failures: int(num(m, "consecutive_failures")),
			LastError: Clean(str(m, "last_error")),
		})
	}
	order := map[string]int{}
	for i, p := range s.People {
		order[p.ID] = i + 1 // the environment sorts first
	}
	sort.Slice(s.Telemetry, func(i, j int) bool { return order[s.Telemetry[i].ID] < order[s.Telemetry[j].ID] })
}

func (s *State) proposal(event string, step int, d map[string]interface{}) {
	if event == "proposal_created" {
		m, _ := d["proposal"].(map[string]interface{})
		p := Proposal{ID: str(m, "id"), From: s.NameOf(str(d, "agent_id")), Status: "open", Step: step}
		for _, k := range []string{"terms", "description"} {
			if v, ok := m[k]; ok && p.Terms == "" {
				p.Terms = Clean(fmt.Sprint(v))
			}
		}
		if t := str(m, "target"); t != "" {
			p.To = s.NameOf(t)
		}
		s.Proposals = append(s.Proposals, p)
		s.add(Entry{Kind: KindNegotiation, Step: step, PersonID: str(d, "agent_id"), Name: p.From,
			Text: "proposed: " + p.Terms, key: "p|" + p.ID})
		return
	}
	for i := range s.Proposals {
		p := &s.Proposals[i]
		if p.ID != str(d, "proposal_id") {
			continue
		}
		who := s.NameOf(str(d, "agent_id"))
		switch event {
		case "proposal_accepted":
			p.Status = "accepted"
			if p.To != "" {
				s.Bonds = append(s.Bonds, Bond{Step: step, From: p.From, To: p.To, Label: "reached an agreement with"})
			}
		case "proposal_expired":
			p.Status = "expired"
		case "proposal_rejected":
			p.Status = "rejected"
			p.Answers = append(p.Answers, who+" rejected it")
		case "counter_proposal":
			p.Status = "countered"
			p.Answers = append(p.Answers, who+" countered")
		}
	}
}

func (s *State) dropTravel(name string) {
	for i, t := range s.Travels {
		if t.Name == name {
			s.Travels = append(s.Travels[:i], s.Travels[i+1:]...)
			return
		}
	}
}

func (s *State) setTravel(name, to string, progress float64) {
	for i := range s.Travels {
		if s.Travels[i].Name == name {
			s.Travels[i].To, s.Travels[i].Progress = to, progress
			return
		}
	}
	s.Travels = append(s.Travels, Travel{Name: name, To: to, Progress: progress})
}

// Finished reports whether a run status means nothing more will happen.
func Finished(status string) bool {
	switch status {
	case "completed", "failed", "cancelled":
		return true
	}
	return false
}

// Duration formats a millisecond count for people.
func Duration(ms float64) string {
	switch d := time.Duration(ms * float64(time.Millisecond)); {
	case d < time.Second:
		return fmt.Sprintf("%.0f ms", ms)
	case d < time.Minute:
		return fmt.Sprintf("%.1f s", d.Seconds())
	default:
		return fmt.Sprintf("%.1f min", d.Minutes())
	}
}

func str(m map[string]interface{}, key string) string {
	v, _ := m[key].(string)
	return v
}

func num(m map[string]interface{}, key string) float64 {
	v, _ := m[key].(float64)
	return v
}
