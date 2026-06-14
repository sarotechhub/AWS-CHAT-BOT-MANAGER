import json
from langchain.tools import tool
from services.aws_session import AWSSessionManager
from utils.logger import app_logger
from utils.helpers import build_markdown_table, format_datetime

def get_client(service_name="iam"):
    try:
        manager = AWSSessionManager.get_from_streamlit()
        if manager:
            return manager.get_client(service_name)
    except Exception:
        pass
    return AWSSessionManager().get_client(service_name)

@tool
def list_iam_users() -> str:
    """
    Lists IAM users in the AWS account.
    """
    app_logger.info("Tool execution: list_iam_users")
    try:
        client = get_client("iam")
        response = client.list_users()
        
        headers = ["User Name", "User ID", "ARN", "Created On"]
        rows = []
        
        for user in response.get("Users", []):
            name = user.get("UserName")
            user_id = user.get("UserId")
            arn = user.get("Arn")
            created = format_datetime(user.get("CreateDate"))
            rows.append([name, user_id, arn, created])
            
        if not rows:
            return "No IAM users found."
            
        return build_markdown_table(headers, rows)
    except Exception as e:
        app_logger.error("Error listing IAM users: %s", str(e))
        return f"Error listing IAM users: {str(e)}"

@tool
def list_iam_roles() -> str:
    """
    Lists IAM roles in the AWS account.
    """
    app_logger.info("Tool execution: list_iam_roles")
    try:
        client = get_client("iam")
        response = client.list_roles()
        
        headers = ["Role Name", "Role ID", "ARN", "Created On"]
        rows = []
        
        # Limit to 50 for readability
        for role in response.get("Roles", [])[:50]:
            name = role.get("RoleName")
            role_id = role.get("RoleId")
            arn = role.get("Arn")
            created = format_datetime(role.get("CreateDate"))
            rows.append([name, role_id, arn, created])
            
        suffix = "\n*(Showing first 50 roles)*" if len(response.get("Roles", [])) > 50 else ""
        
        if not rows:
            return "No IAM roles found."
            
        return build_markdown_table(headers, rows) + suffix
    except Exception as e:
        app_logger.error("Error listing IAM roles: %s", str(e))
        return f"Error listing IAM roles: {str(e)}"

@tool
def validate_iam_policy(policy_document_json: str) -> str:
    """
    Validates the structure of an IAM policy document JSON.
    Checks for Version, Statement, Effect, Action, and Resource fields.
    """
    app_logger.info("Tool execution: validate_iam_policy")
    try:
        policy = json.loads(policy_document_json)
        
        # Basic field validation
        issues = []
        if "Version" not in policy:
            issues.append("Missing top-level 'Version' field.")
        elif policy["Version"] not in ["2012-10-17", "2008-10-17"]:
            issues.append(f"Uncommon Version code '{policy['Version']}'. Expected '2012-10-17'.")
            
        if "Statement" not in policy:
            issues.append("Missing top-level 'Statement' field.")
        else:
            statements = policy["Statement"]
            if not isinstance(statements, list):
                statements = [statements]
                
            for idx, stmt in enumerate(statements):
                if "Effect" not in stmt:
                    issues.append(f"Statement[{idx}] is missing 'Effect' (Allow/Deny).")
                elif stmt["Effect"] not in ["Allow", "Deny"]:
                    issues.append(f"Statement[{idx}] has invalid Effect '{stmt['Effect']}'. Must be Allow/Deny.")
                    
                if "Action" not in stmt:
                    issues.append(f"Statement[{idx}] is missing 'Action' field.")
                if "Resource" not in stmt:
                    issues.append(f"Statement[{idx}] is missing 'Resource' field.")
                    
        if issues:
            return (
                f"❌ **IAM Policy contains validation errors:**\n" + 
                "\n".join([f"- {iss}" for iss in issues])
            )
        
        return "✅ **IAM Policy is syntactically valid!** Ready to be attached."
    except json.JSONDecodeError as e:
        return f"❌ **Invalid JSON Format:** {str(e)}"
    except Exception as e:
        app_logger.error("Error validating policy: %s", str(e))
        return f"Error validating policy: {str(e)}"
