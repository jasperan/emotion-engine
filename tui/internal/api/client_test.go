package api

import (
	"errors"
	"fmt"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/gorilla/websocket"
)

func serve(t *testing.T, h http.HandlerFunc) *Client {
	t.Helper()
	srv := httptest.NewServer(h)
	t.Cleanup(srv.Close)
	return NewClient(srv.URL + "/")
}

func TestPingTellsServicesApart(t *testing.T) {
	for _, tc := range []struct {
		name    string
		status  int
		body    string
		foreign bool
		ok      bool
	}{
		{"ours", 200, `{"status":"healthy","app":"EmotionSim"}`, false, true},
		{"ours, renamed", 200, `{"status":"healthy","app":"My Sim"}`, false, true},
		{"another API without that route", 404, `{"detail":"Not Found"}`, true, false},
		{"another API with a health route", 200, `{"status":"ok"}`, true, false},
		{"a web page", 200, `<html></html>`, true, false},
		{"a gateway without its backend", 502, `bad gateway`, false, false},
	} {
		t.Run(tc.name, func(t *testing.T) {
			err := serve(t, func(w http.ResponseWriter, _ *http.Request) {
				w.WriteHeader(tc.status)
				fmt.Fprint(w, tc.body)
			}).Ping()
			if (err == nil) != tc.ok || errors.Is(err, ErrNotBackend) != tc.foreign {
				t.Errorf("Ping = %v", err)
			}
		})
	}
}

func TestErrorsCarryTheReason(t *testing.T) {
	c := serve(t, func(w http.ResponseWriter, _ *http.Request) {
		w.WriteHeader(404)
		fmt.Fprint(w, `{"detail":"Scenario x not found"}`)
	})
	if _, err := c.CreateRun(RunCreate{ScenarioID: "x"}); err == nil || err.Error() != "Scenario x not found (HTTP 404)" {
		t.Errorf("%v", err)
	}
}

func TestNoAnswerFitsOneLine(t *testing.T) {
	srv := httptest.NewServer(http.NotFoundHandler())
	srv.Close()
	err := NewClient(srv.URL).ControlRun("r", "stop")
	if err == nil || err.Error() != "no answer from "+srv.URL+": connection refused" {
		t.Errorf("%v", err)
	}
}

func TestStepsAreFetchedToTheEnd(t *testing.T) {
	const total = stepPage*2 + 3
	c := serve(t, func(w http.ResponseWriter, r *http.Request) {
		var skip, limit int
		fmt.Sscan(r.URL.Query().Get("skip"), &skip)
		fmt.Sscan(r.URL.Query().Get("limit"), &limit)
		var page []string
		for i := skip; i < min(skip+limit, total); i++ {
			page = append(page, fmt.Sprintf(`{"step_index":%d}`, i+1))
		}
		fmt.Fprint(w, "["+strings.Join(page, ",")+"]")
	})
	steps, err := c.GetRunSteps("r")
	if err != nil || len(steps) != total || steps[total-1].StepIndex != total {
		t.Errorf("got %d steps, %v", len(steps), err)
	}
}

func TestStreamEndsQuietlyWhenClosedAndLoudlyWhenLost(t *testing.T) {
	up := websocket.Upgrader{}
	drop := make(chan struct{})
	c := serve(t, func(w http.ResponseWriter, r *http.Request) {
		conn, err := up.Upgrade(w, r, nil)
		if err != nil {
			return
		}
		defer conn.Close()
		for i := range 3 {
			_ = conn.WriteJSON(WSMessage{Event: fmt.Sprint(i)})
		}
		<-drop
	})
	read := func(s *Stream) (n int, err error) {
		for {
			batch, err, ok := s.Next()
			if n += len(batch); !ok {
				return n, err
			}
			if n == 3 {
				return n, nil
			}
		}
	}

	s, err := OpenStream(c.BaseURL(), "r")
	if err != nil {
		t.Fatal(err)
	}
	if n, _ := read(s); n != 3 {
		t.Fatalf("read %d events", n)
	}
	s.Close()
	s.Close()
	if _, err, ok := s.Next(); ok || err != nil {
		t.Errorf("a stream closed on purpose reports ok=%v err=%v", ok, err)
	}

	s, err = OpenStream(c.BaseURL(), "r")
	if err != nil {
		t.Fatal(err)
	}
	_, _ = read(s)
	close(drop)
	if _, err, ok := s.Next(); ok || err == nil {
		t.Errorf("a lost connection reports ok=%v err=%v", ok, err)
	}
	(*Stream)(nil).Close()
}
