from databricks.sdk import WorkspaceClient

ws = WorkspaceClient()
job_trigger = ws.jobs.run_now(job_id=89413935481025)

print(job_trigger)