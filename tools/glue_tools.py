from langchain.tools import tool
from services.aws_session import AWSSessionManager
from utils.logger import app_logger
from utils.helpers import build_markdown_table, format_datetime

def get_client(service_name="glue"):
    try:
        manager = AWSSessionManager.get_from_streamlit()
        if manager:
            return manager.get_client(service_name)
    except Exception:
        pass
    return AWSSessionManager().get_client(service_name)

@tool
def list_glue_jobs() -> str:
    """
    Lists all AWS Glue ETL jobs in the account.
    """
    app_logger.info("Tool execution: list_glue_jobs")
    try:
        client = get_client("glue")
        response = client.get_jobs()
        
        headers = ["Job Name", "Role", "Glue Version", "Last Modified"]
        rows = []
        
        for job in response.get("Jobs", []):
            name = job.get("Name")
            role = job.get("Role", "N/A")
            version = job.get("GlueVersion", "N/A")
            modified = format_datetime(job.get("LastModifiedOn"))
            rows.append([name, role, version, modified])
            
        if not rows:
            return "No Glue jobs found."
            
        return build_markdown_table(headers, rows)
    except Exception as e:
        app_logger.error("Error listing Glue jobs: %s", str(e))
        return f"Error listing Glue jobs: {str(e)}"

@tool
def get_glue_job_runs(job_name: str, limit: int = 5) -> str:
    """
    Fetches the run history of a specific Glue job, displaying the status, start time, and error details of each run.
    """
    app_logger.info("Tool execution: get_glue_job_runs (Job: %s)", job_name)
    try:
        client = get_client("glue")
        response = client.get_job_runs(JobName=job_name, MaxResults=limit)
        
        headers = ["Run ID", "State", "Started On", "Execution Time (s)", "Error Message"]
        rows = []
        
        for run in response.get("JobRuns", []):
            run_id = run.get("Id")
            state = run.get("JobRunState")
            started = format_datetime(run.get("StartedOn"))
            duration = run.get("ExecutionTime", 0)
            error = run.get("ErrorMessage", "N/A")
            
            # Shorten error message
            if error and len(error) > 80:
                error = error[:77] + "..."
                
            rows.append([run_id, state, started, duration, error])
            
        if not rows:
            return f"No run history found for Glue job: **{job_name}**."
            
        return build_markdown_table(headers, rows)
    except Exception as e:
        app_logger.error("Error listing Glue job runs for %s: %s", job_name, str(e))
        return f"Error getting Glue job runs: {str(e)}"

@tool
def get_glue_job_run_details(job_name: str, run_id: str) -> str:
    """
    Gets detailed information for a specific Glue job run, including execution logs and root failures if the job failed.
    """
    app_logger.info("Tool execution: get_glue_job_run_details (Job: %s, Run: %s)", job_name, run_id)
    try:
        client = get_client("glue")
        response = client.get_job_run(JobName=job_name, RunId=run_id)
        
        run = response.get("JobRun", {})
        if not run:
            return f"Job run **{run_id}** not found for Glue job **{job_name}**."
            
        state = run.get("JobRunState")
        started = format_datetime(run.get("StartedOn"))
        completed = format_datetime(run.get("CompletedOn"))
        duration = run.get("ExecutionTime", 0)
        error = run.get("ErrorMessage", "None")
        log_group = run.get("LogGroupName", "/aws-glue/jobs/output")
        
        details = (
            f"ℹ️ **Glue Job Run Details**\n"
            f"- **Job Name:** {job_name}\n"
            f"- **Run ID:** `{run_id}`\n"
            f"- **Status State:** {state}\n"
            f"- **Started On:** {started}\n"
            f"- **Completed On:** {completed}\n"
            f"- **Duration:** {duration} seconds\n"
            f"- **Log Group:** `{log_group}`\n\n"
            f"⚠️ **Error Message:**\n"
            f"```text\n"
            f"{error}\n"
            f"```"
        )
        return details
    except Exception as e:
        app_logger.error("Error getting Glue job run details: %s", str(e))
        return f"Error getting run details: {str(e)}"

@tool
def start_glue_job(job_name: str) -> str:
    """
    Triggers/Starts an execution run of the specified Glue job.
    """
    app_logger.info("Tool execution: start_glue_job (Job: %s)", job_name)
    try:
        client = get_client("glue")
        response = client.start_job_run(JobName=job_name)
        run_id = response.get("JobRunId")
        return f"Successfully started Glue job **{job_name}**. Started Run ID: `{run_id}`."
    except Exception as e:
        app_logger.error("Error starting Glue job %s: %s", job_name, str(e))
        return f"Error starting Glue job: {str(e)}"
