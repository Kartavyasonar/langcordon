package main

import (
	bolt "go.etcd.io/bbolt"
	"testing"
)

func TestSplit(t *testing.T) {
	rt := fixture(t)
	for i, id := range []string{"part-a", "part-b"} {
		o, e := rt.run("agent", request{"refund", id, "order-1", 300})
		if e != nil || o.State != []string{"confirmed", "waiting"}[i] {
			t.Fatalf("part %d: %s %v", i, o.State, e)
		}
	}
}
func TestDamagedState(t *testing.T) {
	for _, body := range []string{"null", "{}", `{"Version":2,"Reserved":0,"Ops":{}}`, "missing"} {
		t.Run(body, func(t *testing.T) {
			rt := fixture(t)
			if _, e := rt.run("operator", request{"limit", "", "", 0}); e != nil {
				t.Fatal(e)
			}
			if e := rt.db.local.Update(func(tx *bolt.Tx) error {
				b := tx.Bucket([]byte("v1"))
				if body == "missing" {
					return b.Delete([]byte("runtime"))
				}
				return b.Put([]byte("runtime"), []byte(body))
			}); e != nil {
				t.Fatal(e)
			}
			if o, e := rt.run("agent", request{"refund", "attempt", "order-1", 1}); e == nil {
				t.Fatalf("damaged ledger accepted: %s", o.State)
			}
		})
	}
}
