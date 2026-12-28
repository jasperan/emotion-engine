package components

import (
	"testing"
)

// =============================================================================
// ThroughputTracker edge cases
// =============================================================================

func TestSparkline_Width0(t *testing.T) {
	tt := NewThroughputTracker()
	tt.Add(10)
	spark := tt.Sparkline(0)
	if spark != "" {
		t.Errorf("expected empty string for width=0, got %q", spark)
	}
}

func TestSparkline_NegativeWidth(t *testing.T) {
	tt := NewThroughputTracker()
	tt.Add(10)
	spark := tt.Sparkline(-5)
	if spark != "" {
		t.Errorf("expected empty string for negative width, got %q", spark)
	}
}

func TestSparkline_Width1(t *testing.T) {
	tt := NewThroughputTracker()
	tt.Add(10)
	spark := tt.Sparkline(1)
	if len([]rune(spark)) != 1 {
		t.Errorf("expected 1 rune for width=1, got %d runes", len([]rune(spark)))
	}
}

func TestSparkline_VeryLargeWidth(t *testing.T) {
	tt := NewThroughputTracker()
	tt.Add(10)
	spark := tt.Sparkline(10000)
	// Should clamp to bucketCount (60)
	runeCount := len([]rune(spark))
	if runeCount > 60 {
		t.Errorf("expected max 60 runes (bucketCount), got %d", runeCount)
	}
}

func TestSparkline_NoData(t *testing.T) {
	tt := NewThroughputTracker()
	spark := tt.Sparkline(20)
	// Should produce sparkline chars even with zero data (all lowest)
	if spark == "" {
		t.Error("expected non-empty sparkline even with no data")
	}
}

func TestCurrentRate_NoData(t *testing.T) {
	tt := NewThroughputTracker()
	rate := tt.CurrentRate()
	if rate != 0 {
		t.Errorf("expected rate 0 with no data, got %f", rate)
	}
}

func TestCurrentRate_WithData(t *testing.T) {
	tt := NewThroughputTracker()
	tt.Add(100)
	rate := tt.CurrentRate()
	// Should be > 0 since we just added tokens
	if rate <= 0 {
		t.Errorf("expected positive rate, got %f", rate)
	}
}

func TestThroughputTracker_ConcurrentAdd(t *testing.T) {
	tt := NewThroughputTracker()
	done := make(chan struct{})
	for i := 0; i < 10; i++ {
		go func() {
			for j := 0; j < 100; j++ {
				tt.Add(1)
			}
			done <- struct{}{}
		}()
	}
	for i := 0; i < 10; i++ {
		<-done
	}
	if got := tt.CurrentRate(); got != 1000 {
		// Every Add lands in the current second, or in two if one just passed.
		if got != 500 {
			t.Errorf("rate %v after 1000 concurrent adds", got)
		}
	}
}
