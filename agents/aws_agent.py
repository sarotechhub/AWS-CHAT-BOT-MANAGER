import os
from langchain_classic.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from agents.memory import get_agent_memory
from utils.logger import app_logger

# Import DynamoDB tools
from tools.dynamodb_tools import (
    list_dynamodb_tables, describe_dynamodb_table
)
# Import S3 tools
from tools.s3_tools import (
    list_s3_buckets, create_s3_bucket, upload_s3_file, delete_s3_bucket
)
# Import Lambda tools
from tools.lambda_tools import (
    list_lambda_functions, invoke_lambda_function, restart_lambda_function, get_lambda_logs
)
# Import CloudWatch tools
from tools.cloudwatch_tools import (
    list_log_groups, get_log_events, analyze_cloudwatch_errors, get_cloudwatch_metrics
)
# Import Glue tools
from tools.glue_tools import (
    list_glue_jobs, get_glue_job_runs, get_glue_job_run_details, start_glue_job
)
# Import Step Function tools
from tools.stepfunction_tools import (
    list_state_machines, get_stepfunction_executions, get_stepfunction_failed_executions
)
# Import IAM tools
from tools.iam_tools import (
    list_iam_users, list_iam_roles, validate_iam_policy
)


def get_all_tools():
    """
    Returns the list of all available AWS tools for the agent.
    """
    return [
        # DynamoDB
        list_dynamodb_tables,
        describe_dynamodb_table,
        
        # S3
        list_s3_buckets,
        create_s3_bucket,
        upload_s3_file,
        delete_s3_bucket,
        
        # Lambda
        list_lambda_functions,
        invoke_lambda_function,
        restart_lambda_function,
        get_lambda_logs,
        
        # CloudWatch
        list_log_groups,
        get_log_events,
        analyze_cloudwatch_errors,
        get_cloudwatch_metrics,
        
        # Glue
        list_glue_jobs,
        get_glue_job_runs,
        get_glue_job_run_details,
        start_glue_job,
        
        # Step Functions
        list_state_machines,
        get_stepfunction_executions,
        get_stepfunction_failed_executions,
        
        # IAM
        list_iam_users,
        list_iam_roles,
        validate_iam_policy
    ]

def get_system_prompt() -> str:
    """
    Loads system prompt from prompts folder. Fallback to basic copy if file missing.
    """
    prompt_path = os.path.join("prompts", "system_prompt.txt")
    if os.path.exists(prompt_path):
        with open(prompt_path, "r", encoding="utf-8") as f:
            return f.read()
            
    # Inline fallback
    return (
        "You are the AWS AI Operations Assistant.\n"
        "Format lists as markdown tables. Check for destructive operations and prompt for confirmation."
    )

def build_aws_agent_executor(llm) -> AgentExecutor:
    """
    Compiles the LangChain Tool-Calling Agent and returns the Executor.
    """
    app_logger.info("Compiling AWS Agent Executor.")
    
    tools = get_all_tools()
    system_prompt = get_system_prompt()
    
    # Create the structured prompt layout
    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        MessagesPlaceholder(variable_name="chat_history"),
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])
    
    # Create the agent using LangChain's built-in helper
    agent = create_tool_calling_agent(llm, tools, prompt)
    
    # Create the executor
    executor = AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=True,
        max_iterations=10,
        handle_parsing_errors=True
    )
    
    return executor

def execute_agent_query(executor: AgentExecutor, user_input: str, history_key: str = "agent_chat_history") -> str:
    """
    Runs the agent against a user prompt, automatically fetching chat history.
    """
    app_logger.info("Executing agent query: '%s'", user_input)
    
    # Retrieve messages from memory
    history_manager = get_agent_memory(history_key)
    chat_history = history_manager.messages
    
    try:
        response = executor.invoke({
            "input": user_input,
            "chat_history": chat_history
        })
        
        # Output result
        output = response.get("output", "Could not compile response.")
        
        # Save interaction to history
        history_manager.add_user_message(user_input)
        history_manager.add_ai_message(output)
        
        return output
        
    except Exception as e:
        error_msg = f"An error occurred while execution query: {str(e)}"
        app_logger.error(error_msg, exc_info=True)
        return error_msg
