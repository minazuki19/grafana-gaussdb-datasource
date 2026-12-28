package postgresql

import (
	"database/sql"
	pq "gitcode.com/opengauss/openGauss-connector-go-pq"
	"github.com/grafana/grafana-postgresql-datasource/pkg/postgresql/sqleng"
	"testing"
)

func TestApplyPoolConfig(t *testing.T) {
	c, err := pq.NewConnector("host=localhost sslmode=disable")
	if err != nil {
		t.Fatal(err)
	}
	db := sql.OpenDB(c)
	defer db.Close()
	for _, n := range []int{10, 0, -1} {
		applyPoolConfig(db, sqleng.JsonData{MaxOpenConns: n, ConnMaxLifetime: 30})
		if got := db.Stats().MaxOpenConnections; got != max(0, n) {
			t.Errorf("limit %d got %d", n, got)
		}
	}
}
