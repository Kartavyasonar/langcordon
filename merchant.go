package main

import (
	"bytes"
	"encoding/json"
	"errors"
	"io"
	"net"
	"net/http"
	"time"
)

// A deployment selects one trusted loopback merchant. Requests cannot select a URL.
type merchant struct{ address, key string }

func (m merchant) invoke(o operation, dispatch bool) bool {
	host, _, err := net.SplitHostPort(m.address)
	if err != nil || host != "127.0.0.1" || len(m.key) < 32 {
		return false
	}
	body, _ := json.Marshal([]any{o.ID, o.Amount})
	path := "/lookup"
	if dispatch {
		path = "/commit"
	}
	req, err := http.NewRequest("POST", "http://"+m.address+path, bytes.NewReader(body))
	if err != nil {
		return false
	}
	req.Header.Set("Authorization", "Bearer "+m.key)
	// No proxies, redirects or transparent replay on a reused connection.
	transport := &http.Transport{DisableKeepAlives: true}
	client := http.Client{Timeout: 2 * time.Second, Transport: transport, CheckRedirect: func(*http.Request, []*http.Request) error { return errors.New("redirect") }}
	res, err := client.Do(req)
	if err != nil {
		return false
	}
	defer res.Body.Close()
	data, err := io.ReadAll(io.LimitReader(res.Body, 1025))
	return err == nil && res.StatusCode == 200 && bytes.Equal(body, data)
}
