import json
import time
from langchain.tools import tool
from services.aws_session import AWSSessionManager
from utils.logger import app_logger
from utils.helpers import build_markdown_table, format_datetime

def get_client(service_name="lambda"):
    try:
        manager = AWSSessionManager.get_from_streamlit()
        if manager:
            return manager.get_client(service_name)
    except Exception:
        pass
    return AWSSessionManager().get_client(service_name)

@tool
def list_lambda_functions() -> str:
    """
    Lists all Lambda functions in the current region.
    """
    app_logger.info("Tool execution: list_lambda_functions")
    try:
        client = get_client("lambda")
        response = client.list_functions()
        
        headers = ["Function Name", "Runtime", "Handler", "Last Modified", "Timeout (s)"]
        rows = []
        
        for f in response.get("Functions", []):
            name = f.get("FunctionName")
            runtime = f.get("Runtime", "N/A")
            handler = f.get("Handler", "N/A")
            last_modified = f.get("LastModified", "N/A")
            timeout = f.get("Timeout", "N/A")
            rows.append([name, runtime, handler, last_modified, timeout])
            
        if not rows:
            return "No Lambda functions found in this region."
            
        return build_markdown_table(headers, rows)
    except Exception as e:
        app_logger.error("Error listing Lambda functions: %s", str(e))
        return f"Error listing Lambda functions: {str(e)}"

@tool
def invoke_lambda_function(function_name: str, payload_json: str = None) -> str:
    """
    Invokes a Lambda function synchronously. Accepts an optional JSON payload string.
    """
    app_logger.info("Tool execution: invoke_lambda_function (Function: %s)", function_name)
    
    payload_bytes = b''
    if payload_json:
        try:
            # Parse payload to ensure it is valid JSON
            json.loads(payload_json)
            payload_bytes = payload_json.encode('utf-8')
        except json.JSONDecodeError as e:
            return f"Error: Invalid payload JSON: {str(e)}"
            
    try:
        client = get_client("lambda")
        response = client.invoke(
            FunctionName=function_name,
            InvocationType='RequestResponse',
            Payload=payload_bytes
        )
        
        status_code = response.get('StatusCode')
        response_payload = response.get('Payload').read().decode('utf-8')
        
        # Check for function error
        function_error = response.get('FunctionError')
        error_suffix = f"\n⚠️ **Function Error:** {function_error}" if function_error else ""
        
        return (
            f"🟢 **Invocation Status:** {status_code}{error_suffix}\n"
            f"**Response payload:**\n"
            f"```json\n{response_payload}\n```"
        )
    except Exception as e:
        app_logger.error("Error invoking Lambda function %s: %s", function_name, str(e))
        return f"Error invoking Lambda function: {str(e)}"

@tool
def restart_lambda_function(function_name: str) -> str:
    """
    Simulates a restart of the Lambda function by updating a environment configuration trigger.
    Forces cold start execution.
    """
    app_logger.info("Tool execution: restart_lambda_function (Function: %s)", function_name)
    try:
        client = get_client("lambda")
        
        # Get existing configuration
        config = client.get_function_configuration(FunctionName=function_name)
        existing_env = config.get("Environment", {}).get("Variables", {})
        
        # Update/insert restart timestamp env var
        existing_env["LAST_RESTARTED_BY_AI"] = str(int(time.time()))
        
        client.update_function_configuration(
            FunctionName=function_name,
            Environment={"Variables": existing_env}
        )
        
        return f"Successfully updated configuration to trigger cold-start restart for Lambda function: **{function_name}**."
    except Exception as e:
        app_logger.error("Error restarting Lambda function %s: %s", function_name, str(e))
        return f"Error restarting Lambda function: {str(e)}"

@tool
def get_lambda_logs(function_name: str, limit: int = 15) -> str:
    """
    Retrieves the latest execution logs from CloudWatch logs for the specified Lambda function.
    """
    app_logger.info("Tool execution: get_lambda_logs (Function: %s)", function_name)
    log_group_name = f"/aws/lambda/{function_name}"
    try:
        # We can dynamically use the cloudwatch logs client
        logs_client = get_client("logs")
        
        # Find latest log stream
        streams = logs_client.describe_log_streams(
            logGroupName=log_group_name,
            orderBy='LastEventTime',
            descending=True,
            limit=1
        )
        
        log_streams = streams.get("logStreams", [])
        if not log_streams:
            return f"No log streams found for function: **{function_name}** (Log Group: {log_group_name})."
            
        latest_stream = log_streams[0].get("logStreamName")
        
        # Get events
        events_resp = logs_client.get_log_events(
            logGroupName=log_group_name,
            logStreamName=latest_stream,
            limit=limit,
            startFromHead=False
        )
        
        events = events_resp.get("events", [])
        if not events:
            return f"No log events found in latest stream **{latest_stream}**."
            
        log_lines = []
        for event in events:
            timestamp = format_datetime(time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(event['timestamp']/1000.0)))
            message = event['message'].strip()
            log_lines.append(f"[{timestamp}] {message}")
            
        return (
            f"📰 **Log Stream:** `{latest_stream}`\n"
            f"```text\n" + "\n".join(log_lines) + "\n```"
        )
    except logs_client.exceptions.ResourceNotFoundException:
        return f"CloudWatch Log Group `{log_group_name}` not found. Has the function executed at least once?"
    except Exception as e:
        app_logger.error("Error fetching logs for Lambda %s: %s", function_name, str(e))
        return f"Error fetching Lambda logs: {str(e)}"
