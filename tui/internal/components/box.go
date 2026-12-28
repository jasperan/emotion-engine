package components

import (
	"image/color"
	"strconv"
	"strings"

	"charm.land/lipgloss/v2"
	"github.com/charmbracelet/x/ansi"
	"github.com/jasperan/emotion-engine/tui/internal/theme"
)

// Cut shortens s to at most width cells, marking that something was dropped.
func Cut(s string, width int) string {
	if width <= 0 {
		return ""
	}
	return ansi.Truncate(s, width, "…")
}

// Pad cuts or pads s to exactly width cells.
func Pad(s string, width int) string {
	s = Cut(s, width)
	if gap := width - ansi.StringWidth(s); gap > 0 {
		s += strings.Repeat(" ", gap)
	}
	return s
}

// Wrap breaks plain text into lines of at most width cells, at spaces where
// possible.
func Wrap(text string, width int) []string {
	if width < 1 {
		width = 1
	}
	if text == "" {
		return nil
	}
	return strings.Split(ansi.Wrap(text, width, ""), "\n")
}

// WrapMax is Wrap limited to max lines; the last one shows that text is missing.
func WrapMax(text string, width, max int) []string {
	lines := Wrap(text, width)
	if len(lines) <= max || max < 1 {
		return lines
	}
	lines = lines[:max:max]
	lines[max-1] = ansi.Truncate(strings.TrimRight(lines[max-1], " "), width-1, "") + "…"
	return lines
}

// Styled applies one style to every line.
func Styled(lines []string, st lipgloss.Style) []string {
	out := make([]string, len(lines))
	for i, l := range lines {
		out[i] = st.Render(l)
	}
	return out
}

// Indented prefixes every line.
func Indented(lines []string, prefix string) []string {
	out := make([]string, len(lines))
	for i, l := range lines {
		out[i] = prefix + l
	}
	return out
}

// Sides puts left and right at the two ends of a width-cell line. The left side
// gives way when both do not fit.
func Sides(left, right string, width int) string {
	r := ansi.StringWidth(right)
	if r > width {
		return Cut(right, width)
	}
	if r == 0 {
		return Pad(left, width)
	}
	return Pad(left, width-r-1) + " " + right
}

// Block returns lines as exactly height rows of exactly width cells. When there
// are more lines than rows, the last row says how many are hidden, so a short
// window never looks like the whole list.
func Block(lines []string, width, height int) string {
	if height < 1 || width < 1 {
		return ""
	}
	if len(lines) > height {
		hidden := len(lines) - height + 1
		lines = append(lines[:height-1:height-1], theme.MutedText.Render(plural(hidden, "more line")))
	}
	out := make([]string, height)
	for i := range out {
		if i < len(lines) {
			out[i] = Pad(lines[i], width)
		} else {
			out[i] = strings.Repeat(" ", width)
		}
	}
	return strings.Join(out, "\n")
}

// BoxInner is the content size of a w by h Box.
func BoxInner(w, h int) (int, int) { return max(w-4, 1), max(h-2, 1) }

// Box draws a frame of exactly w by h cells with its title in the top border.
// Titles in the border cost no row, which matters on a 24-line terminal.
func Box(title, note string, lines []string, w, h int, edge color.Color) string {
	if w < 6 || h < 3 {
		return Block(lines, max(w, 1), max(h, 1))
	}
	iw, ih := BoxInner(w, h)
	line := lipgloss.NewStyle().Foreground(edge)
	b := lipgloss.RoundedBorder()

	room := w - 2 // cells between the corners
	left, right := "", ""
	if title != "" {
		left = " " + Cut(title, room-4) + " "
	}
	if ansi.StringWidth(note) > 0 && ansi.StringWidth(left)+ansi.StringWidth(note)+5 <= room {
		right = " " + note + " "
	}
	fill := room - 1 - ansi.StringWidth(left) - ansi.StringWidth(right)
	tail := 0
	if right != "" {
		tail = 1
		fill--
	}
	top := line.Render(b.TopLeft+b.Top) + left + line.Render(strings.Repeat(b.Top, max(fill, 0))) +
		right + line.Render(strings.Repeat(b.Top, tail)+b.TopRight)

	side := line.Render(b.Left)
	body := strings.Split(Block(lines, iw, ih), "\n")
	var sb strings.Builder
	sb.WriteString(top)
	for _, l := range body {
		sb.WriteString("\n" + side + " " + l + " " + side)
	}
	sb.WriteString("\n" + line.Render(b.BottomLeft+strings.Repeat(b.Bottom, room)+b.BottomRight))
	return sb.String()
}

// Meter draws value out of top as a bar.
func Meter(value, top float64, width int, full color.Color) string {
	pct := 0.0
	if top > 0 {
		pct = min(max(value/top, 0), 1)
	}
	return NewProgressBar(width, full, theme.Highest).ViewAs(pct)
}

func plural(n int, noun string) string {
	if n == 1 {
		return "… 1 " + noun
	}
	return "… " + strconv.Itoa(n) + " " + noun + "s"
}
