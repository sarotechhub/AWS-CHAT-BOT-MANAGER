from langchain.tools import tool
from services.aws_session import AWSSessionManager
from utils.logger import app_logger
from utils.helpers import build_markdown_table, format_datetime

def get_client(service_name="stepfunctions"):
    try:
        manager = AWSSessionManager.get_from_streamlit()
        if manager:
            return manager.get_client(service_name)
    except Exception:
        pass
    return AWSSessionManager().get_client(service_name)

@tool
def list_state_machines() -> str:
    """
    Lists all Step Function State Machines in the account.
    """
    app_logger.info("Tool execution: list_state_machines")
    try:
        client = get_client("stepfunctions")
        response = client.list_state_machines()
        
        headers = ["Name", "ARN", "Type", "Creation Date"]
        rows = []
        
        for sm in response.get("stateMachines", []):
            name = sm.get("name")
            arn = sm.get("stateMachineArn")
            sm_type = sm.get("type", "STANDARD")
            created = format_datetime(sm.get("creationDate"))
            rows.append([name, arn, sm_type, created])
            
        if not rows:
            return "No Step Function State Machines found."
            
        return build_markdown_table(headers, rows)
    except Exception as e:
        app_logger.error("Error listing state machines: %s", str(e))
        return f"Error listing state machines: {str(e)}"

@tool
def get_stepfunction_executions(state_machine_arn: str, limit: int = 5) -> str:
    """
    Lists recent execution runs of a specific State Machine.
    """
    app_logger.info("Tool execution: get_stepfunction_executions (ARN: %s)", state_machine_arn)
    try:
        client = get_client("stepfunctions")
        response = client.list_executions(
            stateMachineArn=state_machine_arn,
            maxResults=limit
        )
        
        headers = ["Execution Name", "Status", "Start Date", "Stop Date"]
        rows = []
        
        for execution in response.get("executions", []):
            name = execution.get("name")
            status = execution.get("status")
            started = format_datetime(execution.get("startDate"))
            stopped = format_datetime(execution.get("stopDate"))
            rows.append([name, status, started, stopped])
            
        if not rows:
            return f"No executions found for state machine **{state_machine_arn}**."
            
        return build_markdown_table(headers, rows)
    except Exception as e:
        app_logger.error("Error getting executions for state machine %s: %s", state_machine_arn, str(e))
        return f"Error getting execution history: {str(e)}"

@tool
def get_stepfunction_failed_executions(state_machine_arn: str, limit: int = 5) -> str:
    """
    Lists recent FAILED execution runs of a State Machine, showing the failure cause if available.
    """
    app_logger.info("Tool execution: get_stepfunction_failed_executions (ARN: %s)", state_machine_arn)
    try:
        client = get_client("stepfunctions")
        # List executions with FAILED status
        response = client.list_executions(
            stateMachineArn=state_machine_arn,
            statusFilter='FAILED',
            maxResults=limit
        )
        
        headers = ["Execution ARN", "Status", "Start Date", "Failure Details"]
        rows = []
        
        for execution in response.get("executions", []):
            exec_arn = execution.get("executionArn")
            started = format_datetime(execution.get("startDate"))
            
            # Fetch execution description to get the exact error details
            try:
                desc = client.describe_execution(executionArn=exec_arn)
                # Grab error/cause if present
                error = desc.get("error", "N/A")
                cause = desc.get("cause", "N/A")
                
                # Truncate details
                details = f"Error: {error} | Cause: {cause}"
                if len(details) > 80:
                    details = details[:77] + "..."
            except Exception:
                details = "Could not fetch details"
                
            rows.append([exec_arn, "FAILED", started, details])
            
        if not rows:
            return f"No failed execution runs found for state machine **{state_machine_arn}**."
            
        return build_markdown_table(headers, rows)
    except Exception as e:
        app_logger.error("Error searching failed executions for %s: %s", state_machine_arn, str(e))
        return f"Error finding failed executions: {str(e)}"
