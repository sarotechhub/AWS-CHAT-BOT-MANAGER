import boto3
import os
from botocore.exceptions import ClientError, NoCredentialsError, PartialCredentialsError
from utils.logger import app_logger

class AWSSessionManager:
    """
    Handles AWS Authentication and manages boto3 client/resource creation.
    Supports environment variables, UI-supplied static credentials, and STS Role Assumption.
    """
    def __init__(self, access_key=None, secret_key=None, session_token=None, region=None, role_arn=None):
        self.access_key = access_key or os.environ.get("AWS_ACCESS_KEY_ID")
        self.secret_key = secret_key or os.environ.get("AWS_SECRET_ACCESS_KEY")
        self.session_token = session_token or os.environ.get("AWS_SESSION_TOKEN")
        self.region = region or os.environ.get("AWS_DEFAULT_REGION", "us-east-1")
        self.role_arn = role_arn
        
        self._session = None
        self._clients = {}
        self._resources = {}
        self.initialize_session()

    def initialize_session(self):
        """
        Creates the base boto3 session, and assumes role if role_arn is specified.
        """
        try:
            # First, initialize base session using credentials if supplied, otherwise system defaults
            if self.access_key and self.secret_key:
                app_logger.info("Initializing base session using explicit access keys. Region: %s", self.region)
                base_session = boto3.Session(
                    aws_access_key_id=self.access_key,
                    aws_secret_access_key=self.secret_key,
                    aws_session_token=self.session_token if self.session_token else None,
                    region_name=self.region
                )
            else:
                app_logger.info("Initializing base session using system default credentials (IAM Instance Profile / Environment / CLI configuration).")
                base_session = boto3.Session(region_name=self.region)

            # If Role Assumption is requested, perform STS assume role
            if self.role_arn:
                app_logger.info("Performing AssumeRole for ARN: %s", self.role_arn)
                sts_client = base_session.client('sts')
                assumed_role_object = sts_client.assume_role(
                    RoleArn=self.role_arn,
                    RoleSessionName="AWS-AI-Ops-Assistant-Session"
                )
                credentials = assumed_role_object['Credentials']
                
                # Overwrite the session with assumed role credentials
                self._session = boto3.Session(
                    aws_access_key_id=credentials['AccessKeyId'],
                    aws_secret_access_key=credentials['SecretAccessKey'],
                    aws_session_token=credentials['SessionToken'],
                    region_name=self.region
                )
                app_logger.info("AssumeRole successful for: %s", self.role_arn)
            else:
                self._session = base_session

        except Exception as e:
            app_logger.error("Failed to initialize AWS session: %s", str(e), exc_info=True)
            self._session = None
            raise e

    def get_session(self):
        """
        Returns the active boto3 session. Re-initializes if session is not ready.
        """
        if not self._session:
            self.initialize_session()
        return self._session

    def get_client(self, service_name: str):
        """
        Returns a cached or new client for the given AWS service.
        """
        if service_name in self._clients:
            return self._clients[service_name]
        
        session = self.get_session()
        if not session:
            raise NoCredentialsError()
            
        client = session.client(service_name)
        self._clients[service_name] = client
        return client

    def get_resource(self, service_name: str):
        """
        Returns a cached or new resource object for the given AWS service.
        """
        if service_name in self._resources:
            return self._resources[service_name]
        
        session = self.get_session()
        if not session:
            raise NoCredentialsError()
            
        resource = session.resource(service_name)
        self._resources[service_name] = resource
        return resource

    def validate_connection(self) -> dict:
        """
        Validates connection by fetching caller identity.
        
        Returns:
            dict: {"status": "connected"/"failed", "identity": dict/str, "error": str}
        """
        try:
            sts = self.get_client('sts')
            identity = sts.get_caller_identity()
            app_logger.info("AWS credentials validated. Account: %s, IAM Principal: %s", 
                            identity.get("Account"), identity.get("Arn"))
            return {
                "status": "connected",
                "account": identity.get("Account"),
                "arn": identity.get("Arn"),
                "user_id": identity.get("UserId")
            }
        except (ClientError, NoCredentialsError, PartialCredentialsError) as e:
            error_msg = f"Connection failed: {str(e)}"
            app_logger.error(error_msg)
            return {
                "status": "failed",
                "error": error_msg
            }
        except Exception as e:
            error_msg = f"Unexpected error during connection validation: {str(e)}"
            app_logger.error(error_msg, exc_info=True)
            return {
                "status": "failed",
                "error": error_msg
            }

    def get_active_bedrock_models(self) -> list:
        """
        Queries AWS Bedrock for a list of currently active Anthropic model IDs.
        Returns a list of strings, or an empty list if it fails.
        """
        try:
            client = self.get_client('bedrock')
            response = client.list_foundation_models(byProvider='Anthropic')
            models = []
            for m in response.get('modelSummaries', []):
                if m.get('modelLifecycle', {}).get('status') == 'ACTIVE':
                    models.append(m['modelId'])
            return sorted(models, reverse=True)
        except Exception as e:
            app_logger.error(f"Failed to fetch Bedrock models: {str(e)}")
            return []

    @staticmethod
    def get_from_streamlit():
        """
        Helper method to retrieve or construct AWSSessionManager from Streamlit state.
        """
        import streamlit as st
        
        # Check if config exists in session state, else instantiate default
        access_key = st.session_state.get("aws_access_key_id", "").strip() or None
        secret_key = st.session_state.get("aws_secret_access_key", "").strip() or None
        session_token = st.session_state.get("aws_session_token", "").strip() or None
        region = st.session_state.get("aws_region", "us-east-1").strip() or None
        role_arn = st.session_state.get("aws_role_arn", "").strip() or None
        
        # Cache manager in streamlit session state
        manager_key = f"aws_session_manager_{access_key}_{region}_{role_arn}"
        
        if manager_key not in st.session_state:
            try:
                st.session_state[manager_key] = AWSSessionManager(
                    access_key=access_key,
                    secret_key=secret_key,
                    session_token=session_token,
                    region=region,
                    role_arn=role_arn
                )
            except Exception as e:
                # If initialization fails, return None and let caller handle
                return None
                
        return st.session_state[manager_key]
