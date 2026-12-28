package postgresql

import (
	"strings"
	"testing"

	"database/sql"

	"github.com/grafana/sqlds/v5/pool"
)

func skipIntegrationTestInShortMode(t testing.TB) {
	t.Helper()
	if !strings.HasPrefix(t.Name(), "TestIntegration") {
		t.Fatal("test is not an integration test")
	}
	if testing.Short() {
		t.Skip("skipping integration test in short mode")
	}
}

// sharedPool returns the pool for the zero key, which stays open until pools closes.
func sharedPool(t testing.TB, pools *pool.Manager[struct{}, *sql.DB]) *sql.DB {
	t.Helper()
	var p *sql.DB
	if err := pools.With(t.Context(), struct{}{}, func(shared *sql.DB) error {
		p = shared
		return nil
	}); err != nil {
		t.Fatalf("open the shared pool: %v", err)
	}
	return p
}
