package components

import (
	"fmt"
	"strings"

	"charm.land/lipgloss/v2"
	"github.com/jasperan/emotion-engine/tui/internal/theme"
)

// FeedFilter controls which message types are shown in the feed.
type FeedFilter int

const (
	FilterAll FeedFilter = iota
	FilterSpeech
	FilterNegotiations
	FilterMovement
)

var feedFilterNames = [...]string{"All", "Speech", "Negotiations", "Movement"}

func (f FeedFilter) String() string { return feedFilterNames[f] }

// FeedEntry represents a single message in the feed.
type FeedEntry struct {
	AgentName   string
	Content     string
	MessageType string
	Location    string
	Step        int
}

// MessageFeedData holds data for rendering the message feed.
type MessageFeedData struct {
	Entries   []FeedEntry
	Filter    FeedFilter
	ScrollPos int
	Height    int
	Width     int
}

// feedLineCount returns the number of lines s contributes when joined with
// "\n". The feed styles set no width, so a styled string has exactly as many
// lines as its text.
func feedLineCount(s string) int {
	return strings.Count(s, "\n") + 1
}

// feedContent is the truncated body text of an entry.
func feedContent(e FeedEntry, contentWidth int) string {
	maxContentLen := contentWidth * 3 // allow ~3 lines
	if len(e.Content) > maxContentLen {
		return e.Content[:maxContentLen] + "..."
	}
	return e.Content
}

func feedStyle(messageType string) lipgloss.Style {
	switch messageType {
	case "error":
		return theme.ErrorText
	case "system":
		return theme.MutedText
	default:
		return theme.TokenText
	}
}

// RenderMessageFeed renders a scrollable conversation feed grouped by location.
func RenderMessageFeed(d MessageFeedData) string {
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

	contentWidth := d.Width - 4 // padding
	if contentWidth < 1 {
		contentWidth = 1
	}

	// Pass 1: measure. Only the visible window is styled/rendered below;
	// measuring is just newline counting, so a 500-entry feed costs O(entries)
	// cheap string work instead of 500 lipgloss renders per frame.
	firstLines := make([]int, len(entries))
	lineCounts := make([]int, len(entries))
	locationsChanged := make([]bool, len(entries))
	totalLines := 0
	currentLocation := ""
	for i, entry := range entries {
		firstLines[i] = totalLines
		changed := entry.Location != currentLocation
		locationsChanged[i] = changed
		currentLocation = entry.Location

		lines := 1 + strings.Count(entry.AgentName, "\n")
		lines += feedLineCount(feedContent(entry, contentWidth))
		if changed {
			lines += 2 + strings.Count(entry.Location, "\n")
		}
		lineCounts[i] = lines
		totalLines += lines
	}

	// Clamp the scroll window against the full feed.
	start := d.ScrollPos
	if start < 0 {
		start = 0
	}
	if start >= totalLines {
		start = totalLines - 1
	}
	end := start + d.Height
	if end > totalLines {
		end = totalLines
	}
	if end <= start {
		return ""
	}

	// Pass 2: render only entries overlapping [start, end).
	var rendered []string
	windowStart := -1
	for i, entry := range entries {
		entryStart := firstLines[i]
		entryEnd := entryStart + lineCounts[i]
		if entryEnd <= start || entryStart >= end {
			continue
		}
		if windowStart < 0 {
			windowStart = entryStart
		}
		if locationsChanged[i] {
			rendered = append(rendered, "", theme.Subtitle.Render(fmt.Sprintf("── %s ──", entry.Location)))
		}
		rendered = append(rendered, fmt.Sprintf("%s %s",
			theme.AgentName.Render(entry.AgentName),
			theme.MutedText.Render(fmt.Sprintf("[step %d]", entry.Step)),
		))
		rendered = append(rendered, feedStyle(entry.MessageType).Render(feedContent(entry, contentWidth)))
	}

	allLines := strings.Split(strings.Join(rendered, "\n"), "\n")
	localStart := start - windowStart
	localEnd := end - windowStart
	if localStart < 0 {
		localStart = 0
	}
	if localEnd > len(allLines) {
		localEnd = len(allLines)
	}
	if localStart > len(allLines) {
		localStart = len(allLines)
	}
	if localEnd < localStart {
		localEnd = localStart
	}
	return strings.Join(allLines[localStart:localEnd], "\n")
}
