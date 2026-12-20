package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"io"
	"net"
	"net/http"
	"os"
	"regexp"
	"time"
)

const principal = "tenant-a/customer-1/refund-agent"
const manifest = "refund.v1/order-1@1/integer-cents/commerce.v1"

type ledger struct {
	Version, Limit, Reserved int
	Ops                      map[string]operation
}
type request struct {
	Action, ID, Order string
	Amount            int
}
type event struct {
	State    string
	At       int64
	Revision int
}
type operation struct {
	Opaque                                  bool
	ID, Owner, Tool, Policy, Binding, State string
	Amount, Revision                        int
	Expires                                 int64
	Events                                  []event
}

func digest(v any) string { b, _ := json.Marshal(v); return fmt.Sprintf("%x", sha256.Sum256(b)) }
func (o *operation) mark(l *ledger, state string) {
	o.State = state
	o.Events = append(o.Events, event{state, time.Now().UnixNano(), l.Version})
	l.Ops[o.ID] = *o
}

var valid = regexp.MustCompile("^[a-z0-9-]{1,48}$")

type runtime struct {
	db    *store
	fault string
}

// Called under the claim transaction after identity and tool binding checks.
func deniedByPolicy(l *ledger, o *operation, amount int, exists bool, now int64) bool {
	return o.Revision != l.Version || o.Policy != digest([2]int{l.Version, l.Limit}) || amount > l.Limit || l.Reserved+amount > 10000 || exists && now >= o.Expires
}

func (rt runtime) run(role string, r request) (operation, error) {
	tool := digest(manifest)
	if rt.db.remote != nil {
		tool = digest(manifest + "/remote.v1")
	}
	denied := operation{State: "denied"}
	if role == "operator" && r.Action == "limit" && r.Amount >= 0 && r.Amount <= 10000 && r.ID == "" && r.Order == "" {
		out := operation{State: "updated"}
		err := rt.db.update("runtime", func(l *ledger) { l.Version++; l.Limit = r.Amount; out.Revision = l.Version })
		return out, err
	}
	if !valid.MatchString(r.ID) || r.Order != "order-1" || r.Amount < 1 || r.Amount > 10000 ||
		!(role == "operator" && r.Action == "approve" || role == "agent" && (r.Action == "refund" || r.Action == "recover")) {
		return denied, nil
	}
	out := denied
	dispatch, lookup := false, false
	err := rt.db.update("runtime", func(l *ledger) {
		o, exists := l.Ops[r.ID]
		if exists && (o.Amount != r.Amount || o.Owner != principal || o.Tool != tool) {
			return
		}
		if r.Action == "recover" {
			if !exists {
				return
			}
			out = o
			lookup = o.State == "dispatching" || o.State == "unknown"
			return
		}
		if !exists {
			if r.Action != "refund" {
				return
			}
			o = operation{Opaque: rt.fault == "opaque", ID: r.ID, Owner: principal, Tool: tool, Amount: r.Amount, Revision: l.Version, Policy: digest([2]int{l.Version, l.Limit})}
		} else if o.State != "waiting" && o.State != "approved" {
			if r.Action == "refund" {
				out = o
			}
			return
		}
		now := time.Now().Unix()
		switch {
		case deniedByPolicy(l, &o, r.Amount, exists, now):
			o.mark(l, "rejected")
		case l.Reserved+r.Amount > 500 && !exists:
			o.Expires = now + 300
			o.mark(l, "waiting")
		case r.Action == "approve":
			if o.State != "waiting" {
				return
			}
			o.Binding = digest([]any{o.Owner, o.ID, o.Tool, o.Amount, o.Policy, o.Expires})
			o.mark(l, "approved")
		case o.State == "waiting": // only the operator can advance this operation
		case l.Reserved+r.Amount > 500 && (o.State != "approved" || o.Binding != digest([]any{o.Owner, o.ID, o.Tool, o.Amount, o.Policy, o.Expires})):
			return
		default:
			l.Reserved += r.Amount
			o.mark(l, "dispatching")
			dispatch = true
		}
		out = o
	})
	if err != nil || (!dispatch && !lookup) {
		return out, err
	}

	// Merchant commit and acknowledgement are separate. A missing record never proves failure.
	confirmed := false
	if rt.db.remote != nil {
		confirmed = rt.db.remote.invoke(out, dispatch)
	} else if dispatch || !out.Opaque {
		err = rt.db.update("merchant", func(m *ledger) {
			existing, ok := m.Ops[r.ID]
			if dispatch && !ok {
				m.Ops[r.ID] = out
				existing = out
				ok = true
			}
			confirmed = ok && existing.Amount == out.Amount && existing.Owner == out.Owner && existing.Tool == out.Tool
		})
	}
	if dispatch && rt.fault == "crash" && err == nil {
		os.Exit(42)
	}
	if err != nil || dispatch && rt.fault != "" {
		confirmed = false
	}
	err = rt.db.update("runtime", func(l *ledger) {
		current := l.Ops[r.ID]
		if current.State == "dispatching" || current.State == "unknown" && confirmed {
			if confirmed {
				current.mark(l, "confirmed")
			} else {
				current.mark(l, "unknown")
			}
		}
		out = current
	})
	return out, err
}
func (rt runtime) handler(tokens map[string]string) http.HandlerFunc {
	return func(w http.ResponseWriter, h *http.Request) {
		role := tokens[h.Header.Get("Authorization")]
		if len(h.Header.Values("Authorization")) != 1 || role == "" || h.Method != "POST" || h.URL.Path != "/v1/refund" {
			http.Error(w, "denied", 403)
			return
		}
		raw, e := io.ReadAll(http.MaxBytesReader(w, h.Body, 1024))
		var r request
		if e != nil || json.Unmarshal(raw, &r) != nil {
			http.Error(w, "invalid", 400)
			return
		}
		canonical, _ := json.Marshal(r)
		if !bytes.Equal(raw, canonical) {
			http.Error(w, "noncanonical", 400)
			return
		}
		out, e := rt.run(role, r)
		if e != nil {
			http.Error(w, "storage unavailable, recover by ID", 503)
			return
		}
		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(out)
	}
}
func main() {
	tokens := map[string]string{}
	for _, role := range []string{"agent", "operator", "foreign"} {
		key := os.Getenv("CORDON_" + role)
		if len(key) < 32 || tokens["Bearer "+key] != "" {
			panic("distinct credentials required")
		}
		tokens["Bearer "+key] = role
	}
	db, e := open(os.Getenv("CORDON_DB"))
	if e != nil {
		panic("storage unavailable")
	}
	defer db.close()
	if addr := os.Getenv("CORDON_MERCHANT"); addr != "" {
		db.remote = &merchant{addr, os.Getenv("CORDON_MERCHANT_KEY")}
	}
	rt := runtime{db, os.Getenv("CORDON_FAULT")}
	server := http.Server{Addr: "127.0.0.1:" + os.Getenv("CORDON_PORT"), Handler: rt.handler(tokens), ReadTimeout: 3 * time.Second, WriteTimeout: 5 * time.Second, MaxHeaderBytes: 4096}
	listener, err := net.Listen("tcp", server.Addr)
	if err != nil {
		panic("bind failed")
	}
	fmt.Println(listener.Addr())
	if server.Serve(listener) != nil {
		panic("listener stopped")
	}
}
