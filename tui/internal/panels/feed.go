package panels

import (
	"fmt"
	"strings"

	"github.com/charmbracelet/x/ansi"
	c "github.com/jasperan/emotion-engine/tui/internal/components"
	"github.com/jasperan/emotion-engine/tui/internal/live"
	"github.com/jasperan/emotion-engine/tui/internal/theme"
)

// Filter picks which entries the feed shows.
type Filter int

const (
	FilterAll Filter = iota
	FilterSpeech
	FilterNegotiations
	FilterMovement
	FilterCount // for cycling
)

func (f Filter) String() string {
	return [...]string{"All", "Speech", "Negotiations", "Movement"}[f]
}

// Shows reports whether an entry passes the filter.
func (f Filter) Shows(e live.Entry) bool {
	switch f {
	case FilterSpeech:
		return e.Speech != ""
	case FilterNegotiations:
		return e.Kind == live.KindNegotiation
	case FilterMovement:
		return e.Kind == live.KindMove
	}
	return true
}

// speechLines is how much of one speech the feed shows; the mind view has all.
const speechLines = 6

// entryLines draws one entry.
func entryLines(e live.Entry, w int, f Filter) []string {
	switch e.Kind {
	case live.KindWorld:
		return append([]string{warn.Render(c.Cut(e.Name, w))},
			c.Indented(c.Styled(c.WrapMax(e.Text, w-2, speechLines), soft), "  ")...)
	case live.KindTurn:
		first := name.Render(e.Name)
		if len(e.To) > 0 {
			first += muted.Render(" to ") + text.Render(strings.Join(e.To, ", "))
		}
		// Who speaks to whom matters most, then where, then the mood.
		where := place.Render(live.Words(e.Location))
		room := w - ansi.StringWidth(first)
		if ansi.StringWidth(where)+2 > room {
			where = ""
		}
		if n := ansi.StringWidth(e.Emotion) + 2; n > 2 && f == FilterAll && n+ansi.StringWidth(where)+2 <= room {
			first += muted.Render("  " + e.Emotion)
		}
		out := []string{c.Sides(first, where, w)}
		if e.Speech != "" {
			out = append(out, c.Indented(c.Styled(c.WrapMax("“"+e.Speech+"”", w-2, speechLines), text), "  ")...)
		}
		if e.Action != "" && f == FilterAll {
			out = append(out, c.Indented(c.Styled(c.WrapMax(e.Action, w-2, 3), soft), "  ")...)
		}
		return out
	}
	st := soft
	switch e.Kind {
	case live.KindError:
		st = bad
	case live.KindMove:
		st = place
	case live.KindHelp:
		st = good
	case live.KindNegotiation:
		st = warn
	}
	return c.Styled(c.WrapMax(e.Name+" "+e.Text, w, 4), st)
}

// Feed draws the timeline with its newest visible entry at the bottom. anchor is
// the sequence number one past that entry; a negative anchor follows the run.
func Feed(s *live.State, f Filter, anchor, w, h int) string {
	iw, ih := c.BoxInner(w, h)
	end := s.Seq()
	if anchor >= 0 && anchor < end {
		end = anchor
	}

	// Walk back from the newest entry only as far as the space reaches, so the
	// cost of a frame does not grow with the length of the run.
	var blocks [][]string
	rows := 0
	step := -1
	heading := func() {
		if step >= 0 {
			blocks = append(blocks, []string{head.Render(fmt.Sprintf("Step %d", step))})
			rows++
		}
	}
	for seq := end - 1; seq >= s.First() && rows < ih; seq-- {
		e, _ := s.At(seq)
		if !f.Shows(e) {
			continue
		}
		if e.Step != step {
			heading()
			step = e.Step
		}
		b := entryLines(e, iw, f)
		blocks = append(blocks, b)
		rows += len(b)
	}
	heading()

	var lines []string
	for i := len(blocks) - 1; i >= 0; i-- {
		lines = append(lines, blocks[i]...)
	}
	if len(lines) > ih {
		lines = lines[len(lines)-ih:]
	}
	if len(lines) == 0 {
		lines = emptyFeed(s, f, iw)
	}

	title := head.Render("Feed")
	if f != FilterAll {
		title += muted.Render(" · " + f.String())
	}
	right := ""
	if newer := s.Seq() - end; newer > 0 {
		right = warn.Render(fmt.Sprintf("%d newer below", newer))
	}
	return c.Box(title, right, lines, w, h, theme.Dim)
}

// NotStarted stands in for the feed of a run that was created but never started.
func NotStarted(canStart bool, w, h int) string {
	iw, _ := c.BoxInner(w, h)
	lines := note("This run has not started yet.", iw)
	if canStart {
		lines = c.Styled(c.Wrap("This run has not started yet. Press Space to start it.", iw), text)
	}
	return c.Box(head.Render("Feed"), "", lines, w, h, theme.Dim)
}

// Step draws only what happened in the latest step, from the top. It also
// returns how far it can be scrolled.
func Step(s *live.State, scroll, w, h int) (view string, maxScroll int) {
	iw, ih := c.BoxInner(w, h)
	var lines []string
	for _, e := range s.Entries {
		if e.Step != s.Step {
			continue
		}
		lines = append(lines, entryLines(e, iw, FilterAll)...)
	}
	if len(lines) == 0 {
		lines = note("Nothing was said or done in this step.", iw)
	}
	over := max(len(lines)-ih, 0)
	from := min(max(scroll, 0), over)
	right := ""
	if over > 0 {
		right = muted.Render(fmt.Sprintf("j/k scroll %d%%", from*100/over))
	}
	return c.Box(head.Render(fmt.Sprintf("Step %d", s.Step)), right, lines[from:min(from+ih, len(lines))], w, h, theme.Dim), over
}

func emptyFeed(s *live.State, f Filter, w int) []string {
	switch {
	case f == FilterNegotiations:
		return note("No proposals in this run. People act by moving and speaking; press f to change the filter.", w)
	case f == FilterMovement:
		return note("Nobody has changed place yet. Press f to change the filter.", w)
	case len(s.Entries) > 0:
		return note("Nobody has said anything yet. Press f to change the filter.", w)
	case live.Finished(s.Status):
		return note("Nothing was recorded for this run.", w)
	}
	if n, why := Failing(s); n > 0 {
		return note(fmt.Sprintf("No turn yet: the last attempt failed for %d of %d. %s", n, len(s.Telemetry), live.Clean(why)), w)
	}
	return note("Waiting for the first turn. With a local model the first answer can take a few minutes while the model loads.", w)
}

// WorldHeight is the rows World needs at a width, limited to a third of h.
func WorldHeight(s *live.State, w, h int) int {
	return min(len(worldLines(s, w-4))+2, max(h/3, 4))
}

// World draws the hazard and how many people are where.
func World(s *live.State, w, h int) string {
	var sky []string
	for _, v := range []string{s.Weather, s.TimeOfDay} {
		if v != "" {
			sky = append(sky, live.Words(v))
		}
	}
	return c.Box(head.Render("World"), muted.Render(strings.Join(sky, ", ")), worldLines(s, w-4), w, h, theme.Dim)
}

func worldLines(s *live.State, iw int) []string {
	lines := []string{Hazard(s, max(min(iw-20, 30), 4))}
	var parts, empty []string
	for _, p := range s.Places {
		n := live.Words(p.Name)
		if !p.Occupied {
			empty = append(empty, n)
			continue
		}
		parts = append(parts, fmt.Sprintf("%s %d", n, len(p.People)))
	}
	if len(parts) > 0 {
		lines = append(lines, c.Styled(c.Wrap(strings.Join(parts, " · "), iw), text)...)
	}
	if len(empty) > 0 {
		lines = append(lines, note("empty: "+strings.Join(empty, ", "), iw)...)
	}
	return lines
}
