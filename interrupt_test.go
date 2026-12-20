package main

import (
	"database/sql"
	"os"
	"testing"
	"time"
)

// The disposable-cluster harness stops Postgres while this transaction is open.
func TestInterruptedWrite(t *testing.T) {
	marker := os.Getenv("PG_READY")
	if marker == "" || os.Getenv("TEST_PG") == "" {
		t.Skip("dedicated cluster only")
	}
	db, e := sql.Open("postgres", os.Getenv("TEST_PG"))
	if e != nil {
		t.Fatal(e)
	}
	defer db.Close()
	tx, e := db.Begin()
	if e != nil {
		t.Fatal(e)
	}
	defer tx.Rollback()
	if _, e = tx.Exec("UPDATE cordon_v1 SET body='{}' WHERE name='runtime'"); e != nil {
		t.Fatal(e)
	}
	f, e := os.OpenFile(marker, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	if e != nil {
		t.Fatal(e)
	}
	if e = f.Close(); e != nil {
		t.Fatal(e)
	}
	deadline := time.Now().Add(45 * time.Second)
	for time.Now().Before(deadline) {
		if _, e = tx.Exec("SELECT 1"); e != nil {
			return
		}
		time.Sleep(100 * time.Millisecond)
	}
	t.Fatal("transaction never interrupted")
}
