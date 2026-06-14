import json
import time
from datetime import datetime, timedelta
from typing import List
from langchain.tools import tool
from services.aws_session import AWSSessionManager
from utils.logger import app_logger
from utils.helpers import build_markdown_table, format_datetime

def get_client(service_name="logs"):
    try:
        manager = AWSSessionManager.get_from_streamlit()
        if manager:
            return manager.get_client(service_name)
    except Exception:
        pass
    return AWSSessionManager().get_client(service_name)

@tool
def list_log_groups() -> str:
    """
    Lists the CloudWatch Log Groups available in this region.
    """
    app_logger.info("Tool execution: list_log_groups")
    try:
        client = get_client("logs")
        response = client.describe_log_groups()
        
        headers = ["Log Group Name", "Stored Bytes", "Creation Time"]
        rows = []
        
        for g in response.get("logGroups", []):
            name = g.get("logGroupName")
            bytes_stored = g.get("storedBytes", 0)
            created = format_datetime(time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(g.get('creationTime')/1000.0)))
            rows.append([name, bytes_stored, created])
            
        if not rows:
            return "No CloudWatch Log Groups found."
            
        return build_markdown_table(headers, rows)
    except Exception as e:
        app_logger.error("Error listing log groups: %s", str(e))
        return f"Error listing log groups: {str(e)}"

@tool
def get_log_events(log_group_name: str, log_stream_name: str = None, limit: int = 30) -> str:
    """
    Fetches the log events from the specified CloudWatch Log Group and optionally a Log Stream.
    If no log stream is provided, it retrieves events from the newest log stream.
    """
    app_logger.info("Tool execution: get_log_events (Group: %s, Stream: %s)", log_group_name, log_stream_name)
    try:
        client = get_client("logs")
        
        stream = log_stream_name
        if not stream:
            # Describe streams ordered by last event time descending
            streams = client.describe_log_streams(
                logGroupName=log_group_name,
                orderBy='LastEventTime',
                descending=True,
                limit=1
            )
            log_streams = streams.get("logStreams", [])
            if not log_streams:
                return f"No log streams found for group: **{log_group_name}**."
            stream = log_streams[0].get("logStreamName")
            
        response = client.get_log_events(
            logGroupName=log_group_name,
            logStreamName=stream,
            limit=limit,
            startFromHead=False
        )
        
        events = response.get("events", [])
        if not events:
            return f"No log events found in group `{log_group_name}` stream `{stream}`."
            
        lines = []
        for e in events:
            timestamp = time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(e['timestamp']/1000.0))
            lines.append(f"[{timestamp}] {e['message'].strip()}")
            
        return (
            f"📰 **Log Stream:** `{stream}`\n"
            f"```text\n" + "\n".join(lines) + "\n```"
        )
    except Exception as e:
        app_logger.error("Error getting log events for %s: %s", log_group_name, str(e))
        return f"Error fetching logs: {str(e)}"

@tool
def analyze_cloudwatch_errors(log_group_name: str, hours_back: int = 24) -> str:
    """
    Scans the CloudWatch Log Group for errors, exceptions, or failures in the last X hours.
    Returns a summarized report of issues detected.
    """
    app_logger.info("Tool execution: analyze_cloudwatch_errors (Group: %s, Hours back: %d)", log_group_name, hours_back)
    try:
        client = get_client("logs")
        
        # Use FilterLogEvents API to query log group directly for error keywords
        start_time = int((datetime.utcnow() - timedelta(hours=hours_back)).timestamp() * 1000)
        
        # Combined filter pattern
        filter_pattern = '?ERROR ?Error ?Exception ?failed ?FAIL ?CRITICAL ?Exception'
        
        response = client.filter_log_events(
            logGroupName=log_group_name,
            filterPattern=filter_pattern,
            startTime=start_time,
            limit=50
        )
        
        events = response.get("events", [])
        if not events:
            return f"No error events matching pattern detected in **{log_group_name}** over the last {hours_back} hours."
            
        headers = ["Time", "Log Stream", "Message (Truncated)"]
        rows = []
        
        for e in events:
            t = time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(e['timestamp']/1000.0))
            stream = e.get("logStreamName", "N/A")
            message = e.get("message", "").strip()
            
            # Shorten messages for neat tables
            if len(message) > 150:
                message = message[:147] + "..."
            rows.append([t, stream, message])
            
        table = build_markdown_table(headers, rows)
        
        summary = (
            f"🔍 **CloudWatch Error Analysis Report**\n"
            f"- **Log Group:** `{log_group_name}`\n"
            f"- **Time Window:** Last {hours_back} hours\n"
            f"- **Detected Errors/Failures:** {len(events)}\n\n"
            f"{table}\n\n"
            f"💡 *Tip: You can ask the assistant to explain a specific error message or investigate a log stream in detail.*"
        )
        return summary
    except Exception as e:
        app_logger.error("Error analyzing cloudwatch logs for %s: %s", log_group_name, str(e))
        return f"Error performing log analysis: {str(e)}"

@tool
def get_cloudwatch_metrics(namespace: str, metric_name: str, dimension_name: str, dimension_value: str, hours_back: int = 6) -> str:
    """
    Fetches the metric statistics (Average value) from CloudWatch for the specified resource dimension.
    E.g. namespace='AWS/EC2', metric_name='CPUUtilization', dimension_name='InstanceId', dimension_value='i-12345'
    """
    app_logger.info("Tool execution: get_cloudwatch_metrics (Metric: %s, Resource: %s)", metric_name, dimension_value)
    try:
        cw_client = get_client("cloudwatch")
        
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=hours_back)
        
        response = cw_client.get_metric_statistics(
            Namespace=namespace,
            MetricName=metric_name,
            Dimensions=[{
                'Name': dimension_name,
                'Value': dimension_value
            }],
            StartTime=start_time,
            EndTime=end_time,
            Period=300, # 5 min intervals
            Statistics=['Average']
        )
        
        datapoints = response.get("Datapoints", [])
        if not datapoints:
            return f"No metrics datapoints found for **{metric_name}** on resource **{dimension_value}** in the last {hours_back} hours."
            
        # Sort datapoints by time
        datapoints = sorted(datapoints, key=lambda x: x['Timestamp'])
        
        headers = ["Timestamp (UTC)", "Value"]
        rows = []
        
        # Grab up to last 15 datapoints for summary representation
        for dp in datapoints[-15:]:
            t = dp['Timestamp'].strftime('%Y-%m-%d %H:%M:%S')
            val = round(dp['Average'], 2)
            rows.append([t, val])
            
        table = build_markdown_table(headers, rows)
        
        return (
            f"📈 **Metric statistics for {namespace}/{metric_name}**\n"
            f"- **Resource:** `{dimension_name}={dimension_value}`\n"
            f"- **Stat Period:** Last {hours_back} hours (5-min aggregations)\n\n"
            f"{table}"
        )
    except Exception as e:
        app_logger.error("Error fetching metric %s: %s", metric_name, str(e))
        return f"Error retrieving metrics: {str(e)}"
