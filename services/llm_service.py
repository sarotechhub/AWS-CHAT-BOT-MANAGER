import os
from langchain_aws import ChatBedrock
from utils.logger import app_logger

class LLMService:
    """
    Manages initialization for AWS Bedrock LLM models.
    """
    def __init__(self, provider=None, model=None, api_key=None, aws_manager=None):
        self.provider = "bedrock"
        self.model = model or "anthropic.claude-3-5-sonnet-20241022-v2:0"
        self.aws_manager = aws_manager
        
        self._llm = None
        self.initialize_llm()

    def initialize_llm(self):
        """
        Instantiates the LangChain chat model for AWS Bedrock.
        """
        try:
            app_logger.info("Initializing AWS Bedrock Model: %s", self.model)
            if not self.aws_manager:
                raise ValueError("AWS Session Manager is required to initialize Bedrock.")
            
            # Fetch boto3 session from the manager
            session = self.aws_manager.get_session()
            bedrock_client = session.client("bedrock-runtime")
            self._llm = ChatBedrock(
                client=bedrock_client,
                model_id=self.model,
                model_kwargs={"temperature": 0.2}
            )
        except Exception as e:
            app_logger.error("Failed to initialize Bedrock client: %s", str(e), exc_info=True)
            self._llm = None
            raise e

    def get_llm(self):
        """
        Returns the initialized chat client.
        """
        if not self._llm:
            self.initialize_llm()
        return self._llm

    @staticmethod
    def get_from_streamlit(aws_manager=None):
        """
        Helper method to retrieve or construct LLMService from Streamlit session state.
        """
        import streamlit as st
        
        model = st.session_state.get("llm_model", "anthropic.claude-3-5-sonnet-20241022-v2:0")
        
        # Unique cache key in session state
        service_key = f"llm_service_bedrock_{model}"
        
        if service_key not in st.session_state:
            try:
                st.session_state[service_key] = LLMService(
                    model=model,
                    aws_manager=aws_manager
                )
            except Exception as e:
                # If model configuration is bad, return None
                return None
                
        return st.session_state[service_key]
