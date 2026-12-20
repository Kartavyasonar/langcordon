package main

import (
	"crypto/rand"
	"fmt"
	"os"
	"sync"
	"testing"
)

func TestPGWorkers(t *testing.T) {
	dsn := os.Getenv("TEST_PG")
	if dsn == "" {
		t.Skip("needs TEST_PG")
	}
	t.Setenv("CORDON_POSTGRES", dsn)
	db, e := open("")
	if e != nil {
		t.Fatal(e)
	}
	defer db.close()
	rt := runtime{db, "lost"}
	id := fmt.Sprintf("%x", rand.Text()[:16])
	var wg sync.WaitGroup
	for _, action := range []string{"refund", "recover"} {
		for range 8 {
			wg.Go(func() {
				o, e := rt.run("agent", request{action, id, "order-1", 1})
				if e != nil || action == "recover" && o.State != "confirmed" {
					t.Error(o, e)
				}
			})
		}
		wg.Wait()
	}
	if e = db.update("runtime", func(l *ledger) {
		if len(l.Ops[id].Events) != 3 {
			t.Error("stale transition")
		}
	}); e != nil {
		t.Fatal(e)
	}
	tx, e := db.pg.Begin()
	if e != nil {
		t.Fatal(e)
	}
	if _, e = tx.Exec("UPDATE cordon_v1 SET body='{}' WHERE name='runtime'"); e != nil {
		t.Fatal(e)
	}
	if e = tx.Rollback(); e != nil {
		t.Fatal(e)
	}
	if e = db.update("runtime", func(l *ledger) {
		if l.Ops[id].State != "confirmed" {
			t.Error("lost state")
		}
	}); e != nil {
		t.Fatal(e)
	}
	stage := os.Getenv("PG_STAGE")
	if stage != "" {
		action, want := "refund", "unknown"
		if stage == "after" {
			action, want = "recover", "confirmed"
		}
		o, e := rt.run("agent", request{action, "restart", "order-1", 1})
		if e != nil || o.State != want {
			t.Fatal(o, e)
		}
	}
}
