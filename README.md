# Agentic AI Customer Support Workshop

A hands-on starter project for a 3-hour undergraduate workshop. The assistant can look up customers and orders in MongoDB, search FAQs, remember the conversation within a session, and use an MCP server to create/retrieve support tickets and estimate refunds.

## Architecture

- **LLM:** Gemini API (cloud hosted; no local model required)
- **Database:** MongoDB Atlas (use synthetic workshop data)
- **Agent/tool layer:** LangChain tools + LangGraph ReAct agent
- **MCP:** Official Python MCP SDK, stdio transport
- **UI:** Streamlit
- **Memory:** Streamlit session state (session memory, not durable cross-session memory)

## Laptop requirements

16 GB RAM is sufficient. Run Python and Streamlit locally; inference is performed by the cloud model API. No Ollama or local GPU is required.

## Setup

1. Install Python 3.11 or newer.
2. Create a virtual environment:
   ```bash
   python -m venv .venv
   # Windows: .venv\\Scripts\\activate
   # macOS/Linux:
   source .venv/bin/activate
   ```
3. Install packages:
   ```bash
   pip install -r requirements.txt
   ```
4. Copy `.env.example` to `.env`, then add your Gemini API key and MongoDB Atlas connection URI.
5. In MongoDB Atlas, create a database user and allow your current IP address in Network Access. Do not use production customer data.
6. Seed the sample database:
   ```bash
   python -m src.seed_db
   ```
7. Start the app:
   ```bash
   streamlit run app.py
   ```

The app starts with a demo customer context. Try: “Can you check order ORD1001?”, “What is your return policy?”, and “My item arrived damaged.” For ticket creation, the agent must ask for explicit confirmation.

## MCP

The MCP server is launched by the agent using stdio. The server is in `src/mcp_server.py`. The agent uses `MultiServerMCPClient` from `langchain-mcp-adapters` to discover MCP tools. The server's tools write/read support tickets in MongoDB.

## Notebooks

Run notebooks in order. Notebooks 1–4 and 6 can be used in Colab after configuring secrets and database access. Notebook 5 (stdio MCP) is best run locally in VS Code/Jupyter because subprocess/stdio MCP server processes are less convenient in hosted notebooks. The final app should run locally.

## Important teaching notes

- Tool calls are not magic: show the tool name, inputs, output, and why the agent chose it.
- A model response is not proof that a database action occurred. Verify writes by reading the ticket back.
- Ticket creation is a side effect. Always request user confirmation before creating a ticket.
- Session memory is temporary and should not be described as permanent memory.
- Use fake customer/order data only. Keep API keys out of notebooks, source control, and screenshots.
- Check the provider's current model availability and API quotas before the workshop; model names and free-tier limits can change.

## Workshop run of show (180 minutes)

| Time | Activity |
|---|---|
| 0–15 | Explain agent loop, tools, MCP, memory and demo |
| 15–40 | Gemini API + MongoDB connection/CRUD |
| 40–70 | LangChain tools + ReAct agent |
| 70–80 | Break |
| 80–110 | MCP server/client + session memory |
| 110–160 | Assemble/run Streamlit application |
| 160–180 | Student demos, debugging and viva |

## Troubleshooting

- **Gemini authentication:** confirm `GOOGLE_API_KEY` is set in `.env` and the API is enabled for the key.
- **Model not found / quota:** change `GEMINI_MODEL` to a currently available model in your AI Studio account and review current quotas.
- **MongoDB timeout:** check the URI, database user password escaping, Atlas IP allowlist, and outbound network access.
- **MCP server not starting:** run `python -m src.mcp_server` directly to inspect errors; then confirm the same Python environment is used by Streamlit.
- **Agent doesn't call a tool:** ask a concrete question requiring a lookup; inspect tool descriptions and ensure sample data exists.
