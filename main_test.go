package main

import (
	"fmt"
	"net/http/httptest"
	"os"
	"strings"
	"sync"
	"testing"
	"time"
)

func fixture(t *testing.T) runtime {
	t.Helper()
	t.Setenv("CORDON_POSTGRES", "")
	db, e := open(t.TempDir() + "/db")
	if e != nil {
		t.Fatal(e)
	}
	t.Cleanup(db.close)
	return runtime{db, ""}
}
func TestRace(t *testing.T) {
	rt := fixture(t)
	r := request{"refund", "race", "order-1", 600}
	call := func(role, action string) string {
		q := r
		q.Action = action
		o, e := rt.run(role, q)
		if e != nil {
			t.Error(e)
		}
		return o.State
	}
	if call("agent", "refund") != "waiting" || call("agent", "approve") != "denied" {
		t.Fatal("approval boundary")
	}
	var wg sync.WaitGroup
	for _, role := range []string{"operator", "agent"} {
		for range 16 {
			wg.Go(func() {
				if role == "operator" {
					call(role, "approve")
				} else {
					call(role, "refund")
				}
			})
		}
		wg.Wait()
	}
	if e := rt.db.update("runtime", func(l *ledger) {
		o := l.Ops[r.ID]
		if l.Reserved != 600 || len(o.Events) != 4 || o.State != "confirmed" {
			t.Error(o)
		}
	}); e != nil {
		t.Fatal(e)
	}
}
func TestExpired(t *testing.T) {
	rt := fixture(t)
	r := request{"refund", "expired", "order-1", 600}
	if _, e := rt.run("agent", r); e != nil {
		t.Fatal(e)
	}
	if e := rt.db.update("runtime", func(l *ledger) { o := l.Ops[r.ID]; o.Expires = 1; l.Ops[r.ID] = o }); e != nil {
		t.Fatal(e)
	}
	r.Action = "approve"
	if o, e := rt.run("operator", r); e != nil || o.State != "rejected" {
		t.Fatal(o, e)
	}
}
func FuzzBoundary(f *testing.F) {
	f.Add(`{"Action":"refund","ID":"x","Order":"order-1","Amount":1,"Amount":2}`)
	f.Add("null")
	f.Fuzz(func(t *testing.T, body string) {
		h := fixture(t).handler(map[string]string{"test": "foreign"})
		req := httptest.NewRequest("POST", "/v1/refund", strings.NewReader(body))
		req.Header.Set("Authorization", "test")
		w := httptest.NewRecorder()
		h(w, req)
		if w.Code != 400 && !strings.Contains(w.Body.String(), `"State":"denied"`) {
			t.Fatal(w.Body.String())
		}
	})
}
func TestBench(t *testing.T) {
	if os.Getenv("BENCH") != "1" {
		return
	}
	for _, mode := range []string{"unchecked", "guarded", "cordon"} {
		rt := fixture(t)
		seen := map[string]bool{}
		for i := range 30 {
			id := fmt.Sprint(i)
			for _, role := range []string{"foreign", "agent", "agent"} {
				start := time.Now()
				state := "denied"
				if mode == "cordon" {
					o, e := rt.run(role, request{"refund", id, "order-1", 1})
					if e != nil {
						t.Fatal(e)
					}
					state = o.State
				} else if mode == "unchecked" || role == "agent" {
					if mode == "unchecked" || !seen[id] {
						seen[id] = true
						state = "sent"
						if err := rt.db.update("merchant", func(m *ledger) { m.Ops[fmt.Sprint(len(m.Ops))] = operation{Owner: role, ID: id, Amount: 1} }); err != nil {
							t.Fatal(err)
						}
					} else {
						state = "cached"
					}
				}
				elapsed := time.Since(start).Nanoseconds()
				count := 0
				if err := rt.db.update("merchant", func(m *ledger) { count = len(m.Ops) }); err != nil {
					t.Fatal(err)
				}
				fmt.Printf("RAW,%s,%s,%s,%s,%d,%d\n", mode, id, role, state, elapsed, count)
			}
		}
	}
}
