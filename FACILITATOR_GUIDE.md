# Facilitator guide

## Before the workshop
- Test the project end-to-end on the same OS/Python version students will use.
- Create a MongoDB Atlas database and ensure network access and credentials work.
- Ensure Gemini API access and quota can handle the class. Per-student keys are preferable; never publish a shared key.
- Seed the database with synthetic data using `python -m src.seed_db`.
- Have students create a private `.env` file from `.env.example`.
- Verify the currently available Gemini model in the provider console and update `GEMINI_MODEL` if needed.

## Suggested 180-minute flow
1. 0–15 min: agent loop, tools, MCP and memory; show the finished workflow.
2. 15–40 min: Notebooks 01 and 02; test LLM and MongoDB separately.
3. 40–70 min: Notebooks 03 and 04; tool descriptions and agent tool selection.
4. 70–80 min: break.
5. 80–110 min: Notebooks 05 and 06; inspect MCP tools and session context.
6. 110–160 min: run `streamlit run app.py`, debug and customize.
7. 160–180 min: demos and viva.

## Demo prompts
- “Can you check order ORD1001?”
- “What is your return policy?”
- “My item arrived damaged.” (Agent should propose a ticket and ask confirmation.)
- “Yes, create the ticket.” (Only now should the MCP tool write a ticket.)
- “Can you retrieve ticket TCK-...?”
- “What is the status of my other order?” (Tests whether the agent requests enough detail.)

## Viva questions
1. What makes this agentic rather than a single prompt/response?
2. What is the difference between a LangChain tool and an MCP tool?
3. Where is the source of truth for order status?
4. What does session memory retain, and when is it lost?
5. Why must ticket creation require confirmation?
6. How would you authenticate a customer in production?
7. What would you log, and what should never be logged?

## Rubric (20 marks)
- Database integration and correct lookups: 4
- Tool selection and grounded responses: 4
- MCP tool discovery/use: 4
- Session memory/context handling: 3
- Confirmation and privacy safeguards: 3
- Demo explanation and code quality: 2
