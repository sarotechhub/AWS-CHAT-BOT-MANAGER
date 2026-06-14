import streamlit as st
from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.messages import BaseMessage, AIMessage, HumanMessage
from typing import List

class StreamlitSessionChatMessageHistory(BaseChatMessageHistory):
    """
    Custom LangChain chat message history class that maps state directly 
    to the Streamlit session state object. This ensures persistence 
    between UI reruns.
    """
    def __init__(self, key: str = "agent_chat_history"):
        self.key = key
        if self.key not in st.session_state:
            st.session_state[self.key] = []

    @property
    def messages(self) -> List[BaseMessage]:
        """
        Retrieves internal list of messages mapped to LangChain message classes.
        """
        raw_msgs = st.session_state[self.key]
        msgs = []
        for msg in raw_msgs:
            if msg["role"] == "user":
                msgs.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                msgs.append(AIMessage(content=msg["content"]))
        return msgs

    def add_message(self, message: BaseMessage) -> None:
        """
        Appends a LangChain message directly to Streamlit session state.
        """
        role = "user" if isinstance(message, HumanMessage) else "assistant"
        st.session_state[self.key].append({
            "role": role,
            "content": message.content
        })

    def clear(self) -> None:
        """
        Resets the conversation history.
        """
        st.session_state[self.key] = []

def get_agent_memory(session_key: str = "agent_chat_history"):
    """
    Creates or retrieves the message history mapping tool.
    """
    return StreamlitSessionChatMessageHistory(key=session_key)
