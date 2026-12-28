package api

import (
	"context"
	"encoding/json"
	"strings"
	"time"

	"github.com/gorilla/websocket"
)

const (
	streamPing      = 15 * time.Second // the backend sends nothing while a model thinks
	streamDeadline  = 60 * time.Second // it answers every ping, so silence means a dead link
	streamHandshake = 10 * time.Second
)

// Stream is one WebSocket subscription to a run. It lives until Close or until
// the connection drops, and is never reused: reconnecting makes a new one, so
// events from an old connection cannot reach a new screen.
type Stream struct {
	events chan WSMessage
	cancel context.CancelFunc
	ctx    context.Context
	err    error // set before events is closed
}

// OpenStream subscribes to a run's events.
func OpenStream(serverURL, runID string) (*Stream, error) {
	wsURL := strings.TrimRight(serverURL, "/")
	wsURL = strings.Replace(wsURL, "https://", "wss://", 1)
	wsURL = strings.Replace(wsURL, "http://", "ws://", 1)

	dialer := websocket.Dialer{HandshakeTimeout: streamHandshake}
	conn, _, err := dialer.Dial(wsURL+"/api/ws/"+runID, nil)
	if err != nil {
		return nil, err
	}

	ctx, cancel := context.WithCancel(context.Background())
	s := &Stream{events: make(chan WSMessage, 1024), cancel: cancel, ctx: ctx}
	go s.keepAlive(conn)
	go s.read(conn)
	return s, nil
}

// Close ends the subscription. It is safe to call more than once and on nil.
func (s *Stream) Close() {
	if s != nil {
		s.cancel()
	}
}

// Next blocks until events are available and returns all that are waiting, so a
// burst costs one screen update rather than one per event. It returns ok=false
// once the stream has ended; err is nil if it was closed on purpose.
func (s *Stream) Next() (batch []WSMessage, err error, ok bool) {
	msg, open := <-s.events
	if !open {
		return nil, s.err, false
	}
	batch = append(batch, msg)
	for len(batch) < cap(s.events) {
		select {
		case msg, open = <-s.events:
			if !open {
				return batch, nil, true // the next call reports the end
			}
			batch = append(batch, msg)
		default:
			return batch, nil, true
		}
	}
	return batch, nil, true
}

func (s *Stream) read(conn *websocket.Conn) {
	defer close(s.events)
	defer s.cancel()
	for {
		_ = conn.SetReadDeadline(time.Now().Add(streamDeadline))
		_, raw, err := conn.ReadMessage()
		if err != nil {
			if s.ctx.Err() == nil {
				s.err = err
			}
			return
		}
		var msg WSMessage
		if json.Unmarshal(raw, &msg) != nil {
			continue
		}
		select {
		case s.events <- msg:
		case <-s.ctx.Done():
			return
		}
	}
}

// keepAlive is the only writer on the connection, and closes it when the stream
// ends, which is also what unblocks read.
func (s *Stream) keepAlive(conn *websocket.Conn) {
	defer conn.Close()
	ticker := time.NewTicker(streamPing)
	defer ticker.Stop()
	for {
		select {
		case <-s.ctx.Done():
			return
		case <-ticker.C:
			if conn.WriteJSON(WSCommand{Type: "ping"}) != nil {
				return
			}
		}
	}
}
