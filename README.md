# Walmart retail data pipeline

This project follows a retail order from a PostgreSQL transaction database to analytical tables in Databricks. The practice dataset contains 10,000 orders and 30,021 order lines across 25 stores. The distinction between an order, an order line and an employee assigned to a store matters throughout the pipeline, particularly when aggregating sales.

## Architecture

```mermaid
flowchart LR
    CSV[Six local CSVs] --> Neon[Neon PostgreSQL: raw]
    Neon -->|Query based capture| Bronze[Databricks: walmart.bronze]
    Bronze -->|dbt incremental models| Silver[Silver technical tables]
    Silver -->|Jinja-generated joins| OBT[Silver business OBT]
    OBT --> Fact[Gold fact_orders]
    OBT -->|Ephemeral projections| History[Five Gold dimension snapshots]
```

Databricks connection `walmart_conn` and pipeline `ingest_walmart` were configured in the workspace. The [Airflow DAG](dags/orchestrate.py) invokes an existing Databricks job, waits for completion, then runs the dbt stages in sequence. The source used for this exercise was Neon on AWS in São Paulo. The CSV bootstrap reads local files.

## Reproduce the source database

1. In Neon, create or select a practice database named `walmart_db`. Use a fresh database or branch where the six target tables do not yet exist. The connecting role needs permission to create the schema and tables.
2. Open a terminal in the directory containing this README. Configure `psql` with the direct host and role from the Neon **Connect** dialog (`PGHOST`, `PGUSER`, `PGSSLMODE=require`). Supply the password at the prompt.
3. Run the command below. The [bootstrap](walmart_dataset/neon/bootstrap.psql) creates the `raw` schema, includes the [original table definitions](walmart_dataset/ddl/walmart_schema.sql) and loads the [six CSVs](walmart_dataset/data) using client-side `\copy`. It stops on the first error. An existing target table causes creation to fail and the transaction to roll back.

```sh
psql -X -W -d walmart_db -f walmart_dataset/neon/bootstrap.psql
```

Compare the printed row counts with the reference dataset.

| Source table | Rows | Source table | Rows |
| --- | ---: | --- | ---: |
| customers | 2,000 | employees | 250 |
| stores | 25 | orders | 10,000 |
| products | 500 | order_items | 30,021 |

## From Neon to Databricks

Use a PostgreSQL connection with read access to the six tables in `walmart_db.raw`. In the Databricks ingestion wizard, choose **Query based capture**, select those tables and set the destination to `walmart.bronze`. Run the pipeline and compare the destination counts with the table above. The [dbt guide](transform/README.md) covers incremental processing, the business model, snapshots and quality checks.

## Local orchestration

The [Compose stack](docker-compose.yaml) runs Airflow with Celery, Redis and a separate PostgreSQL database for Airflow metadata. The [Dockerfile](Dockerfile) installs dbt and the Databricks provider into the Airflow image. To reproduce the practice setup:

1. Copy [.env.example](.env.example) to a local `.env`. Supply the Databricks credentials and HTTP path, a Fernet key, JWT secret and local Airflow administrator password. Copy [the dbt profile template](transform/profiles.yml.example) to `transform/profiles.yml`.
2. From this directory, run `docker compose build`, then `docker compose up airflow-init`. After initialization succeeds, run `docker compose up -d`.
3. Configure the Airflow connection `databricks_default` for your workspace. The DAG references a workspace-specific job ID. For another deployment, point it at the job that runs your ingestion pipeline.
4. The DAG starts paused. Its scheduled demonstration window is December 9, 2026, from 12:15 to 14:14:59 in La Paz, with quarter-hour triggers and one active run at a time. Select a suitable window for scheduled runs in your environment.

## Reading the analytical output

[The business model](transform/models/silver_b/silver_b_obt.sql) joins employees through the order's store. In the supplied CSVs, joining order lines to orders and then to store employees expands 30,021 lines to 300,513 rows. An employee on one of these rows identifies a store staff member. The source has no field identifying who handled the sale. Summing the Gold fact as written would overstate revenue. Use the technical order lines for line-level sales until the fact grain is resolved.
