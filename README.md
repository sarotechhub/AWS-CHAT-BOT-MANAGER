# AWS AIOps Assistant 🤖🌩️

An AI-powered conversational assistant and visual dashboard for managing AWS infrastructure, powered by **Amazon Bedrock** and **Streamlit**.

This application acts as a central control plane for your AWS environment. It combines an interactive "Resource Explorer" for visual inspection of your cloud services with an intelligent LangChain-powered conversational agent that can query, summarize, and manage AWS resources using natural language.

---

## 🌟 Key Features

- **Dynamic Bedrock Integration:** Automatically fetches and maps active foundation models (e.g., Claude 3.5 Sonnet, Claude Haiku) directly from your AWS account, with built-in guardrails for LLM quota exhaustion and Legacy model handling.
- **Conversational AWS Agent:** Ask the chatbot questions in plain English:
  - *"List all my DynamoDB tables and their item counts."*
  - *"Check the status of my recent AWS Glue jobs."*
  - *"What are the names of my S3 buckets?"*
  - *"Are there any errors in my Lambda logs?"*
- **Interactive Resource Explorer:** Visual dashboard tabs to instantly view and manage resources without writing queries. Currently supports:
  - Amazon DynamoDB Tables
  - AWS Glue Data Integration Jobs
  - AWS Lambda Functions
  - Amazon S3 Buckets
- **Live Metrics & Health:** Clean, modern Plotly charts visualizing infrastructure health and resource counts.
- **Secure IAM Verification:** Built-in tools to validate active sessions and IAM policies directly from the UI to ensure the agent has the correct permissions.

---

## 🛠️ Architecture & Tech Stack

- **Frontend:** [Streamlit](https://streamlit.io/)
- **AI Framework:** [LangChain](https://www.langchain.com/) (Tool-Calling Agents)
- **LLM Provider:** Amazon Bedrock (Anthropic Claude models)
- **Cloud SDK:** Boto3 (AWS SDK for Python)
- **Data Visualization:** Plotly & Pandas

---

## 🚀 Getting Started

### Prerequisites

1. Python 3.9 or higher.
2. An AWS Account with **Amazon Bedrock** model access enabled (specifically for Anthropic Claude models).
3. An IAM User with programmatic access keys. 

> **Note:** The IAM user needs specific permissions to read from services like DynamoDB, Glue, S3, Lambda, CloudWatch, and Step Functions. An exact IAM Policy JSON is provided in the project root (`aws_chatbot_iam_policy.json`).

### Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/yourusername/aws-aiops-assistant.git
   cd aws-aiops-assistant
   ```

2. Create a virtual environment and install the required dependencies:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Launch the Streamlit application:
   ```bash
   streamlit run app.py
   ```

---

## 💡 Usage

1. **Connect to AWS:** Open the sidebar, select your AWS Region, and click **Validate AWS Connection**. If you don't use environment variables, you can input your Access Key and Secret Key directly in the sidebar.
2. **Select an AI Model:** Once the connection is validated, the dropdown will dynamically fetch the active Claude models available in your region.
3. **Explore or Chat:** 
   - Use the **Resource Explorer** tab to visually click through your Cloud resources.
   - Use the **Chat Assistant** tab to ask the AI to summarize resources, find errors in logs, or start AWS Glue Jobs!

---

## 🛡️ Security Note

This application requests deep read/write permissions into your AWS environment (via the tools provided to the LangChain Agent). It is highly recommended to run this locally and use a dedicated IAM User with scoped policies, rather than an Administrator account. See `aws_chatbot_iam_policy.json` for the precise scoped permissions required.
