import os
from langchain.tools import tool
from services.aws_session import AWSSessionManager
from utils.logger import app_logger
from utils.security import check_destructive_action, is_safe_bucket_name
from utils.helpers import build_markdown_table, format_datetime

def get_client(service_name="s3"):
    try:
        manager = AWSSessionManager.get_from_streamlit()
        if manager:
            return manager.get_client(service_name)
    except Exception:
        pass
    return AWSSessionManager().get_client(service_name)

@tool
def list_s3_buckets() -> str:
    """
    Lists all S3 buckets in the AWS account.
    """
    app_logger.info("Tool execution: list_s3_buckets")
    try:
        s3 = get_client("s3")
        response = s3.list_buckets()
        
        headers = ["Bucket Name", "Creation Date"]
        rows = []
        
        for bucket in response.get("Buckets", []):
            name = bucket.get("Name")
            created = format_datetime(bucket.get("CreationDate"))
            rows.append([name, created])
            
        if not rows:
            return "No S3 buckets found in this account."
            
        return build_markdown_table(headers, rows)
    except Exception as e:
        app_logger.error("Error listing S3 buckets: %s", str(e))
        return f"Error listing S3 buckets: {str(e)}"

@tool
def create_s3_bucket(bucket_name: str, bucket_region: str = None) -> str:
    """
    Creates an S3 bucket in the specified region. If region is not provided, the default region is used.
    """
    app_logger.info("Tool execution: create_s3_bucket (Name: %s, Region: %s)", bucket_name, bucket_region)
    
    if not is_safe_bucket_name(bucket_name):
        return f"Error: Bucket name '{bucket_name}' is invalid. S3 bucket names must be between 3 and 63 characters and contain only lowercase letters, numbers, dots, and hyphens."
        
    try:
        s3 = get_client("s3")
        
        # Determine region to use
        region = bucket_region
        if not region:
            try:
                manager = AWSSessionManager.get_from_streamlit()
                region = manager.region if manager else "us-east-1"
            except Exception:
                region = "us-east-1"
                
        # If us-east-1, CreateBucketConfiguration should NOT be passed
        if region == "us-east-1":
            s3.create_bucket(Bucket=bucket_name)
        else:
            s3.create_bucket(
                Bucket=bucket_name,
                CreateBucketConfiguration={"LocationConstraint": region}
            )
            
        return f"Successfully created S3 bucket: **{bucket_name}** in region: **{region}**."
    except Exception as e:
        app_logger.error("Error creating S3 bucket %s: %s", bucket_name, str(e))
        return f"Error creating S3 bucket: {str(e)}"

@tool
def upload_s3_file(bucket_name: str, file_path: str, object_name: str = None) -> str:
    """
    Uploads a local file to the specified S3 bucket.
    """
    app_logger.info("Tool execution: upload_s3_file (Bucket: %s, File: %s)", bucket_name, file_path)
    
    if not os.path.exists(file_path):
        return f"Error: Local file '{file_path}' does not exist."
        
    obj_name = object_name or os.path.basename(file_path)
    
    try:
        s3 = get_client("s3")
        s3.upload_file(file_path, bucket_name, obj_name)
        return f"Successfully uploaded **{file_path}** to S3 bucket **{bucket_name}** as **{obj_name}**."
    except Exception as e:
        app_logger.error("Error uploading file to S3: %s", str(e))
        return f"Error uploading file: {str(e)}"

@tool
def delete_s3_bucket(bucket_name: str, confirmed: bool = False) -> str:
    """
    Deletes the specified S3 bucket. Requires confirmation and empties the bucket first if confirmed.
    """
    app_logger.info("Tool execution: delete_s3_bucket (Bucket: %s, confirmed=%s)", bucket_name, confirmed)
    
    validation = check_destructive_action("Delete S3 Bucket", bucket_name, confirmed)
    if not validation["allowed"]:
        return validation["message"]
        
    try:
        s3 = get_client("s3")
        
        # Check if bucket is empty. If not, delete all objects first.
        paginator = s3.get_paginator('list_objects_v2')
        pages = paginator.paginate(Bucket=bucket_name)
        
        objects_to_delete = []
        for page in pages:
            for obj in page.get('Contents', []):
                objects_to_delete.append({'Key': obj['Key']})
                
        if objects_to_delete:
            app_logger.info("Bucket %s is not empty. Deleting %d objects first.", bucket_name, len(objects_to_delete))
            # Delete in chunks of 1000
            for i in range(0, len(objects_to_delete), 1000):
                chunk = objects_to_delete[i:i+1000]
                s3.delete_objects(Bucket=bucket_name, Delete={'Objects': chunk})
                
        s3.delete_bucket(Bucket=bucket_name)
        return f"Successfully emptied and deleted S3 bucket: **{bucket_name}**."
    except Exception as e:
        app_logger.error("Error deleting S3 bucket %s: %s", bucket_name, str(e))
        return f"Error deleting S3 bucket: {str(e)}"
