import re
from utils.logger import app_logger

# Regular expression to validate AWS Role ARN
ROLE_ARN_PATTERN = re.compile(r'^arn:aws:iam::\d{12}:role/[a-zA-Z0-9+=,.@\-_]+$')

def is_valid_role_arn(role_arn: str) -> bool:
    """
    Validates if the provided string is a syntactically correct AWS Role ARN.
    """
    if not role_arn:
        return False
    return bool(ROLE_ARN_PATTERN.match(role_arn))

def mask_sensitive_data(data: str) -> str:
    """
    Returns a masked version of credentials or API keys for presentation in the UI.
    """
    if not data:
        return ""
    if data.startswith("AKIA") and len(data) == 20:
        return f"{data[:4]}...{data[-4:]}"
    if len(data) > 8:
        return f"{data[:4]}...{data[-4:]}"
    return "****"

def check_destructive_action(action_name: str, target: str, confirmed: bool = False) -> dict:
    """
    Validates if a destructive action can proceed.
    
    Returns:
        dict: {
            "allowed": bool,
            "message": str
        }
    """
    app_logger.info("Evaluating destructive action: '%s' on '%s' (Confirmed: %s)", action_name, target, confirmed)
    
    if not confirmed:
        warning_msg = (
            f"⚠️ **DESTRUCTIVE OPERATION DETECTED**\n"
            f"You requested: **{action_name}** on resource **{target}**.\n"
            f"This action can cause data loss or service disruption. "
            f"To execute this safely, please reply with: \n"
            f"`yes, confirm {action_name} {target}`"
        )
        app_logger.warning("Destructive action block: '%s' on '%s'", action_name, target)
        return {
            "allowed": False,
            "message": warning_msg
        }
        
    app_logger.info("Destructive action APPROVED: '%s' on '%s'", action_name, target)
    return {
        "allowed": True,
        "message": f"Execution approved for {action_name} on {target}."
    }

def is_safe_bucket_name(bucket_name: str) -> bool:
    """
    Checks if S3 bucket name is valid according to AWS naming conventions.
    Helps prevent injection attacks.
    """
    if not bucket_name or len(bucket_name) < 3 or len(bucket_name) > 63:
        return False
    # S3 bucket name rules: lowercase letters, numbers, dots, and hyphens.
    pattern = re.compile(r'^[a-z0-9][a-z0-9.-]*[a-z0-9]$')
    return bool(pattern.match(bucket_name))
