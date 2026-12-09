# Retail transformations with dbt

This project transforms six Bronze streaming tables in the `walmart` catalog. A source update timestamp drives incremental processing. A separate processing timestamp records when dbt loaded a row. See the [project overview](../README.md) for the source data and orchestration setup.

| Stage | Models and materialization | Design |
| --- | --- | --- |
| Bronze input | [Six declared sources](models/sources/sources.yml) | Databricks ingestion maintains one table per PostgreSQL entity. |
| Technical Silver | [Six incremental models](models/silver_t) | Each model uses the entity ID as its unique key, keeps the source columns and adds `processed_at`. |
| Business Silver | [silver_b_obt](models/silver_b/silver_b_obt.sql), table | An ordered list of relations, projections, aliases and join conditions generates a wide table starting from order lines. |
| Gold dimensions | [Five ephemeral projections](models/gold/ephemeral) and [five snapshots](snapshots) | Snapshots use entity update timestamps to track customer, employee, product, store and order history. Open versions use 9999-12-31 as the validity end date. |
| Gold fact | [fact_orders](models/gold/fact/fact_orders.sql), table | Projects identifiers, order totals, quantities, unit prices and line amounts at the grain produced by the OBT. |

## Run the transformation stages

Install dbt Core and the Databricks adapter using the [project dependencies](../pyproject.toml). In this directory, copy [profiles.yml.example](profiles.yml.example) to `profiles.yml`. Export the `DATABRICKS_*` variables referenced by that template in your shell. The compute identity needs read access to Bronze and write access to the target schemas.

```sh
dbt debug --profiles-dir .
dbt run --profiles-dir . --select silver_t
dbt test --profiles-dir . --select silver_t
dbt run --profiles-dir . --select silver_b
dbt test --profiles-dir . --select silver_b
dbt snapshot --profiles-dir .
dbt run --profiles-dir . --select fact_orders
```

Run technical Silver before business Silver. The OBT refers to fully qualified `walmart.silver_t` tables, so dbt cannot infer those upstream model dependencies from `ref()`. The [schema macro](macros/generate_schema_name.sql) preserves the configured layer names. The [project configuration](dbt_project.yml) writes local artifacts to `target_windows` by default and accepts a `WALMART_DBT_TARGET_PATH` override.

## Quality checks and interpretation

- **Incremental loads.** Each technical model accepts rows with `updated_timestamp > MAX(updated_timestamp)` in its destination. A late record at or below that watermark can be skipped. Updates in the source must advance the timestamp.
- **Test coverage.** [Column tests](models/silver_t/properties.yml) check order ID presence and uniqueness, product ID presence, and product ID uniqueness among rows with positive prices. The [OBT test](tests/test_obt.sql) issues a warning when an identifier is missing. It does not detect repeated lines. The DAG also invokes source freshness, but the source YAML currently defines no freshness thresholds.
- **Sales measures.** Joining staff by store repeats line measures for each matching employee. Even before joining employees, the order total repeats across the items of a multi-item order. Aggregate `line_amount` from unique order lines or `total_amount` from unique orders.
- **Order history.** [eph_orders](models/gold/ephemeral/eph_orders.sql) includes `order_item_id`, while [dim_orders](snapshots/dim_orders.yml) uses `order_id` as its snapshot key. Check for one input row per order before relying on order history.

To measure how many OBT rows represent the same source line, run this in Databricks SQL:

```sql
SELECT COUNT(*) AS obt_rows,
       COUNT(DISTINCT order_item_id) AS distinct_order_lines
FROM walmart.silver_b.silver_b_obt;
```
