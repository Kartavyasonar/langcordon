package main

import (
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

func TestLateNegative(t *testing.T) {
	rt := fixture(t)
	arrived, release := make(chan struct{}), make(chan struct{})
	service := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/lookup" {
			close(arrived)
			<-release
			w.WriteHeader(503)
			return
		}
		_, _ = io.Copy(w, r.Body)
	}))
	defer service.Close()
	rt.db.remote = &merchant{strings.TrimPrefix(service.URL, "http://"), strings.Repeat("x", 32)}
	rt.fault = "lost"
	r := request{"refund", "late", "order-1", 1}
	if o, e := rt.run("agent", r); e != nil || o.State != "unknown" {
		t.Fatal(o, e)
	}
	r.Action = "recover"
	done := make(chan operation, 1)
	go func() {
		o, e := rt.run("agent", r)
		if e != nil {
			t.Error(e)
		}
		done <- o
	}()
	select {
	case <-arrived:
	case <-time.After(3 * time.Second):
		close(release)
		t.Fatal("lookup timeout")
	}
	// Simulate a concurrent authoritative positive receipt while the first lookup stalls.
	e := rt.db.update("runtime", func(l *ledger) { o := l.Ops[r.ID]; o.mark(l, "confirmed") })
	close(release)
	if o := <-done; e != nil || o.State != "confirmed" {
		t.Fatal(o, e)
	}
}

func TestExpiredAfterApproval(t *testing.T) {
	rt := fixture(t)
	r := request{"refund", "aging", "order-1", 700}
	if _, e := rt.run("agent", r); e != nil {
		t.Fatal(e)
	}
	r.Action = "approve"
	if o, e := rt.run("operator", r); e != nil || o.State != "approved" {
		t.Fatal(o, e)
	}
	if e := rt.db.update("runtime", func(l *ledger) {
		o := l.Ops[r.ID]
		o.Expires = 1
		o.Binding = digest([]any{o.Owner, o.ID, o.Tool, o.Amount, o.Policy, o.Expires})
		l.Ops[r.ID] = o
	}); e != nil {
		t.Fatal(e)
	}
	r.Action = "refund"
	if o, e := rt.run("agent", r); e != nil || o.State != "rejected" {
		t.Fatal(o, e)
	}
}
