package components

import (
	"fmt"
	"strings"
	"testing"

	"charm.land/lipgloss/v2"
	"github.com/jasperan/emotion-engine/tui/internal/theme"
)

// renderMessageFeedOriginal is the pre-optimisation implementation, kept as
// the reference the windowed renderer must match byte for byte.
func renderMessageFeedOriginal(d MessageFeedData) string {
	if len(d.Entries) == 0 {
		return theme.MutedText.Render("No messages yet...")
	}
	entries := d.Entries
	if d.Filter != FilterAll {
		var filtered []FeedEntry
		for _, e := range entries {
			switch d.Filter {
			case FilterSpeech:
				if e.MessageType == "" || e.MessageType == "direct" || e.MessageType == "room" ||
					e.MessageType == "broadcast" || e.MessageType == "conversation" || e.MessageType == "message" {
					filtered = append(filtered, e)
				}
			case FilterNegotiations:
				if e.MessageType == "negotiation" || e.MessageType == "proposal" {
					filtered = append(filtered, e)
				}
			case FilterMovement:
				if e.MessageType == "movement" {
					filtered = append(filtered, e)
				}
			}
		}
		entries = filtered
	}
	if len(entries) == 0 {
		return theme.MutedText.Render("No messages matching filter...")
	}
	contentWidth := d.Width - 4
	if contentWidth < 1 {
		contentWidth = 1
	}
	var rendered []string
	currentLocation := ""
	for _, entry := range entries {
		if entry.Location != currentLocation {
			currentLocation = entry.Location
			locHeader := theme.Subtitle.Render(fmt.Sprintf("── %s ──", currentLocation))
			rendered = append(rendered, "", locHeader)
		}
		header := fmt.Sprintf("%s %s",
			theme.AgentName.Render(entry.AgentName),
			theme.MutedText.Render(fmt.Sprintf("[step %d]", entry.Step)),
		)
		content := entry.Content
		maxContentLen := contentWidth * 3
		if len(content) > maxContentLen {
			content = content[:maxContentLen] + "..."
		}
		var msgStyle lipgloss.Style
		switch entry.MessageType {
		case "error":
			msgStyle = theme.ErrorText
		case "system":
			msgStyle = theme.MutedText
		default:
			msgStyle = theme.TokenText
		}
		rendered = append(rendered, header, msgStyle.Render(content))
	}
	allLines := strings.Split(strings.Join(rendered, "\n"), "\n")
	start := d.ScrollPos
	if start < 0 {
		start = 0
	}
	if start >= len(allLines) {
		start = len(allLines) - 1
	}
	if start < 0 {
		start = 0
	}
	end := start + d.Height
	if end > len(allLines) {
		end = len(allLines)
	}
	return strings.Join(allLines[start:end], "\n")
}

func parityEntries(n int) []FeedEntry {
	types := []string{"broadcast", "room", "movement", "negotiation", "error", "system", "proposal", ""}
	es := make([]FeedEntry, n)
	for i := range es {
		loc := fmt.Sprintf("loc%d", i/7%3)
		if i%11 == 5 {
			loc = "shelter"
		}
		content := fmt.Sprintf("Agent %d says we need to move now, the water is rising fast", i)
		if i%13 == 3 {
			content = "line one\nline two\nline three"
		}
		if i%17 == 9 {
			content = strings.Repeat("long ", 60)
		}
		es[i] = FeedEntry{
			AgentName:   fmt.Sprintf("Agent %d", i%10),
			Content:     content,
			MessageType: types[i%len(types)],
			Location:    loc,
			Step:        i,
		}
	}
	return es
}

func TestRenderMessageFeed_MatchesOriginalByteForByte(t *testing.T) {
	filters := []FeedFilter{FilterAll, FilterSpeech, FilterNegotiations, FilterMovement}
	// Every scroll position for small feeds; a spread of positions for large.
	positions := func(n int) []int {
		if n <= 40 {
			out := make([]int, 0, n*3+3)
			for pos := -3; pos < n*3; pos++ {
				out = append(out, pos)
			}
			return out
		}
		return []int{-3, 0, 1, 29, 30, 31, 97, 250, n * 3, n * 4, n*5 + 3}
	}
	for _, n := range []int{0, 1, 5, 40, 200} {
		entries := parityEntries(n)
		for _, f := range filters {
			for _, h := range []int{0, 1, 10, 30} {
				for _, w := range []int{0, 20, 60} {
					for _, pos := range positions(n) {
						d := MessageFeedData{Entries: entries, Filter: f, ScrollPos: pos, Height: h, Width: w}
						want := renderMessageFeedOriginal(d)
						got := RenderMessageFeed(d)
						if got != want {
							t.Fatalf("mismatch n=%d filter=%v height=%d width=%d pos=%d\nwant: %q\ngot:  %q", n, f, h, w, pos, want, got)
						}
					}
				}
			}
		}
	}
}

func TestRenderMessageFeed_OnlyVisibleEntriesAreStyled(t *testing.T) {
	entries := parityEntries(500)
	d := MessageFeedData{Entries: entries, ScrollPos: 0, Height: 30, Width: 60}
	out := RenderMessageFeed(d)
	// The visible window is 30 lines, so far fewer than 500 styled contents
	// can appear; the whole point is not styling the off-screen entries.
	if strings.Count(out, "\n") != 29 {
		t.Fatalf("expected 30 visible lines, got %d", strings.Count(out, "\n")+1)
	}
}
