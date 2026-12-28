package panels

import (
	"fmt"
	"strings"

	"charm.land/lipgloss/v2"
	c "github.com/jasperan/emotion-engine/tui/internal/components"
	"github.com/jasperan/emotion-engine/tui/internal/live"
	"github.com/jasperan/emotion-engine/tui/internal/theme"
)

// vitals is the health and stress reading, with bars when there is room.
func vitals(p *live.Person, w int) string {
	if !p.Known {
		return muted.Render("health and stress not reported")
	}
	if w < 32 {
		short := func(label string, d int, upIsGood bool, st string) string {
			out := soft.Render(label+" ") + st
			if ds := diff(d, upIsGood); ds != "" {
				out += " " + ds
			}
			return out
		}
		return short("health", p.HealthDiff, true, paint(healthColor(p.Health), fmt.Sprint(p.Health))) + "  " +
			short("stress", p.StressDiff, false, paint(stressColor(p.Stress), fmt.Sprint(p.Stress)))
	}
	bar := 0
	if w >= 50 {
		bar = 10
	}
	one := func(label string, v, d int, upIsGood bool, st lipgloss.Style, width int) string {
		out := soft.Render(label+" ") + st.Render(fmt.Sprintf("%d/10", v))
		if width > 0 {
			out += " " + c.Meter(float64(v), 10, width, st.GetForeground())
		}
		if ds := diff(d, upIsGood); ds != "" {
			out += " " + ds
		}
		return out
	}
	hp := lipgloss.NewStyle().Foreground(healthColor(p.Health))
	st := lipgloss.NewStyle().Foreground(stressColor(p.Stress))
	return one("health", p.Health, p.HealthDiff, true, hp, bar) + "  " + one("stress", p.Stress, p.StressDiff, false, st, bar)
}

// whereAndWho puts the place on the left and the job on the right. A job that
// does not fit is left out rather than cut mid-word.
func whereAndWho(p *live.Person, w int) string {
	where, who := whereabouts(p), about(p)
	if lipgloss.Width(where)+2+lipgloss.Width(who) > w {
		who = p.Occupation
		if lipgloss.Width(where)+2+lipgloss.Width(who) > w {
			who = ""
		}
	}
	return c.Sides(where, muted.Render(who), w)
}

func about(p *live.Person) string {
	var parts []string
	if p.Occupation != "" {
		parts = append(parts, p.Occupation)
	}
	if p.Age > 0 {
		parts = append(parts, fmt.Sprint(p.Age))
	}
	return strings.Join(parts, ", ")
}

func whereabouts(p *live.Person) string {
	switch {
	case p.Gone:
		return muted.Render("left the scene")
	case p.Location == "":
		return muted.Render("whereabouts unknown")
	}
	out := place.Render(live.Words(p.Location))
	if p.Emotion != "" {
		out += muted.Render(" · ") + soft.Render(p.Emotion)
	}
	return out
}

// latest is what a person is saying now, or last said and did.
func latest(s *live.State, p *live.Person, w, rows int) []string {
	if p.Generating {
		all := c.Wrap(live.Readable(p.Stream.String())+"▌", w)
		if len(all) > rows {
			all = all[len(all)-rows:] // follow the text as it is written
		}
		return c.Styled(all, soft)
	}
	for i := len(s.Entries) - 1; i >= 0; i-- {
		e := s.Entries[i]
		if e.PersonID != p.ID || (e.Kind != live.KindTurn && e.Kind != live.KindError) {
			continue
		}
		if e.Kind == live.KindError {
			return c.Styled(c.WrapMax(e.Text, w, rows), bad)
		}
		var out []string
		if e.Speech != "" {
			n := rows
			if e.Action != "" && rows > 1 {
				n = rows - 1
			}
			out = c.Styled(c.WrapMax("“"+e.Speech+"”", w, n), text)
		}
		if left := rows - len(out); e.Action != "" && left > 0 {
			out = append(out, c.Styled(c.WrapMax(e.Action, w, left), soft)...)
		}
		if left := rows - len(out); e.Thought != "" && left > 0 {
			out = append(out, c.Styled(c.WrapMax("thinks: "+e.Thought, w, left), thought)...)
		}
		return out
	}
	return []string{muted.Render("no turn yet")}
}

func edge(p *live.Person, selected bool) (st lipgloss.Style) {
	switch {
	case p.Generating:
		return good
	case selected:
		return head
	}
	return lipgloss.NewStyle().Foreground(theme.Dim)
}

// Pane is one person's card.
func Pane(s *live.State, idx int, selected bool, w, h int) string {
	p := s.People[idx]
	iw, ih := c.BoxInner(w, h)

	mark := " "
	if selected {
		mark = "▸"
	}
	right := ""
	switch {
	case p.Generating:
		right = good.Render("answering")
	case p.LastStep > 0:
		right = muted.Render(fmt.Sprintf("step %d · %s", p.LastStep, live.Duration(float64(p.LatencyMs))))
		if p.LatencyMs == 0 {
			right = muted.Render(fmt.Sprintf("step %d", p.LastStep))
		}
	}

	// The note in the border goes when it would leave too little of the name.
	num := fmt.Sprintf("%s%d ", mark, idx+1)
	if w-lipgloss.Width(right)-14 < min(lipgloss.Width(p.Display), 20) {
		right = ""
	}
	title := head.Render(num) + name.Render(called(p, w-len(num)-6))

	var lines []string
	if ih >= 5 {
		lines = append(lines, whereAndWho(p, iw), vitals(p, iw))
	} else {
		lines = append(lines, whereabouts(p), vitals(p, iw))
	}
	if ih >= 6 && p.Goal != "" {
		goal := soft.Render("goal ") + text.Render(p.Goal)
		if p.Progress != "" {
			goal += muted.Render("  " + p.Progress)
		}
		lines = append(lines, c.Cut(goal, iw))
	}
	if left := ih - len(lines); left > 0 {
		lines = append(lines, latest(s, p, iw, left)...)
	}
	return c.Box(title, right, lines, w, h, edge(p, selected).GetForeground())
}

// window returns the slice of n items, size at a time, that contains sel.
func window(n, size, sel int) (from, to int) {
	if size >= n {
		return 0, n
	}
	from = min(max(sel-size/2, 0), n-size)
	return from, from + size
}

// Panes stacks person cards, scrolled so the selected person is visible.
func Panes(s *live.State, sel, w, h int) string {
	const minRows, best = 7, 9
	n := len(s.People)
	if n == 0 {
		return c.Box(head.Render("People"), "", note("This run has no people yet.", w-4), w, h, theme.Dim)
	}
	shown := min(max(h/best, min(h/minRows, 4), 1), n)
	from, to := window(n, shown, sel)
	var out []string
	for i := from; i < to; i++ {
		rows := h / shown
		if i-from < h%shown {
			rows++
		}
		out = append(out, Pane(s, i, i == sel, w, rows))
	}
	return strings.Join(out, "\n")
}

// Grid shows everybody at once, or as many as fit around the selected person.
func Grid(s *live.State, sel, w, h int) string {
	const minW, minH = 26, 5
	n := len(s.People)
	if n == 0 {
		return Panes(s, sel, w, h)
	}
	cols := min(max(w/minW, 1), n)
	rows := (n + cols - 1) / cols
	for rows > 1 && h/rows > 12 && cols > 2 && (n+cols-2)/(cols-1)*minH <= h && w/(cols-1) < 60 {
		cols--
		rows = (n + cols - 1) / cols
	}
	fit := min(rows, max(h/minH, 1))
	from, to := window(rows, fit, sel/cols)
	var out []string
	for r := from; r < to; r++ {
		ph := h / fit
		if r-from < h%fit {
			ph++
		}
		var row []string
		for col := 0; col < cols; col++ {
			pw := w / cols
			if col < w%cols {
				pw++
			}
			if i := r*cols + col; i < n {
				row = append(row, Pane(s, i, i == sel, pw, ph))
			} else {
				row = append(row, c.Block(nil, pw, ph))
			}
		}
		out = append(out, lipgloss.JoinHorizontal(lipgloss.Top, row...))
	}
	return strings.Join(out, "\n")
}

// Roster lists everybody in a narrow column.
func Roster(s *live.State, sel, w, h int) string {
	iw, ih := c.BoxInner(w, h)
	if len(s.People) == 0 {
		return c.Box(head.Render("People"), "", note("This run has no people yet.", iw), w, h, theme.Dim)
	}
	per := 2
	if len(s.People)*2 > ih {
		per = 1
	}
	from, to := window(len(s.People), ih/per, sel)
	var lines []string
	for i := from; i < to; i++ {
		p := s.People[i]
		st, mark := name, " "
		if i == sel {
			st, mark = head, "▸"
		}
		if p.Generating {
			mark = good.Render("●")
		}
		v := muted.Render(" -  -")
		if p.Known {
			v = paint(healthColor(p.Health), fmt.Sprintf("%2d", p.Health)) + " " + paint(stressColor(p.Stress), fmt.Sprintf("%2d", p.Stress))
		}
		lines = append(lines, c.Sides(mark+" "+st.Render(called(p, iw-8)), v, iw))
		if per == 2 {
			lines = append(lines, "  "+c.Cut(whereabouts(p), iw-2))
		}
	}
	return c.Box(head.Render("People"), muted.Render("health stress"), lines, w, h, theme.Dim)
}

// PeopleTable lists everybody with what changed in the shown step.
func PeopleTable(s *live.State, w, h int) string {
	iw, _ := c.BoxInner(w, h)
	nw := min(22, iw-22)
	pw := iw - nw - 18
	if pw < 8 { // too narrow for places; the World panel below has them
		nw, pw = iw-17, 0
	}
	lines := []string{muted.Render(c.Pad("", nw+1) + c.Pad("place", pw) + " health  stress")}
	for _, p := range s.People {
		cell := func(v, d int, up bool, st string) string {
			return c.Pad(st+" "+diff(d, up), 7)
		}
		row := c.Pad(name.Render(called(p, nw)), nw) + " " + c.Pad(place.Render(live.Words(p.Location)), pw) + " "
		if p.Known {
			row += cell(p.Health, p.HealthDiff, true, paint(healthColor(p.Health), fmt.Sprintf("%3d", p.Health))) + " " +
				cell(p.Stress, p.StressDiff, false, paint(stressColor(p.Stress), fmt.Sprintf("%3d", p.Stress)))
		} else {
			row += muted.Render("not reported")
		}
		lines = append(lines, row)
	}
	return c.Box(head.Render("People"), "", lines, w, h, theme.Dim)
}

// Mind is everything known about one person. scroll skips lines from the top.
func Mind(s *live.State, idx, scroll, w, h int) (view string, maxScroll int) {
	p := s.People[idx]
	iw, ih := c.BoxInner(w, h)
	var lines []string
	add := func(l ...string) { lines = append(lines, l...) }
	section := func(title string) { add("", head.Render(title)) }

	add(whereAndWho(p, iw), vitals(p, iw))

	section("Latest thought")
	switch {
	case p.Generating:
		add(c.Styled(c.Wrap(live.Readable(p.Stream.String())+"▌", iw), soft)...)
	case p.LastThought != "":
		add(c.Styled(c.Wrap(p.LastThought, iw), thought)...)
	default:
		add(muted.Render("nothing recorded yet"))
	}

	// Traits on the left, plan and belongings on the right.
	half := (iw - 2) / 2
	left := []string{head.Render("Personality") + muted.Render(" 1-10")}
	bar := min(max(half-21, 0), 10)
	for _, t := range p.Traits {
		l := soft.Render(c.Pad(t.Name, 17)) + text.Render(fmt.Sprintf("%3d", t.Value))
		if bar >= 4 {
			l += " " + c.Meter(float64(t.Value), 10, bar, theme.Primary)
		}
		left = append(left, l)
	}
	if len(p.Traits) == 0 {
		left = append(left, muted.Render("not reported"))
	}
	rw := iw - half - 2
	right := []string{head.Render("Plan")}
	if p.Goal == "" {
		right = append(right, muted.Render("no plan stated"))
	} else {
		right = append(right, c.Styled(c.WrapMax(p.Goal, rw, 3), text)...)
		if p.PlanStep != "" {
			right = append(right, c.Styled(c.WrapMax("now: "+p.PlanStep, rw, 3), soft)...)
		}
		progress := ""
		if p.Progress != "" {
			progress = "stage " + p.Progress
		}
		if p.Deadline > 0 {
			progress += fmt.Sprintf("  by step %d", p.Deadline)
		}
		right = append(right, muted.Render(progress))
	}
	right = append(right, "", head.Render("Carrying"))
	if len(p.Inventory) == 0 {
		right = append(right, muted.Render("nothing"))
	}
	for _, it := range p.Inventory {
		right = append(right, text.Render(c.Cut(live.Words(it), rw)))
	}
	add("")
	for i := 0; i < max(len(left), len(right)); i++ {
		l, r := "", ""
		if i < len(left) {
			l = left[i]
		}
		if i < len(right) {
			r = right[i]
		}
		add(c.Pad(l, half) + "  " + r)
	}

	section("Closest contacts, steps together")
	rel := contacts(s, p)
	if len(rel) == 0 {
		add(muted.Render("has not shared a place with anyone yet"))
	}
	for i, r := range rel {
		if i == 4 {
			break
		}
		add(contactLine(s, r, iw))
	}

	section("Recent turns")
	shown := 0
	for i := len(s.Entries) - 1; i >= 0 && shown < 6; i-- {
		e := s.Entries[i]
		if e.PersonID != p.ID {
			continue
		}
		first := muted.Render(fmt.Sprintf("Step %d", e.Step))
		if e.Location != "" {
			first += muted.Render(" · ") + place.Render(live.Words(e.Location))
		}
		if e.Emotion != "" {
			first += muted.Render(" · ") + soft.Render(e.Emotion)
		}
		add(c.Cut(first, iw))
		if e.Speech != "" {
			add(c.Indented(c.Styled(c.Wrap("“"+e.Speech+"”", iw-2), text), "  ")...)
		}
		if e.Action != "" {
			add(c.Indented(c.Styled(c.Wrap(e.Action, iw-2), soft), "  ")...)
		}
		if e.Text != "" {
			add(c.Indented(c.Styled(c.Wrap(e.Text, iw-2), soft), "  ")...)
		}
		shown++
	}
	if shown == 0 {
		add(muted.Render("no turn yet"))
	}
	if p.Backstory != "" {
		section("Background")
		add(c.Styled(c.Wrap(p.Backstory, iw), soft)...)
	}

	maxScroll = max(len(lines)-ih, 0)
	from := min(max(scroll, 0), maxScroll)
	right2 := ""
	if maxScroll > 0 {
		right2 = muted.Render(fmt.Sprintf("j/k scroll %d%%", from*100/maxScroll))
	}
	return c.Box(head.Render(fmt.Sprintf("%d ", idx+1))+name.Render(p.Display), right2, lines[from:min(from+ih, len(lines))], w, h, theme.Primary), maxScroll
}
