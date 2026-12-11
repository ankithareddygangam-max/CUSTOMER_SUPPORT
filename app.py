import asyncio
import json
import time
import streamlit as st
from dotenv import load_dotenv
from src.agent import build_agent
from src.tools.db_tools import all_db_tools

load_dotenv()
st.set_page_config(page_title="Agentic Customer Support", page_icon="🛟")
st.title("🛟 Agentic AI Customer Support")
st.caption("Demo app: MongoDB lookups + LangChain tools + MCP + session memory")

DB_TOOL_NAMES = {t.name for t in all_db_tools()}


def _text(content) -> str:
    """Flatten LangChain message content (str or list of blocks) into plain text."""
    if isinstance(content, list):
        return "\n".join(str(x.get("text", x)) if isinstance(x, dict) else str(x) for x in content)
    return str(content)


def _tool_source(name: str) -> str:
    return "MongoDB tool (LangChain)" if name in DB_TOOL_NAMES else "MCP tool (stdio server)"


async def run_agent(user_message: str, on_step):
    """Run the agent, streaming each graph step into a list of trace steps.

    on_step(steps) is called after every new step so the UI can update live.
    Returns (steps, final_answer, total_seconds).
    """
    steps, final = [], ""
    t_start = last = time.perf_counter()

    def add(step):
        nonlocal last
        now = time.perf_counter()
        step["elapsed"] = now - last
        last = now
        steps.append(step)
        on_step(steps)

    agent = await build_agent()
    add({"type": "setup"})

    async for chunk in agent.astream(
        {"messages": [{"role": "user", "content": user_message}]}, stream_mode="updates"
    ):
        for update in chunk.values():
            if not isinstance(update, dict):
                continue
            for msg in update.get("messages", []):
                if msg.type == "ai":
                    calls = [{"name": c["name"], "args": c["args"]} for c in (msg.tool_calls or [])]
                    text = _text(msg.content).strip()
                    if not calls:
                        final = text
                    add({"type": "llm", "text": text, "tool_calls": calls,
                         "usage": getattr(msg, "usage_metadata", None)})
                elif msg.type == "tool":
                    add({"type": "tool", "name": msg.name, "output": _text(msg.content),
                         "status": getattr(msg, "status", "success")})

    return steps, final, time.perf_counter() - t_start


def render_trace(steps, total=None):
    """Draw the trace steps (uses expanders, so it must not be nested inside another expander)."""
    for i, s in enumerate(steps, 1):
        t = f"{s['elapsed']:.2f}s"
        if s["type"] == "setup":
            with st.expander(f"{i}. ⚙️ Agent setup · {t}"):
                st.write("Built the ReAct agent: Gemini LLM + MongoDB tools + tools discovered from the MCP server.")
        elif s["type"] == "llm":
            if s["tool_calls"]:
                names = ", ".join(c["name"] for c in s["tool_calls"])
                label = f"{i}. 🧠 LLM decided to call: {names} · {t}"
            else:
                label = f"{i}. 🧠 LLM final answer · {t}"
            with st.expander(label, expanded=not s["tool_calls"]):
                if s["text"]:
                    st.markdown(s["text"])
                for c in s["tool_calls"]:
                    st.caption(f"Tool call → `{c['name']}` — {_tool_source(c['name'])}")
                    st.json(c["args"])
                u = s.get("usage")
                if u:
                    st.caption(
                        f"Tokens: in {u.get('input_tokens', '?')} · out {u.get('output_tokens', '?')} "
                        f"· total {u.get('total_tokens', '?')}"
                    )
        elif s["type"] == "tool":
            icon = "❌" if s["status"] == "error" else "🛠️"
            with st.expander(f"{i}. {icon} Tool result: {s['name']} · {t}"):
                st.caption(_tool_source(s["name"]))
                try:
                    st.json(json.loads(s["output"]))
                except (ValueError, TypeError):
                    st.code(s["output"], language="text")


def step_line(i, s):
    """One-line summary of a step, shown in the live status while the agent runs."""
    if s["type"] == "setup":
        return f"{i}. ⚙️ Agent ready ({s['elapsed']:.1f}s)"
    if s["type"] == "llm":
        if s["tool_calls"]:
            return f"{i}. 🧠 LLM → call `{', '.join(c['name'] for c in s['tool_calls'])}` ({s['elapsed']:.1f}s)"
        return f"{i}. 🧠 LLM → final answer ({s['elapsed']:.1f}s)"
    return f"{i}. 🛠️ `{s['name']}` returned ({s['elapsed']:.1f}s)"


@st.dialog("🔍 Agent trace", width="large")
def show_trace(tr):
    """Pop-up with the full trace of one turn."""
    st.markdown(f"**Question:** {tr['prompt']}")
    tokens = sum((s.get("usage") or {}).get("total_tokens", 0) for s in tr["steps"] if s["type"] == "llm")
    llm_calls = sum(1 for s in tr["steps"] if s["type"] == "llm")
    tool_calls = sum(1 for s in tr["steps"] if s["type"] == "tool")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total time", f"{tr['total']:.1f}s")
    c2.metric("LLM calls", llm_calls)
    c3.metric("Tool calls", tool_calls)
    c4.metric("Tokens", tokens or "n/a")
    st.divider()
    render_trace(tr["steps"])


if "messages" not in st.session_state:
    st.session_state.messages = []
if "traces" not in st.session_state:
    st.session_state.traces = []
if "customer_id" not in st.session_state:
    st.session_state.customer_id = "CUST1001"

with st.sidebar:
    st.subheader("Demo customer context")
    st.session_state.customer_id = st.text_input("Customer ID", st.session_state.customer_id)
    st.caption("Use synthetic workshop data only.")
    if st.button("Clear conversation"):
        st.session_state.messages = []
        st.session_state.traces = []
        st.rerun()

st.caption("Tip: after each answer, click **🔍 View trace** to see what the agent did behind the scenes.")

for i, m in enumerate(st.session_state.messages):
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        if m.get("trace") is not None and st.button("🔍 View trace", key=f"trace_btn_{i}"):
            show_trace(st.session_state.traces[m["trace"]])

prompt = st.chat_input("Ask about an order, policy, or support issue…")

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        steps, total = [], 0.0
        with st.status("Thinking and using tools…", expanded=True) as status:
            live = st.empty()
            try:
                history = st.session_state.messages[:-1]
                # Compact transcript is deliberately passed as session context.
                transcript = "\\n".join(f'{m["role"]}: {m["content"]}' for m in history[-12:])
                user_message = (
                    f"Active customer ID: {st.session_state.customer_id or 'not provided'}\\n"
                    f"Recent conversation context:\\n{transcript or '(none)'}\\n\\n"
                    f"Current user request: {prompt}"
                )

                def show_live(current_steps):
                    live.markdown("\n\n".join(step_line(i, s) for i, s in enumerate(current_steps, 1)))

                steps, answer, total = asyncio.run(run_agent(user_message, show_live))
                status.update(label=f"Done in {total:.1f}s · {len(steps)} steps", state="complete", expanded=False)
            except Exception as e:
                answer = f"Something went wrong: `{type(e).__name__}: {e}`\\n\\nCheck your `.env`, MongoDB connection, package versions and MCP server startup."
                status.update(label="Failed", state="error", expanded=False)
    reply = {"role": "assistant", "content": answer}
    if steps:
        st.session_state.traces.append({"prompt": prompt, "steps": steps, "total": total})
        reply["trace"] = len(st.session_state.traces) - 1
    st.session_state.messages.append(reply)
    st.rerun()  # redraw from history so the answer shows its "View trace" button
