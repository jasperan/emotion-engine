package app

import (
	"fmt"
	"strings"
	"testing"

	"github.com/jasperan/emotion-engine/tui/internal/api"
	"github.com/jasperan/emotion-engine/tui/internal/components"
)

func BenchmarkDashboardView(b *testing.B) {
	for _, n := range []int{0, 500} {
		b.Run(fmt.Sprintf("feed=%d", n), func(b *testing.B) {
			m := NewDashboardModel(nil, components.NewThroughputTracker(), false, "r")
			m.run = &api.RunResponse{Status: "running", MaxSteps: 100}
			for i := 0; i < 10; i++ {
				id := fmt.Sprint(i)
				m.agents = append(m.agents, api.AgentStatus{ID: id, Name: "A" + id})
				s := &agentStream{name: id, active: true}
				s.tokens.WriteString(strings.Repeat("token ", 300))
				m.streams[id] = s
			}
			for i := 0; i < n; i++ {
				m.feedEntries = append(m.feedEntries, components.FeedEntry{AgentName: "A", Content: strings.Repeat("we need to move now ", 12), MessageType: "broadcast", Location: fmt.Sprint(i / 7 % 3), Step: i})
			}
			b.ResetTimer()
			for i := 0; i < b.N; i++ {
				m.View(160, 50)
			}
		})
	}
}
