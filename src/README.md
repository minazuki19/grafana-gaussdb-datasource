# GaussDB (openGauss) data source

Use SQL to display openGauss data in Grafana tables, time series panels, and alerts. The plugin supports native openGauss SHA256 authentication.

## Connect

1. Go to **Connections → Data sources → Add data source** and select **GaussDB (openGauss)**.
2. Enter the host and port, database name, and credentials for a user with read access.
3. Choose the TLS mode required by your server. Use **verify-full** with a trusted CA when available.
4. Select **Save & test**.

Under **Additional settings**, **PostgreSQL compatibility level** controls the SQL functions offered by the query builder. The numbers refer to SQL compatibility, not the openGauss release.

Use **Response size limit** to cap the number of bytes returned per query. Leave it empty or enter zero for no limit. Grafana displays a warning if the result is truncated.

## Try a query

In **Explore**, select the data source, choose **Code** and **Table**, then run the following query.

```sql
SELECT current_database() AS database_name, current_user AS user_name;
```

See the [installation guide and time series examples](https://github.com/minazuki19/grafana-gaussdb-datasource#readme).
