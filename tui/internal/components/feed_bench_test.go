package components

import (
	"fmt"
	"strings"
	"testing"
)

func benchEntries(n int) []FeedEntry {
	es := make([]FeedEntry, n)
	for i := range es {
		es[i] = FeedEntry{AgentName: fmt.Sprintf("Agent %d", i%10), Content: strings.Repeat("we need to move now ", 12), MessageType: "broadcast", Location: fmt.Sprintf("loc%d", i/7%3), Step: i}
	}
	return es
}

func BenchmarkRenderMessageFeed(b *testing.B) {
	for _, n := range []int{10, 100, 500} {
		es := benchEntries(n)
		for _, pos := range []int{0, n} {
			b.Run(fmt.Sprintf("entries=%d/scroll=%d", n, pos), func(b *testing.B) {
				b.ReportAllocs()
				for i := 0; i < b.N; i++ {
					RenderMessageFeed(MessageFeedData{Entries: es, ScrollPos: pos, Height: 30, Width: 60})
				}
			})
		}
	}
}
