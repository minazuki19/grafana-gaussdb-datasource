# GaussDB data source for Grafana

Query openGauss from Grafana using SQL, build time series and table panels, and use query results in alerts. This community plugin combines the [Grafana PostgreSQL query editor](https://github.com/grafana/grafana-postgresql-datasource) with the [openGauss Go driver](https://gitcode.com/opengauss/openGauss-connector-go-pq) for native SHA256 authentication.

Plugin versions follow the [upstream PostgreSQL plugin releases](https://github.com/grafana/grafana-postgresql-datasource/releases). The Grafana server version is listed separately below.

## Requirements

- Grafana 12.3 or later, with permission to install backend plugins.
- A database reachable from the Grafana server and a user with read access to the tables you want to query.

Tested with Grafana Enterprise 13.3.4 and openGauss Lite 6.0.0. Compatibility with managed GaussDB editions has not been verified.

## Installation

1. Download the ZIP for the **Grafana server's** operating system and CPU from [Releases](https://github.com/minazuki19/grafana-gaussdb-datasource/releases). The ZIP without a platform suffix includes all supported backends. If no release is available, see [Build from source](#build-from-source).
2. Extract the ZIP into Grafana's plugins directory. Check that `minazuki19-gaussdb-datasource/plugin.json` is directly under that directory and that the backend binary is executable.
3. For an unsigned build you trust, add the plugin ID to the existing allowlist in `grafana.ini`. Keep any other IDs already listed.

   ```ini
   [plugins]
   allow_loading_unsigned_plugins = minazuki19-gaussdb-datasource
   ```

4. Restart Grafana.

## Connect to a database

1. Open **Connections → Data sources → Add data source** and select **GaussDB (openGauss)**.
2. Enter the host and port, database name, username, and password.
3. Set TLS to match your server. Use **verify-full** with a trusted CA when available. The driver uses standard PostgreSQL TLS negotiation.
4. Select **Save & test**.

## Try a query

In **Explore**, select the new data source, switch to **Code** mode, and set **Format** to **Table**. Run this query to check the connection and database identity.

```sql
SELECT current_database() AS database_name, current_user AS user_name, 42 AS value;
```

For a time series panel, choose **Time series** and replace the example table and columns with your own. The time filter follows the dashboard time picker.

```sql
SELECT recorded_at AS "time", temperature
FROM readings
WHERE $__timeFilter(recorded_at)
ORDER BY recorded_at;
```

Pass a column name to `$__timeFilter`. For a calculated timestamp, give the expression an alias in a subquery and pass that alias to the macro.

## Migrating from an earlier plugin ID

Grafana treats this plugin as a separate data source. Keep the old plugin installed while you test the new connection. Update provisioned data source types to `minazuki19-gaussdb-datasource` and check dashboard and alert references before removing the old plugin.

## Build from source

Use the Node.js version in `.nvmrc`, the Go version in `go.mod`, and [Mage](https://magefile.org/). For Linux AMD64 and ARM64, run the following from the repository root.

```sh
bash scripts/version.sh
npm ci
npm run build
mage LinuxAMD64 LinuxARM64
```

Copy the contents of `dist/` into the `minazuki19-gaussdb-datasource` subdirectory of Grafana's plugins directory, then follow steps 3 and 4 above.

## License

[AGPL-3.0](LICENSE)
