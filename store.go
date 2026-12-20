package main

import (
	"bytes"
	"database/sql"
	_ "embed"
	"encoding/json"
	"errors"
	_ "github.com/lib/pq"
	bolt "go.etcd.io/bbolt"
	"os"
	"time"
)

//go:embed limit.json
var releaseLimit []byte

func initialLedger() ledger {
	var n int
	if json.Unmarshal(releaseLimit, &n) != nil || n < 0 || n > 10000 {
		panic("invalid release limit")
	}
	return ledger{Version: 1, Limit: n, Ops: map[string]operation{}}
}

type store struct {
	remote *merchant
	local  *bolt.DB
	pg     *sql.DB
}

func open(path string) (*store, error) {
	if dsn := os.Getenv("CORDON_POSTGRES"); dsn != "" {
		db, e := sql.Open("postgres", dsn)
		if e != nil {
			return nil, e
		}
		s := &store{pg: db}
		e = s.bootstrap()
		if e != nil {
			db.Close()
		}
		return s, e
	}
	db, e := bolt.Open(path, 0600, &bolt.Options{Timeout: time.Second})
	if e != nil {
		return nil, e
	}
	s := &store{local: db}
	e = s.bootstrap()
	if e != nil {
		db.Close()
	}
	return s, e
}

// Only an absent table or bucket denotes a new installation. Missing rows are corruption.
func (s *store) bootstrap() error {
	initial, _ := json.Marshal(initialLedger())
	if s.pg != nil {
		tx, e := s.pg.Begin()
		if e != nil {
			return e
		}
		defer tx.Rollback()
		if _, e = tx.Exec("SELECT pg_advisory_xact_lock(182903)"); e != nil {
			return e
		}
		var fresh bool
		if e = tx.QueryRow("SELECT to_regclass('cordon_v1') IS NULL").Scan(&fresh); e != nil {
			return e
		}
		if fresh {
			if _, e = tx.Exec("CREATE TABLE cordon_v1 (name text PRIMARY KEY, body bytea NOT NULL)"); e != nil {
				return e
			}
			if _, e = tx.Exec("INSERT INTO cordon_v1 VALUES ('runtime',$1),('merchant',$1)", initial); e != nil {
				return e
			}
		}
		return tx.Commit()
	}
	return s.local.Update(func(tx *bolt.Tx) error {
		if tx.Bucket([]byte("v1")) != nil {
			return nil
		}
		b, e := tx.CreateBucket([]byte("v1"))
		if e != nil {
			return e
		}
		if e = b.Put([]byte("runtime"), initial); e != nil {
			return e
		}
		return b.Put([]byte("merchant"), initial)
	})
}
func (s *store) close() {
	if s.pg != nil {
		s.pg.Close()
	} else {
		s.local.Close()
	}
}

// Each update covers exactly one consistency domain. Never call the merchant inside a claim transaction.
func (s *store) update(name string, change func(*ledger)) error {
	edit := func(raw []byte) ([]byte, error) {
		var l ledger
		bad := errors.New("invalid ledger")
		if json.Unmarshal(raw, &l) != nil || l.Version < 1 || l.Ops == nil || l.Limit < 0 || l.Limit > 10000 || l.Reserved < 0 || l.Reserved > 10000 {
			return nil, bad
		}
		canonical, _ := json.Marshal(l)
		if !bytes.Equal(raw, canonical) {
			return nil, bad
		}
		if name == "runtime" {
			total := 0
			for id, o := range l.Ops {
				if id != o.ID || !valid.MatchString(id) || o.Owner != principal || o.Amount < 1 || o.Amount > 10000 || len(o.Events) == 0 || o.Events[len(o.Events)-1].State != o.State {
					return nil, bad
				}
				switch o.State {
				case "confirmed", "dispatching", "unknown":
					total += o.Amount
				case "waiting", "approved", "rejected":
				default:
					return nil, bad
				}
			}
			if total != l.Reserved {
				return nil, bad
			}
		}
		change(&l)
		return json.Marshal(l)
	}
	if s.pg != nil {
		tx, e := s.pg.Begin()
		if e != nil {
			return e
		}
		defer tx.Rollback()
		var raw []byte
		if e = tx.QueryRow("SELECT body FROM cordon_v1 WHERE name=$1 FOR UPDATE", name).Scan(&raw); e != nil {
			return e
		}
		next, e := edit(raw)
		if e != nil {
			return e
		}
		if _, e = tx.Exec("UPDATE cordon_v1 SET body=$2 WHERE name=$1", name, next); e != nil {
			return e
		}
		return tx.Commit()
	}
	return s.local.Update(func(tx *bolt.Tx) error {
		b, e := tx.CreateBucketIfNotExists([]byte("v1"))
		if e != nil {
			return e
		}
		key := []byte(name)
		raw, e := edit(b.Get(key))
		if e != nil {
			return e
		}
		return b.Put(key, raw)
	})
}
