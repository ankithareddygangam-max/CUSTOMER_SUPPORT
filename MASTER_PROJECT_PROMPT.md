# Copy/Paste Master Prompt — Agentic AI Customer Support Workshop

Act as a senior AI engineer, agentic AI architect, Python developer, and technical instructor. Build a complete, beginner-friendly but technically meaningful three-hour hands-on workshop for second-year undergraduate students who have already studied Agentic AI concepts.

## Target outcome

Teach the same customer-support application in two stages:

1. Six progressive Jupyter notebooks: students understand and test each component independently.
2. A complete modular VS Code application: students see how the same logic becomes a real tool-using application.

Create both an instructor version (complete and runnable) and a student version (selected notebook sections intentionally scaffolded with TODOs and hints). Do not leave TODOs, pseudocode, placeholder implementations, or incomplete imports in the instructor application or instructor notebooks. Do not create six unrelated examples: each notebook must build the same project progressively and reuse the same data model, tools, and concepts.

Use the workspace directory explicitly supplied by the user. In this workspace the intended location is Documents/Agentic_Mini_Project. Inspect existing files and instructions before editing; preserve unrelated user files and secrets.

## Project title

Agentic AI Customer Support System

Subtitle: From LLM Integration to Database-Connected, Tool-Using AI Agents.

Problem statement: build a customer-support application that understands natural-language requests, retrieves customer/order/FAQ information, creates support tickets only after explicit confirmation, communicates with a genuine MCP server, uses short-term conversation memory, and presents a clean Streamlit chat interface. Demonstrate clearly how this differs from a normal LLM chatbot.

## Architecture to implement

~~~mermaid
flowchart LR
  C[Customer] --> UI[Streamlit chat UI]
  UI -->|verified session context| A[LangChain agent]
  A <-->|natural language and tool calls| G[Gemini Flash]
  A --> DBT[Customer, order, FAQ, and history tools]
  DBT --> R[Repository boundary and authorization]
  R --> DB[(MongoDB Atlas)]
  R -. local synthetic mode .-> DEMO[(Synthetic demo repository)]
  A -->|discover and invoke tools| MC[MCP client]
  MC <-->|real MCP protocol over stdio| MS[MCP server process]
  MS --> R
  A --> MEM[Session-scoped conversation memory]
  A --> DRAFT[Prepare ticket draft only]
  DRAFT --> CONFIRM{Customer reviews and explicitly confirms?}
  CONFIRM -->|No| CANCEL[Cancel; no write]
  CONFIRM -->|Yes| MC
~~~

The agent must select tools from the user's request. The host must enforce authorization and confirmation; a prompt alone is not a security boundary.

## Technology requirements

- Python 3.12.
- Google Gemini API, using a currently available Gemini Flash or other suitable cloud model that supports the required tool calling.
- LangChain's current supported agent/tool APIs; avoid deprecated APIs.
- MongoDB Atlas with PyMongo; database name customer_support.
- Four collections: customers, orders, faqs, support_tickets.
- Official Python MCP SDK; a real separate server/client integration over a supported local transport, preferably stdio.
- Streamlit UI.
- python-dotenv, venv, pytest, Jupyter/Colab support where feasible.
- No Ollama, local LLM, GPU, or high-RAM requirement.

Before choosing package versions, model IDs, and SDK calls, check current official documentation. Verify that the chosen Gemini model and LangChain integration support tool calling together. Pin compatible package versions and actually resolve/install them in a clean Python environment. Do not invent APIs or rely on deprecated examples.

## Instructor project layout

~~~text
app.py
main.py
config.py
agent/
  __init__.py
  support_agent.py
  memory.py
  confirmation.py
database/
  __init__.py
  mongodb.py
  repository.py
  seed_data.py
  sample_data.json
tools/
  __init__.py
  customer_tools.py
  order_tools.py
  faq_tools.py
  ticket_tools.py
mcp_client/
  __init__.py
  client.py
mcp_server/
  __init__.py
  server.py
notebooks/
  01_gemini_llm.ipynb
  02_mongodb_atlas.ipynb
  03_langchain_tools.ipynb
  04_agent_building.ipynb
  05_mcp_integration.ipynb
  06_memory.ipynb
student_version/
  README.md
  notebooks/ (six student starter notebooks)
docs/
  instructor_guide.md
  student_lab_manual.md
  agenda_and_demo_script.md
  architecture.mmd
  evaluation.md
requirements.txt
requirements-dev.txt
.env.example
.gitignore
README.md
tests/
~~~

Keep notebook logic consistent with the application modules. Include a short mapping from each notebook to the files students will later inspect in VS Code.

## Six progressive instructor notebooks

Every instructor notebook must include learning objectives, concept explanation, relevant architecture, installation commands, step-by-step executable cells, expected results, explanations after important code, a small exercise, troubleshooting, and a short knowledge check.

1. 01_gemini_llm.ipynb — explain cloud LLM APIs vs local models, API-key handling, current LangChain Gemini integration, system/user messages, temperature configuration, prompt/response. Build a basic support assistant. Explicitly explain that it cannot access customer/order data yet.
2. 02_mongodb_atlas.ipynb — database/collection/document, Atlas, PyMongo, safe insert/find/update/delete, connection string, and retrieval from customers/orders. Use a lab-only record for destructive CRUD practice. Seed at least 10 synthetic customers, 15 orders, 10 FAQs, and 5 tickets.
3. 03_langchain_tools.ipynb — tool calling vs normal responses, schemas/descriptions, validation/error handling, and these database tools: search_customer(customer_id), get_order_status(order_id), search_faq(question), get_customer_tickets(customer_id). Use the same functions in the final app.
4. 04_agent_building.ipynb — chatbot vs agent, model-driven tool choice, task decomposition, multi-step/multi-tool use, tool loops, errors. Test order status, order ownership with account scoping, return policy, prior tickets, and a damaged-item request. Never invent database facts.
5. 05_mcp_integration.ipynb — explain MCP host/client/server, tool discovery/invocation, LangChain-vs-MCP tools. Implement create_support_ticket, get_support_ticket, calculate_refund_estimate on a separate server. Connect using the actual SDK and stdio. Demonstrate discovery, invocation, agent use, and natural-language ticket preparation. Explain a local Jupyter/VS Code path if hosted notebooks restrict subprocesses. Never fake MCP with a renamed Python function.
6. 06_memory.ipynb — short-term/session vs durable memory, privacy/retention limits, isolation, and a follow-up such as “My customer ID is CUST1001” → “Show me my recent order.” Do not call in-memory history persistent long-term memory.

## Student version

Create a second set of six notebooks with selected implementation cells intentionally incomplete, but retain objectives, explanations, expected behavior, hints, troubleshooting, and knowledge checks. Keep placeholders confined to student starter materials. Do not weaken security checks to make exercises pass. Provide a student README explaining setup and what to complete; do not include instructor-only answers in that README.

## Complete VS Code application

### Backend

- Connect to Gemini and MongoDB using environment-based configuration.
- Implement the four collections and idempotent sample seeding.
- Implement validated, documented LangChain tools and a genuine agent that chooses them based on user intent.
- Discover MCP tool schemas dynamically from the separate MCP server and invoke them through the official client/transport.
- Keep conversation memory session-scoped; isolate thread IDs by verified session and clearly document volatility.
- Validate inputs, handle errors, log appropriately, and prevent cross-customer reads in repository queries and MCP tools.
- Use synthetic data only.
- Never hardcode API keys or credentials.
- For ticket writes, model/tool output can only prepare a draft. Show the exact draft to the customer and require a separate affirmative UI action before the MCP client invokes the write tool. Bind confirmation to the exact customer/action and reject missing, expired, altered, or unauthorized confirmation. Never claim success unless MCP returns a ticket ID.
- Provide a clearly labeled, limited deterministic path for API quota exhaustion; it must not pretend to be LLM reasoning or create tickets automatically.

### Frontend

Create a clean Streamlit chat UI with title “Agentic AI Customer Support”, message history, user input, assistant messages, clear-chat/sign-out, verified customer context, visible actual database/MCP tool-use indicators, ticket draft review and explicit confirmation/cancel, and a ticket ID only after confirmed success.

### Data and authorization

All records must be synthetic. Include the four requested collections and sample IDs such as CUST1001 and ORD1001. Add tests for invalid IDs, missing data, cross-customer access denial, and ticket confirmation. If classroom verification uses customer ID plus email, clearly label that as demo-only—not production authentication.

## Setup and materials

Provide Windows PowerShell, Windows Command Prompt, macOS, and Linux setup. Include venv activation, pinned install commands, .env creation, Gemini key guidance, Atlas cluster/user/URI/IP allow-list guidance, seed command, exact app command, and exact MCP diagnostic command. The normal app should manage/launch its MCP server without students coordinating terminals. Explain which parts need internet and which work with local synthetic data. Never recommend exposing Atlas to 0.0.0.0/0 for convenience.

Create:
- README with complete setup/run/troubleshooting and folder explanations.
- Instructor guide with expected outputs and internal tool flow.
- Student lab manual with hints and exercises, not immediate solutions.
- Exactly 180-minute agenda using: 0–15 intro; 15–40 Gemini/MongoDB; 40–70 tools/agent; 70–80 break; 80–110 MCP/memory; 110–160 application; 160–180 testing/demo/viva.
- Instructor demo script for order lookup, FAQ, damaged-item confirmation, contextual follow-up, MCP ticket detail, and multi-intent requests. Include a cross-customer denial case.
- Mermaid architecture source.
- At least five exercises: refund-status DB tool, FAQ category, shipping MCP tool, memory enhancement, new support capability.
- Viva questions with answers, a 100-point mini-project rubric, and capstone extension ideas.

## Acceptance checks before finishing

1. Inspect all files and ensure instructor code has no TODOs, pseudocode, placeholder functions, or incomplete imports.
2. Validate all notebook JSON and compile all code cells (accounting for IPython magics).
3. Resolve pinned dependencies; run unit tests and import/compile checks.
4. Test repository/database behavior with a mock or synthetic local test repository.
5. Verify LangChain tool schemas and ensure the write tool is not model-callable.
6. Run the actual MCP client against the separate server: discover tools and invoke safe tools. Test a rejected unauthenticated/altered ticket write and an explicitly confirmed write/idempotent retry using synthetic data only.
7. Start Streamlit and verify its health/startup path.
8. Clearly distinguish what was tested locally from what needs live Gemini and Atlas credentials.
9. Produce a ZIP containing the complete source, notebooks, student version, docs, and tests; exclude .env, virtual environments, caches, and secrets.

Do not stop at an architecture explanation. Actually create, test, and package the requested project.
