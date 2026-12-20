package main

import (
	"crypto/rand"
	"fmt"
	"os"
	"testing"
)

func TestPGRestart(t *testing.T) {
	dsn := os.Getenv("TEST_PG")
	if dsn == "" {
		t.Skip("needs disposable TEST_PG")
	}
	t.Setenv("CORDON_POSTGRES", dsn)
	id := fmt.Sprintf("%x", rand.Text()[:16])
	for _, step := range []struct{ action, want string }{{"refund", "unknown"}, {"recover", "confirmed"}} {
		db, e := open("")
		if e != nil {
			t.Fatal(e)
		}
		rt := runtime{db, "lost"}
		o, e := rt.run("agent", request{step.action, id, "order-1", 1})
		db.close()
		if e != nil || o.State != step.want {
			t.Fatal(o, e)
		}
	}
}
