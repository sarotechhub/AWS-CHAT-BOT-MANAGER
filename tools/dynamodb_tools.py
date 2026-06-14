import json
from langchain_core.tools import tool
from services.aws_session import AWSSessionManager
from utils.logger import app_logger

@tool
def list_dynamodb_tables() -> str:
    """
    Lists all DynamoDB tables in the current AWS region.
    Returns a JSON string containing the table names.
    """
    try:
        aws_manager = AWSSessionManager.get_from_streamlit()
        if not aws_manager:
            return "Error: No active AWS session found."
            
        client = aws_manager.get_client("dynamodb")
        response = client.list_tables()
        tables = response.get("TableNames", [])
        
        return json.dumps({
            "count": len(tables),
            "tables": tables
        }, indent=2)
    except Exception as e:
        app_logger.error(f"Error in list_dynamodb_tables: {str(e)}", exc_info=True)
        return f"Failed to list DynamoDB tables: {str(e)}"

@tool
def describe_dynamodb_table(table_name: str) -> str:
    """
    Retrieves information about a specific DynamoDB table, including item count, table size, status, and billing mode.
    
    Args:
        table_name: The name of the DynamoDB table.
    """
    try:
        aws_manager = AWSSessionManager.get_from_streamlit()
        if not aws_manager:
            return "Error: No active AWS session found."
            
        client = aws_manager.get_client("dynamodb")
        response = client.describe_table(TableName=table_name)
        
        table_info = response.get("Table", {})
        summary = {
            "TableName": table_info.get("TableName"),
            "TableStatus": table_info.get("TableStatus"),
            "ItemCount": table_info.get("ItemCount"),
            "TableSizeBytes": table_info.get("TableSizeBytes"),
            "BillingModeSummary": table_info.get("BillingModeSummary", {}).get("BillingMode", "PROVISIONED"),
            "CreationDateTime": str(table_info.get("CreationDateTime"))
        }
        
        return json.dumps(summary, indent=2)
    except Exception as e:
        app_logger.error(f"Error in describe_dynamodb_table: {str(e)}", exc_info=True)
        return f"Failed to describe DynamoDB table '{table_name}': {str(e)}"
