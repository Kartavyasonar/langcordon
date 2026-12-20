package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

func BenchmarkComponents(b *testing.B) {
	o := operation{ID: "p", Amount: 100, Owner: principal, Revision: 1, Policy: digest([2]int{1, 1000}), Tool: digest(manifest)}
	l := initialLedger()
	b.Run("LivePolicyPredicate", func(b *testing.B) {
		for b.Loop() {
			if deniedByPolicy(&l, &o, 100, false, 1) {
				b.Fatal("unexpected deny")
			}
		}
	})
	b.Run("MerchantMap", func(b *testing.B) {
		counts := map[string]int{}
		for b.Loop() {
			counts[o.ID]++
		}
	})
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { _, _ = io.Copy(w, r.Body) }))
	defer server.Close()
	m := merchant{strings.TrimPrefix(server.URL, "http://"), strings.Repeat("k", 32)}
	b.Run("LoopbackEcho", func(b *testing.B) {
		for b.Loop() {
			if !m.invoke(o, true) {
				b.Fatal("echo")
			}
		}
	})
	for _, n := range []int{0, 100, 1000} {
		b.Run(fmt.Sprintf("Ledger%d", n), func(b *testing.B) {
			b.Setenv("CORDON_POSTGRES", "")
			db, e := open(b.TempDir() + "/profile")
			if e != nil {
				b.Fatal(e)
			}
			defer db.close()
			var raw []byte
			if e = db.update("runtime", func(current *ledger) {
				for i := range n {
					r := o
					r.ID = fmt.Sprint(i)
					r.mark(current, "rejected")
				}
				raw, _ = json.Marshal(current)
			}); e != nil {
				b.Fatal(e)
			}
			b.Run("Codec", func(b *testing.B) {
				for b.Loop() {
					var x ledger
					if json.Unmarshal(raw, &x) != nil {
						b.Fatal("decode")
					}
					check, _ := json.Marshal(x)
					if !bytes.Equal(raw, check) {
						b.Fatal("canonical")
					}
					_, _ = json.Marshal(x)
				}
			})
			b.Run("BoltUpdateWithCodec", func(b *testing.B) {
				for b.Loop() {
					if e := db.update("runtime", func(*ledger) {}); e != nil {
						b.Fatal(e)
					}
				}
			})
		})
	}
}
