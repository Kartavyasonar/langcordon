package main

import (
	"crypto/rand"
	"fmt"
	"os"
	"testing"
)

func TestMigrationAndDrift(t *testing.T) {
	for _, backend := range []string{"file", "pg"} {
		t.Run(backend, func(t *testing.T) {
			dsn := ""
			if backend == "pg" {
				dsn = os.Getenv("TEST_PG")
				if dsn == "" {
					t.Skip("needs TEST_PG")
				}
			}
			t.Setenv("CORDON_POSTGRES", dsn)
			path := t.TempDir() + "/old"
			db, e := open(path)
			if e != nil {
				t.Fatal(e)
			}
			id := fmt.Sprintf("%x", rand.Text()[:12])
			// Original v1 structure, immutable tool version no longer installed.
			e = db.update("runtime", func(l *ledger) {
				o := operation{ID: id, Amount: 650, Owner: principal, Revision: l.Version, Tool: digest("retired"), Expires: 2000000000, Policy: digest([2]int{l.Version, l.Limit})}
				o.mark(l, "waiting")
			})
			db.close()
			if e != nil {
				t.Fatal(e)
			}
			db, e = open(path)
			if e != nil {
				t.Fatal(e)
			}
			defer db.close()
			rt := runtime{db, ""}
			o, e := rt.run("operator", request{"approve", id, "order-1", 650})
			if e != nil || o.State != "denied" {
				t.Fatal(o, e)
			}
		})
	}
}
