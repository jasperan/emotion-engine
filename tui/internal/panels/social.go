package panels

import (
	"fmt"
	"math"
	"sort"
	"strings"

	"github.com/charmbracelet/x/ansi"
	c "github.com/jasperan/emotion-engine/tui/internal/components"
	"github.com/jasperan/emotion-engine/tui/internal/live"
	"github.com/jasperan/emotion-engine/tui/internal/theme"
)

// Map lists the places, who is in each, and how they connect.
func Map(s *live.State, w, h int) string {
	iw, ih := c.BoxInner(w, h)
	title := head.Render("Map")
	if len(s.Places) == 0 {
		return c.Box(title, "", note("The backend has not reported any places yet.", iw), w, h, theme.Dim)
	}
	var lines, empty []string
	for _, p := range s.Places {
		if !p.Occupied {
			n := live.Words(p.Name)
			if p.AtRisk {
				n += " (at risk)"
			}
			empty = append(empty, n)
			continue
		}
		label := name.Render(live.Words(p.Name)) + muted.Render(fmt.Sprintf("  %d", len(p.People)))
		risk := ""
		if p.AtRisk {
			risk = bad.Render("at risk")
		}
		lines = append(lines, c.Sides(label, risk, iw))
		lines = append(lines, c.Indented(c.Styled(c.Wrap(strings.Join(p.People, ", "), iw-2), good), "  ")...)
		if len(p.Nearby) > 0 {
			near := make([]string, len(p.Nearby))
			for i, n := range p.Nearby {
				near[i] = live.Words(n)
			}
			lines = append(lines, c.Indented(note("leads to "+strings.Join(near, ", "), iw-2), "  ")...)
		}
	}
	if len(empty) > 0 {
		lines = append(lines, "")
		lines = append(lines, note("Empty: "+strings.Join(empty, ", "), iw)...)
	}
	if len(s.Travels) > 0 {
		lines = append(lines, "", head.Render("On the way"))
		for _, t := range s.Travels {
			lines = append(lines, c.Cut(fmt.Sprintf("%s %s %s", text.Render(t.Name),
				c.Meter(t.Progress, 1, 10, theme.Primary), place.Render(live.Words(t.To))), iw))
		}
	}

	lines = append(lines, "", head.Render("Latest moves"))
	room := max(ih-len(lines), 2)
	moves := 0
	for i := len(s.Entries) - 1; i >= 0 && moves < room; i-- {
		if e := s.Entries[i]; e.Kind == live.KindMove {
			lines = append(lines, c.Cut(muted.Render(fmt.Sprintf("step %-3d ", e.Step))+text.Render(e.Name)+" "+soft.Render(strings.TrimPrefix(e.Text, "moved from ")), iw))
			moves++
		}
	}
	if moves == 0 {
		lines = append(lines, muted.Render("nobody has changed place yet"))
	}
	return c.Box(title, "", lines, w, h, theme.Dim)
}

// contact is what one person has had to do with another.
type contact struct {
	other                    *live.Person
	together, said, heard, j int
	helped, helpedBy         int
}

// contacts ranks everybody p has dealt with, closest first.
func contacts(s *live.State, p *live.Person) []contact {
	var out []contact
	for _, q := range s.People {
		if q.ID == p.ID {
			continue
		}
		k := live.Pair{A: p.ID, B: q.ID}
		if k.A > k.B {
			k.A, k.B = k.B, k.A
		}
		r := contact{other: q, together: s.Together[k],
			said: s.Addressed[[2]string{p.ID, q.ID}], heard: s.Addressed[[2]string{q.ID, p.ID}],
			j: s.Joined[[2]string{p.ID, q.ID}], helped: s.Helped[[2]string{p.ID, q.ID}], helpedBy: s.Helped[[2]string{q.ID, p.ID}]}
		if r.together+r.said+r.heard+r.j+r.helped+r.helpedBy > 0 {
			out = append(out, r)
		}
	}
	sort.SliceStable(out, func(i, j int) bool {
		a, b := out[i], out[j]
		if x, y := a.said+a.heard+a.helped+a.helpedBy, b.said+b.heard+b.helped+b.helpedBy; x != y {
			return x > y
		}
		return a.together > b.together
	})
	return out
}

func contactLine(s *live.State, r contact, w int) string {
	if w < 44 {
		tally := fmt.Sprintf("%d/%d", r.together, s.StepsCounted)
		if n := r.said + r.heard; n > 0 {
			tally = fmt.Sprintf("talked %dx  ", n) + tally
		}
		return c.Sides(text.Render(called(r.other, max(w-len(tally)-1, 8))), soft.Render(tally), w)
	}
	nw := min(21, w/2)
	line := text.Render(c.Pad(called(r.other, nw), nw)) + " " +
		c.Meter(float64(r.together), float64(max(s.StepsCounted, 1)), 6, theme.Primary) +
		soft.Render(fmt.Sprintf(" %d/%d", r.together, s.StepsCounted))
	var more []string
	if r.helped > 0 {
		more = append(more, fmt.Sprintf("helped %dx", r.helped))
	}
	if r.helpedBy > 0 {
		more = append(more, fmt.Sprintf("helped by %dx", r.helpedBy))
	}
	if r.said > 0 {
		more = append(more, fmt.Sprintf("spoke %dx", r.said))
	}
	if r.heard > 0 {
		more = append(more, fmt.Sprintf("heard %dx", r.heard))
	}
	if r.j > 0 {
		more = append(more, fmt.Sprintf("joined %dx", r.j))
	}
	// Whole facts only: what does not fit is left out rather than cut mid-word.
	sep := "  "
	for _, m := range more {
		if ansi.StringWidth(line)+len(sep)+len(m) <= w {
			line += muted.Render(sep + m)
			sep = ", "
		}
	}
	return line
}

// Relationships shows who the selected person has dealt with, and the closest
// pairs of the whole run.
func Relationships(s *live.State, sel, w, h int) string {
	iw, ih := c.BoxInner(w, h)
	title := head.Render("Relationships")
	if len(s.People) == 0 || s.StepsCounted == 0 {
		return c.Box(title, "", note("Counted from who is in the same place and who calls whom by name. The first numbers appear when a step finishes.", iw), w, h, theme.Dim)
	}
	p := s.People[min(sel, len(s.People)-1)]
	lines := []string{name.Render(called(p, iw-17)) + muted.Render(" · steps together")}
	rel := contacts(s, p)
	room := max(ih-10, 3)
	for i, r := range rel {
		if i == room {
			lines = append(lines, muted.Render(fmt.Sprintf("and %d more", len(rel)-i)))
			break
		}
		lines = append(lines, contactLine(s, r, iw))
	}
	if len(rel) == 0 {
		lines = append(lines, muted.Render("nobody: alone in "+live.Words(p.Location)+" so far"))
	}

	type pair struct {
		a, b *live.Person
		n    int
	}
	var pairs []pair
	for k, n := range s.Together {
		if a, b := s.Person(k.A), s.Person(k.B); a != nil && b != nil {
			pairs = append(pairs, pair{a, b, n})
		}
	}
	sort.Slice(pairs, func(i, j int) bool {
		if pairs[i].n != pairs[j].n {
			return pairs[i].n > pairs[j].n
		}
		return pairs[i].a.Display+pairs[i].b.Display < pairs[j].a.Display+pairs[j].b.Display
	})
	if len(pairs) > 0 {
		lines = append(lines, "", head.Render("Most time together"))
		for i, q := range pairs {
			if i == 5 {
				break
			}
			half := (iw - 14) / 2
			lines = append(lines, c.Sides(text.Render(called(q.a, half))+muted.Render(" and ")+text.Render(called(q.b, half)), soft.Render(steps(q.n)), iw))
		}
	}
	var helps []string
	for i := len(s.Entries) - 1; i >= 0 && len(helps) < 5; i-- {
		if e := s.Entries[i]; e.Kind == live.KindHelp {
			helps = append(helps, c.Cut(muted.Render(fmt.Sprintf("step %-3d ", e.Step))+text.Render(e.Name)+" "+good.Render(e.Text), iw))
		}
	}
	if len(helps) > 0 {
		lines = append(lines, "", head.Render("Who helped whom"))
		lines = append(lines, helps...)
	}
	if len(s.Bonds) > 0 {
		lines = append(lines, "", head.Render("Stated ties"))
		for i := len(s.Bonds) - 1; i >= 0; i-- {
			b := s.Bonds[i]
			lines = append(lines, c.Cut(muted.Render(fmt.Sprintf("step %d ", b.Step))+text.Render(b.From)+soft.Render(" "+b.Label+" ")+text.Render(b.To), iw))
		}
	}
	if len(lines)+3 <= ih {
		lines = append(lines, "")
		lines = append(lines, note(fmt.Sprintf("Bars: steps in the same place, out of %d. Spoke and heard: speech that names the other. Joined: moved to where they were. Not a trust score. 1-9 picks another person.", s.StepsCounted), iw)...)
	}
	return c.Box(title, "", lines, w, h, theme.Dim)
}

// Negotiations shows proposals. Most runs have none, so it falls back to what
// people asked each other by name. It also returns how far it can be scrolled.
func Negotiations(s *live.State, scroll, w, h int) (view string, maxScroll int) {
	iw, ih := c.BoxInner(w, h)
	title := head.Render("Negotiations")
	var lines []string
	if len(s.Proposals) > 0 {
		for i := len(s.Proposals) - 1; i >= 0; i-- {
			p := s.Proposals[i]
			st := map[string]string{"accepted": good.Render("accepted"), "rejected": bad.Render("rejected"),
				"countered": warn.Render("countered"), "expired": muted.Render("expired")}[p.Status]
			if st == "" {
				st = warn.Render("open")
			}
			who := text.Render(p.From)
			if p.To != "" {
				who += muted.Render(" to ") + text.Render(p.To)
			}
			lines = append(lines, c.Sides(muted.Render(fmt.Sprintf("step %d ", p.Step))+who, st, iw))
			lines = append(lines, c.Indented(c.Styled(c.WrapMax(p.Terms, iw-2, 4), soft), "  ")...)
			for _, a := range p.Answers {
				lines = append(lines, "  "+c.Cut(muted.Render(a), iw-2))
			}
		}
	} else {
		lines = note("No proposals or votes in this run: people here act by moving and speaking. What they said to each other by name is listed instead.", iw)
		lines = append(lines, "", head.Render("Said to someone by name"))
		found := false
		for i := len(s.Entries) - 1; i >= 0; i-- {
			e := s.Entries[i]
			if len(e.To) == 0 {
				continue
			}
			found = true
			lines = append(lines, c.Cut(muted.Render(fmt.Sprintf("step %d ", e.Step))+text.Render(e.Name)+muted.Render(" to ")+text.Render(strings.Join(e.To, ", ")), iw))
			lines = append(lines, c.Indented(c.Styled(c.WrapMax("“"+e.Speech+"”", iw-2, 3), soft), "  ")...)
		}
		if !found {
			lines = append(lines, muted.Render("nobody has called anyone by name yet"))
		}
	}
	maxScroll = max(len(lines)-ih, 0)
	from := min(max(scroll, 0), maxScroll)
	right := ""
	if maxScroll > 0 {
		right = muted.Render(fmt.Sprintf("j/k scroll %d%%", from*100/maxScroll))
	}
	return c.Box(title, right, lines[from:min(from+ih, len(lines))], w, h, theme.Dim), maxScroll
}

// Social shows stress passing between people and the engine's influence
// estimate. recorded is set on replay, where stress transfers are not on file.
func Social(s *live.State, recorded bool, w, h int) string {
	iw, ih := c.BoxInner(w, h)
	lines := []string{head.Render("Stress passed on")}
	if len(s.Contagions) == 0 {
		why := "Nobody's stress has spread to someone nearby yet."
		if s.LoadedAt > 0 {
			why = fmt.Sprintf("No stress has spread since this view was opened at step %d. Earlier transfers are not on file.", s.LoadedAt)
		}
		if recorded {
			why = "The run record does not keep stress transfers; they are only shown while a run is live."
		}
		lines = append(lines, note(why, iw)...)
	}
	room := max((ih-6)/2, 3)
	for i, n := len(s.Contagions)-1, 0; i >= 0 && n < room; i, n = i-1, n+1 {
		k := s.Contagions[i]
		st := bad
		if k.Calmed {
			st = good
		}
		half := (iw - 21) / 2
		lines = append(lines, c.Sides(muted.Render(fmt.Sprintf("step %-3d ", k.Step))+text.Render(fitted(s, k.From, half))+muted.Render(" to ")+text.Render(fitted(s, k.To, half)),
			st.Render(fmt.Sprintf("%d -> %d", k.Before, k.After)), iw))
	}

	lines = append(lines, "", head.Render("Influence on others"))
	top := 0.0
	for _, n := range s.Influences {
		top = math.Max(top, n.Exerted)
	}
	if top == 0 {
		lines = append(lines, muted.Render("no influence measured yet"))
	} else {
		room = max(ih-len(lines)-3, 3)
		for i, n := range s.Influences {
			if n.Exerted == 0 || i >= room {
				break
			}
			lines = append(lines, c.Sides(text.Render(s.NameOf(n.ID)), c.Meter(n.Exerted, top, 12, theme.Primary), iw))
		}
		lines = append(lines, note("Engine estimate from the tone of what was said; bars are relative to the strongest.", iw)...)
	}
	if len(s.Tippings) > 0 {
		lines = append(lines, "", head.Render("Opinion shifts"))
		for i := len(s.Tippings) - 1; i >= 0 && i >= len(s.Tippings)-3; i-- {
			t := s.Tippings[i]
			verb := "converged"
			if t.Type == "divergence" {
				verb = "split"
			}
			lines = append(lines, c.Cut(muted.Render(fmt.Sprintf("step %-3d ", t.Step))+text.Render("views on "+t.Topic+" "+verb), iw))
		}
	}
	return c.Box(head.Render("Social"), "", lines, w, h, theme.Dim)
}

// NetworkMode picks what the matrix counts.
type NetworkMode int

const (
	NetworkTogether NetworkMode = iota
	NetworkInfluence
	NetworkModes // for cycling
)

func (m NetworkMode) String() string { return [...]string{"time together", "influence"}[m] }

// Network is a person-by-person matrix.
func Network(s *live.State, mode NetworkMode, w, h int) string {
	iw, _ := c.BoxInner(w, h)
	title := head.Render("Network") + muted.Render(" · "+mode.String())
	hint := muted.Render("n switches")
	n := len(s.People)
	empty := ""
	switch {
	case n == 0 || s.StepsCounted == 0:
		empty = "The matrix fills in when the first step finishes."
	case mode == NetworkInfluence && len(s.InfluenceEdge) == 0:
		empty = "The engine has not measured any influence between people yet."
	}
	if empty != "" {
		return c.Box(title, hint, note(empty, iw), w, h, theme.Dim)
	}

	const cell = 3
	nw := min(max(iw-4-n*cell, 8), 20)
	cols := min((iw-3-nw)/cell, n)
	lines := []string{}
	top := strings.Repeat(" ", nw+3)
	for j := 0; j < cols; j++ {
		top += muted.Render(fmt.Sprintf("%*d", cell, j+1))
	}
	lines = append(lines, top)

	peak := 0.0
	for _, v := range s.InfluenceEdge {
		peak = math.Max(peak, math.Abs(v))
	}
	for i, p := range s.People {
		row := muted.Render(fmt.Sprintf("%2d ", i+1)) + text.Render(c.Pad(called(p, nw), nw))
		for j := 0; j < cols; j++ {
			q := s.People[j]
			if i == j {
				row += muted.Render(strings.Repeat(" ", cell-1) + "-")
				continue
			}
			share, label := 0.0, ""
			if mode == NetworkTogether {
				k := live.Pair{A: p.ID, B: q.ID}
				if k.A > k.B {
					k.A, k.B = k.B, k.A
				}
				v := s.Together[k]
				share = float64(v) / float64(s.StepsCounted)
				label = fmt.Sprint(v)
				if v > 99 {
					label = "99"
				}
			} else if v := s.InfluenceEdge[[2]string{p.ID, q.ID}]; v != 0 && peak > 0 {
				share = math.Abs(v) / peak
				label = fmt.Sprint(int(math.Ceil(share * 9)))
			}
			st := muted
			switch {
			case share == 0:
				label = "·"
			case share >= 0.66:
				st = good.Bold(true)
			case share >= 0.33:
				st = warn
			default:
				st = soft
			}
			row += st.Render(fmt.Sprintf("%*s", cell, label))
		}
		lines = append(lines, row)
	}
	if cols < n {
		lines = append(lines, muted.Render(fmt.Sprintf("columns %d-%d need a wider window", cols+1, n)))
	}
	caption := "Steps spent in the same place, out of " + fmt.Sprint(s.StepsCounted) + "."
	if mode == NetworkInfluence {
		caption = "How far the row moved the column's opinions, 1-9 relative to the strongest. Engine estimate."
	}
	lines = append(lines, "")
	lines = append(lines, note(caption, iw)...)
	return c.Box(title, hint, lines, w, h, theme.Dim)
}

// Telemetry shows how the engine is coping and what the last step changed.
func Telemetry(s *live.State, recorded bool, w, h int) string {
	want := len(s.Telemetry) + 3
	if recorded {
		return Changes(s, w, h)
	}
	topH := min(max(want, 5), h-5)
	iw, _ := c.BoxInner(w, topH)
	var lines []string
	if len(s.Telemetry) == 0 {
		lines = note("Sent by the engine at the end of each step while a run is live.", iw)
	} else {
		nw := max(iw-33, 8)
		lines = append(lines, muted.Render(c.Pad("", nw)+fmt.Sprintf("%6s%9s%8s%10s", "turns", "avg", "tokens", "sent/got")))
		for _, t := range s.Telemetry {
			st := text
			if t.Failures > 0 || (t.Status != "" && t.Status != "healthy") {
				st = bad
			}
			tok := fmt.Sprint(t.Tokens)
			if t.Tokens >= 10000 {
				tok = fmt.Sprintf("%.1fk", float64(t.Tokens)/1000)
			}
			who := t.Name
			if p := s.Person(t.ID); p != nil {
				who = called(p, nw)
			}
			lines = append(lines, c.Cut(st.Render(c.Pad(who, nw))+soft.Render(fmt.Sprintf("%6d%9s%8s%10s",
				t.Turns, live.Duration(t.AvgMs), tok, fmt.Sprintf("%d/%d", t.Sent, t.Received))), iw))
			if t.LastError != "" && t.Failures > 0 {
				lines = append(lines, c.Indented(c.Styled(c.WrapMax(t.LastError, iw-2, 2), bad), "  ")...)
			}
		}
	}
	return c.Box(head.Render("Telemetry"), "", lines, w, topH, theme.Dim) + "\n" + Changes(s, w, h-topH)
}

// Changes lists what the latest step changed.
func Changes(s *live.State, w, h int) string {
	iw, _ := c.BoxInner(w, h)
	var lines []string
	for _, l := range s.Changes {
		lines = append(lines, c.Styled(c.WrapMax(l, iw, 2), text)...)
	}
	if len(lines) == 0 {
		msg := "nothing changed"
		if s.StepsCounted == 0 {
			msg = "no step has finished yet"
		}
		lines = []string{muted.Render(msg)}
	}
	return c.Box(head.Render(fmt.Sprintf("Changed in step %d", s.Step)), "", lines, w, h, theme.Dim)
}

// Failing reports how many people the model has stopped answering for, with the
// latest reason, so a dead model is visible from every panel.
func Failing(s *live.State) (int, string) {
	n, why := 0, ""
	for _, t := range s.Telemetry {
		if t.Failures > 0 {
			n++
			if t.LastError != "" {
				why = t.LastError
			}
		}
	}
	return n, why
}
