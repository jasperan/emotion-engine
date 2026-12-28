package api

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"strings"
	"syscall"
	"time"
)

// Client wraps the EmotionSim REST API.
type Client struct {
	baseURL    string
	httpClient *http.Client
}

// NewClient creates an API client for the given base URL.
func NewClient(baseURL string) *Client {
	return &Client{
		baseURL: strings.TrimRight(baseURL, "/"),
		httpClient: &http.Client{
			Timeout: 30 * time.Second,
		},
	}
}

// BaseURL is the address this client talks to.
func (c *Client) BaseURL() string { return c.baseURL }

// HealthURL returns the backend health endpoint for diagnostics and UI hints.
func (c *Client) HealthURL() string {
	if c == nil || c.baseURL == "" {
		return ""
	}
	return c.baseURL + "/health"
}

// --- Scenarios ---

// ListScenarios returns all available scenarios.
func (c *Client) ListScenarios() ([]ScenarioResponse, error) {
	var result []ScenarioResponse
	if err := c.get("/api/scenarios/", &result); err != nil {
		return nil, err
	}
	return result, nil
}

// GetScenario returns a single scenario by ID.
func (c *Client) GetScenario(id string) (*ScenarioResponse, error) {
	var result ScenarioResponse
	if err := c.get("/api/scenarios/"+id, &result); err != nil {
		return nil, err
	}
	return &result, nil
}

// --- Runs ---

// CreateRun starts a new simulation run.
func (c *Client) CreateRun(req RunCreate) (*RunResponse, error) {
	var result RunResponse
	if err := c.post("/api/runs/", req, &result); err != nil {
		return nil, err
	}
	return &result, nil
}

// ListRuns returns the most recent runs, newest first.
func (c *Client) ListRuns(limit int) ([]RunResponse, error) {
	path := fmt.Sprintf("/api/runs/?limit=%d", limit)
	var result []RunResponse
	if err := c.get(path, &result); err != nil {
		return nil, err
	}
	return result, nil
}

// GetRun returns a single run by ID.
func (c *Client) GetRun(id string) (*RunResponse, error) {
	var result RunResponse
	if err := c.get("/api/runs/"+id, &result); err != nil {
		return nil, err
	}
	return &result, nil
}

// ControlRun sends a control action (pause, resume, stop) to a run.
func (c *Client) ControlRun(id string, action string) error {
	body := RunControl{Action: action}
	return c.post("/api/runs/"+id+"/control", body, nil)
}

// GetRunAgents returns all agents for a given run.
func (c *Client) GetRunAgents(id string) ([]AgentStatus, error) {
	var result []AgentStatus
	if err := c.get("/api/runs/"+id+"/agents", &result); err != nil {
		return nil, err
	}
	return result, nil
}

// messagePage is how many messages are fetched per request.
const messagePage = 1000

// GetRunMessages returns every message of a run, oldest first.
func (c *Client) GetRunMessages(id string) ([]MessageResponse, error) {
	var all []MessageResponse
	for {
		var page []MessageResponse
		if err := c.get(fmt.Sprintf("/api/runs/%s/messages?skip=%d&limit=%d", id, len(all), messagePage), &page); err != nil {
			return nil, err
		}
		all = append(all, page...)
		if len(page) < messagePage {
			return all, nil
		}
	}
}

// stepPage is how many steps are fetched per request. Each step carries a full
// world snapshot, so one request for a long run would be tens of megabytes.
const stepPage = 100

// GetRunSteps returns every recorded step of a run, oldest first.
func (c *Client) GetRunSteps(runID string) ([]StepResponse, error) {
	var all []StepResponse
	for {
		var page []StepResponse
		if err := c.get(fmt.Sprintf("/api/runs/%s/steps?skip=%d&limit=%d", runID, len(all), stepPage), &page); err != nil {
			return nil, err
		}
		all = append(all, page...)
		if len(page) < stepPage {
			return all, nil
		}
	}
}

// --- Datalake ---

// DatalakeStats returns aggregated statistics from the datalake.
func (c *Client) DatalakeStats() (map[string]interface{}, error) {
	var stats map[string]interface{}
	err := c.get("/api/datalake/stats", &stats)
	return stats, err
}

// ErrNotBackend means something answered at the address, but it is not an
// EmotionSim backend. Port 8000 is a popular choice for other services.
var ErrNotBackend = errors.New("another service is listening there, not an EmotionSim backend")

// Ping checks that an EmotionSim backend answers, with a short timeout. It
// returns ErrNotBackend when the address belongs to some other service.
func (c *Client) Ping() error {
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()

	req, err := http.NewRequestWithContext(ctx, http.MethodGet, c.baseURL+"/health", nil)
	if err != nil {
		return fmt.Errorf("creating health request: %w", err)
	}

	resp, err := c.httpClient.Do(req)
	if err != nil {
		return fmt.Errorf("GET /health: %w", err)
	}
	defer resp.Body.Close()

	var health struct {
		Status string  `json:"status"`
		App    *string `json:"app"`
	}
	err = json.NewDecoder(io.LimitReader(resp.Body, 1<<16)).Decode(&health)
	if resp.StatusCode >= 500 {
		return fmt.Errorf("the service at %s answered HTTP %d", c.baseURL, resp.StatusCode)
	}
	if resp.StatusCode >= 400 || err != nil || health.App == nil || health.Status == "" {
		return ErrNotBackend
	}
	return nil
}

// --- Internal helpers ---

func (c *Client) get(path string, result interface{}) error {
	resp, err := c.httpClient.Get(c.baseURL + path)
	if err != nil {
		return c.unreachable(err)
	}
	defer resp.Body.Close()

	if resp.StatusCode >= 400 {
		return httpError(resp)
	}

	if result != nil {
		if err := json.NewDecoder(resp.Body).Decode(result); err != nil {
			return fmt.Errorf("decoding response from %s: %w", path, err)
		}
	}
	return nil
}

func (c *Client) post(path string, body interface{}, result interface{}) error {
	var reqBody io.Reader
	if body != nil {
		data, err := json.Marshal(body)
		if err != nil {
			return fmt.Errorf("marshaling request body: %w", err)
		}
		reqBody = bytes.NewReader(data)
	}

	resp, err := c.httpClient.Post(c.baseURL+path, "application/json", reqBody)
	if err != nil {
		return c.unreachable(err)
	}
	defer resp.Body.Close()

	if resp.StatusCode >= 400 {
		return httpError(resp)
	}

	if result != nil {
		if err := json.NewDecoder(resp.Body).Decode(result); err != nil {
			return fmt.Errorf("decoding response from %s: %w", path, err)
		}
	}
	return nil
}

// unreachable says in one short line why a request got no answer. The standard
// error repeats the full URL twice and does not fit a status line.
func (c *Client) unreachable(err error) error {
	var ue *url.Error
	if errors.As(err, &ue) {
		if ue.Timeout() {
			return fmt.Errorf("%s took too long to answer", c.baseURL)
		}
		err = ue.Err
	}
	var sys syscall.Errno
	if errors.As(err, &sys) {
		err = sys
	}
	return fmt.Errorf("no answer from %s: %w", c.baseURL, err)
}

// httpError turns an error response into one line. FastAPI wraps the reason in
// {"detail": ...}, which is what a person wants to read.
func httpError(resp *http.Response) error {
	body, _ := io.ReadAll(io.LimitReader(resp.Body, 1<<16))
	var wrapped struct {
		Detail interface{} `json:"detail"`
	}
	msg := strings.TrimSpace(string(body))
	if json.Unmarshal(body, &wrapped) == nil && wrapped.Detail != nil {
		msg = fmt.Sprint(wrapped.Detail)
	}
	if r := []rune(msg); len(r) > 200 {
		msg = string(r[:200]) + "…"
	}
	return fmt.Errorf("%s (HTTP %d)", msg, resp.StatusCode)
}
