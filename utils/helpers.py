from datetime import datetime
import json
import pandas as pd
from typing import List, Dict, Any

def format_datetime(dt: Any) -> str:
    """
    Safely converts boto3 datetime objects to a standard string.
    """
    if isinstance(dt, datetime):
        return dt.strftime('%Y-%m-%d %H:%M:%S UTC')
    return str(dt) if dt is not None else "N/A"

class AWSJsonEncoder(json.JSONEncoder):
    """
    JSON Encoder that handles datetime objects returned by boto3.
    """
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)

def format_to_json(data: Any) -> str:
    """
    Formats dictionary/list data to a clean JSON string, handling datetimes.
    """
    try:
        return json.dumps(data, cls=AWSJsonEncoder, indent=2)
    except Exception as e:
        return f"Error encoding to JSON: {str(e)}"

def build_markdown_table(headers: List[str], rows: List[List[Any]]) -> str:
    """
    Builds a clean Markdown table from headers and rows.
    """
    if not rows:
        return "No data available."
        
    # Construct header
    header_line = "| " + " | ".join(headers) + " |"
    separator_line = "| " + " | ".join(["---"] * len(headers)) + " |"
    
    # Construct rows
    row_lines = []
    for row in rows:
        formatted_row = [str(item).replace("|", "\\|") if item is not None else "" for item in row]
        row_lines.append("| " + " | ".join(formatted_row) + " |")
        
    return "\n".join([header_line, separator_line] + row_lines)

def convert_to_dataframe(rows: List[Dict[str, Any]]) -> pd.DataFrame:
    """
    Converts standard dictionary rows to a Pandas DataFrame.
    """
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows)
