from databricks.sdk import WorkspaceClient

# Manual smoke check: importing or running this module submits a real Databricks job.
ws = WorkspaceClient()
job_trigger = ws.jobs.run_now(job_id=89413935481025)

print(job_trigger)