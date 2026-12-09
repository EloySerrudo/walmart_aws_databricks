from airflow.sdk import dag, task
from airflow.providers.standard.operators.bash import BashOperator
from airflow.providers.databricks.operators.databricks import DatabricksRunNowOperator
from airflow.timetables.trigger import CronTriggerTimetable
from pendulum import datetime

# The schedule bounds the practice run to a single afternoon in La Paz.
@dag(dag_id='orchestrate',
     start_date=datetime(2026, 12, 9, 12, 15, tz='America/La_Paz'),
     end_date=datetime(2026, 12, 9, 14, 14, 59, tz='America/La_Paz'),
     schedule=CronTriggerTimetable('0,15,30,45 * * * *', timezone='America/La_Paz'),
     catchup=False,
     max_active_runs=1)
def orchestrate():

    # The workspace job owns extraction. Wait for it to finish before dbt reads Bronze.
    ingest_cdc = DatabricksRunNowOperator(
        task_id='ingest_cdc',
        databricks_conn_id='databricks_default',
        job_id=89413935481025,
        wait_for_termination=True,
        deferrable=True,
        polling_period_seconds=10
    )

    @task.bash # These are the Nodes
    def clean_dbt():
        return "cd /opt/airflow/walmart_project && rm -rf target"

    @task.bash
    def source_freshness():
        # Manually set the working directory using the 'cd' command before running the dbt command
        return "cd /opt/airflow/walmart_project && dbt source freshness"

    silver_techinal = BashOperator(
        task_id='silver_technical',
        cwd='/opt/airflow/walmart_project',
        bash_command='dbt run --select silver_t'
    )

    silver_technical_tests = BashOperator(
        task_id='silver_technical_tests',
        cwd='/opt/airflow/walmart_project',
        bash_command='dbt test --select silver_t'
    )

    silver_business = BashOperator(
        task_id='silver_business',
        cwd='/opt/airflow/walmart_project',
        bash_command='dbt run --select silver_b'
    )

    silver_business_tests = BashOperator(
        task_id='silver_business_tests',
        cwd='/opt/airflow/walmart_project',
        bash_command='dbt test --select silver_b'
    )

    gold_dimensions = BashOperator(
        task_id='gold_dimensions',
        cwd='/opt/airflow/walmart_project',
        bash_command='dbt snapshot'
    )

    gold_facts = BashOperator(
        task_id='gold_facts',
        cwd='/opt/airflow/walmart_project',
        bash_command='dbt run --select fact_orders'
    )

    (ingest_cdc >> clean_dbt() >> source_freshness() >> silver_techinal 
     >> silver_technical_tests >> silver_business >> silver_business_tests 
     >> gold_dimensions >> gold_facts)

orchestrate_dag = orchestrate()