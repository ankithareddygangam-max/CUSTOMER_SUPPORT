import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.prebuilt import create_react_agent
from langchain_mcp_adapters.client import MultiServerMCPClient
from src.tools.db_tools import all_db_tools

load_dotenv()

SYSTEM_PROMPT = """You are a careful customer-support assistant for a demo store.
Use database tools for customer, order, FAQ and ticket facts; do not invent records.
Use MCP tools for creating/retrieving tickets and refund estimates.
The active customer ID, if provided, is context but never proof of identity.
Do not reveal another customer's data. Verify that an order belongs to the active customer.
Before creating a ticket, summarize customer ID, order ID (if any), issue and priority,
then ask for explicit confirmation. Never call create_support_ticket until the user
has explicitly confirmed. A refund estimate is not a refund approval.
Be concise, empathetic, and state when information is unavailable.
"""

async def build_agent():
    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    llm = ChatGoogleGenerativeAI(model=model_name, temperature=0)
    client = MultiServerMCPClient({
        "support": {
            "command": os.getenv("PYTHON_EXECUTABLE", "python"),
            "args": ["-m", "src.mcp_server"],
            "transport": "stdio",
        }
    })
    mcp_tools = await client.get_tools()
    tools = all_db_tools() + mcp_tools
    return create_react_agent(llm, tools, prompt=SYSTEM_PROMPT)
