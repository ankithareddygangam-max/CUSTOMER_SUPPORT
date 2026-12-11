"""MCP Playground: talk to the MCP server directly (no LLM, no agent).

Shows exactly what an MCP client does: launch the server, initialize, list tools, call a tool.
"""
import asyncio
import json
import os
import sys
import time
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

load_dotenv()
st.set_page_config(page_title="MCP Playground", page_icon="🔌", layout="wide")

ROOT = Path(__file__).resolve().parent.parent
COMMAND = os.getenv("PYTHON_EXECUTABLE", sys.executable)
ARGS = ["-m", "src.mcp_server"]
# Tools that change data. The server does not mark these, so the demo lists them explicitly.
SIDE_EFFECT_TOOLS = {"create_support_ticket"}
SAMPLES = {
    "customer_id": "CUST1001",
    "order_id": "ORD1001",
    "ticket_id": "TCK9001",
    "issue": "Demo ticket created from the MCP Playground",
    "priority": "Normal",
}

if "mcp_tools" not in st.session_state:
    st.session_state.mcp_tools = None
    st.session_state.mcp_init = None
    st.session_state.mcp_timing = None
if "mcp_log" not in st.session_state:
    st.session_state.mcp_log = []


def _errors(e: BaseException) -> str:
    """Unwrap exception groups (anyio raises these) into a readable message."""
    if isinstance(e, BaseExceptionGroup):
        return "; ".join(_errors(x) for x in e.exceptions)
    return f"{type(e).__name__}: {e}"


async def mcp_session(action):
    """Launch the server, run the MCP handshake, run `action(session)`, then shut down.

    Returns (initialize_result, action_result, seconds_to_start, seconds_for_action).
    """
    params = StdioServerParameters(command=COMMAND, args=ARGS, cwd=str(ROOT))
    t0 = time.perf_counter()
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            init = await session.initialize()
            t_start = time.perf_counter() - t0
            t1 = time.perf_counter()
            out = await action(session)
            return init, out, t_start, time.perf_counter() - t1


def dump(obj) -> dict:
    return obj.model_dump(mode="json", exclude_none=True, by_alias=True)


st.title("🔌 MCP Playground")
st.caption("Test the MCP server on its own. No LLM and no agent here: you act as the MCP client.")

tab_how, tab_list, tab_call, tab_log = st.tabs(
    ["1. How MCP works", "2. Discover tools", "3. Call a tool", "4. Call log"]
)

# --------------------------------------------------------------------------- 1. How it works
with tab_how:
    st.markdown(
        """
**MCP (Model Context Protocol)** is a standard way for an AI app (the *client*) to discover and use
tools that live in a separate program (the *server*). Messages are JSON-RPC 2.0.

In this project the server is `src/mcp_server.py` and it talks over **stdio**:
the client starts the server as a child process and exchanges messages through its stdin/stdout.
"""
    )
    st.code(
        """  This page (MCP client)                         src/mcp_server.py (MCP server)
  ----------------------                         ------------------------------
  1. start subprocess  ------------------------> python -m src.mcp_server
  2. initialize        ------ JSON-RPC ---------> "who are you / what can you do?"
                       <----- JSON-RPC ---------- server name, protocol version, capabilities
  3. tools/list        ------ JSON-RPC --------->
                       <----- JSON-RPC ---------- tool names, descriptions, input schemas
  4. tools/call        ------ JSON-RPC ---------> runs the tool (reads/writes MongoDB)
                       <----- JSON-RPC ---------- result content
  5. close stdin       ------------------------->  server exits""",
        language="text",
    )
    st.markdown("**How this page launches the server** (the same settings the agent uses):")
    st.code(
        f"command = {COMMAND!r}\nargs    = {ARGS}\ncwd     = {str(ROOT)!r}\ntransport = 'stdio'",
        language="python",
    )
    st.markdown(
        """
**In the agent app** the LLM never talks to the server. The agent (`langchain-mcp-adapters`) runs steps 1-3 to
turn each MCP tool into a LangChain tool. When the LLM asks for a tool, the agent performs step 4 for it.
This page does those steps by hand so you can see each one.

Go to **2. Discover tools** next.
"""
    )

# --------------------------------------------------------------------------- 2. Discover
with tab_list:
    st.subheader("Steps 1-3: start the server, initialize, list tools")
    st.code(
        """async with stdio_client(params) as (read, write):      # 1. spawn the server process
    async with ClientSession(read, write) as session:
        init  = await session.initialize()               # 2. handshake
        tools = await session.list_tools()               # 3. discovery""",
        language="python",
    )
    if st.button("▶ Connect and list tools", type="primary"):
        try:
            async def _list(session):
                return await session.list_tools()

            with st.spinner("Starting the MCP server…"):
                init, listed, t_start, t_call = asyncio.run(mcp_session(_list))
            st.session_state.mcp_init = dump(init)
            st.session_state.mcp_tools = [dump(t) for t in listed.tools]
            st.session_state.mcp_timing = (t_start, t_call)
            st.session_state.mcp_log.append({
                "time": time.strftime("%H:%M:%S"), "method": "tools/list", "tool": "-",
                "request": {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                "response": {"jsonrpc": "2.0", "id": 2, "result": {"tools": st.session_state.mcp_tools}},
                "seconds": t_call, "is_error": False,
            })
        except BaseException as e:  # noqa: BLE001 - show anything that goes wrong to the student
            st.error(
                f"Could not talk to the MCP server: `{_errors(e)}`\n\n"
                "Run `python -m src.mcp_server` in a terminal to see the server's own error. "
                "Common causes: wrong Python environment, missing `.env` or MongoDB URI."
            )

    if st.session_state.mcp_tools is not None:
        t_start, t_call = st.session_state.mcp_timing
        st.success(
            f"Connected. Server started and initialized in {t_start:.2f}s; "
            f"`tools/list` took {t_call:.3f}s; {len(st.session_state.mcp_tools)} tools found."
        )
        st.markdown("**Handshake result (`initialize`)**: the server describes itself")
        st.json(st.session_state.mcp_init, expanded=False)
        st.markdown("**Discovered tools (`tools/list`)**")
        for t in st.session_state.mcp_tools:
            badge = " ⚠️ changes data" if t["name"] in SIDE_EFFECT_TOOLS else " (read only)"
            with st.expander(f"🛠️ {t['name']}{badge}"):
                st.markdown(t.get("description", "(no description)"))
                st.caption("Input schema (JSON Schema). This is what an LLM reads to decide how to call the tool.")
                st.json(t.get("inputSchema", {}))
        st.info("The tool **name**, **description** and **input schema** above are all the LLM gets to see. "
                "Good descriptions lead to good tool choices.")

# --------------------------------------------------------------------------- 3. Call
with tab_call:
    st.subheader("Step 4: call a tool")
    tools = st.session_state.mcp_tools
    if not tools:
        st.info("Run **2. Discover tools** first so this page knows which tools exist.")
    else:
        by_name = {t["name"]: t for t in tools}
        name = st.selectbox("Tool", list(by_name))
        tool = by_name[name]
        st.markdown(tool.get("description", ""))
        schema = tool.get("inputSchema", {})
        required = set(schema.get("required", []))

        st.markdown("**Arguments** (form generated from the tool's input schema)")
        args = {}
        for arg, prop in schema.get("properties", {}).items():
            label = f"{arg}{' *' if arg in required else ''}"
            key = f"mcp.{name}.{arg}"
            default = prop.get("default", SAMPLES.get(arg, ""))
            typ = prop.get("type")
            if typ == "integer":
                args[arg] = st.number_input(label, value=int(default or 0), step=1, key=key)
            elif typ == "number":
                args[arg] = st.number_input(label, value=float(default or 0), key=key)
            elif typ == "boolean":
                args[arg] = st.checkbox(label, value=bool(default), key=key)
            else:
                value = st.text_input(label, value=str(default), key=key, help=prop.get("title"))
                if value != "" or arg in required:
                    args[arg] = value

        confirmed = True
        if name in SIDE_EFFECT_TOOLS:
            st.warning("This tool **writes to MongoDB**. A real ticket will be created.")
            confirmed = st.checkbox("I confirm I want to create this ticket", key=f"mcp.confirm.{name}")

        request = {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                   "params": {"name": name, "arguments": args}}
        st.markdown("**Request that will be sent** (JSON-RPC, rebuilt from the SDK call below)")
        st.json(request)
        st.code(f"result = await session.call_tool({name!r}, {json.dumps(args)})", language="python")

        if st.button("▶ Call tool", type="primary", disabled=not confirmed):
            try:
                async def _call(session):
                    return await session.call_tool(name, args)

                with st.spinner(f"Calling {name}…"):
                    _, result, t_start, t_call = asyncio.run(mcp_session(_call))
                response = {"jsonrpc": "2.0", "id": 3, "result": dump(result)}
                st.session_state.mcp_log.append({
                    "time": time.strftime("%H:%M:%S"), "method": "tools/call", "tool": name,
                    "request": request, "response": response, "seconds": t_call,
                    "is_error": bool(result.isError),
                })
                (st.error if result.isError else st.success)(
                    f"{'Tool reported an error' if result.isError else 'Tool call succeeded'} "
                    f"in {t_call:.3f}s (server start-up and handshake took {t_start:.2f}s)."
                )
                st.markdown("**Response** (JSON-RPC)")
                st.json(response)
                st.markdown("**Result content** (what the agent hands back to the LLM)")
                for block in result.content:
                    text = getattr(block, "text", None)
                    if text is None:
                        st.write(block)
                        continue
                    try:
                        st.json(json.loads(text))
                    except ValueError:
                        st.code(text, language="text")
                if name in SIDE_EFFECT_TOOLS and not result.isError:
                    st.info("To verify the write, call **get_support_ticket** with the new `ticket_id`.")
            except BaseException as e:  # noqa: BLE001
                st.error(f"MCP call failed: `{_errors(e)}`")

# --------------------------------------------------------------------------- 4. Log
with tab_log:
    st.subheader("Call log")
    st.caption("Every request and response made from this page in this session, newest first.")
    if st.button("Clear log"):
        st.session_state.mcp_log = []
        st.rerun()
    if not st.session_state.mcp_log:
        st.info("Nothing yet. Discover tools or call one.")
    for i, e in reversed(list(enumerate(st.session_state.mcp_log, 1))):
        icon = "❌" if e["is_error"] else "✅"
        with st.expander(f"{i}. {icon} {e['time']} · {e['method']} · {e['tool']} · {e['seconds']:.3f}s"):
            st.markdown("Request")
            st.json(e["request"], expanded=False)
            st.markdown("Response")
            st.json(e["response"], expanded=False)
