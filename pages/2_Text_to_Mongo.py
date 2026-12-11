"""Text-to-MongoDB playground: natural language -> MongoDB query (MQL) -> validate -> run (read only)."""
import json
import os
import re
import time

import pandas as pd
import streamlit as st
from bson import json_util
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

from src.db import get_db

load_dotenv()
st.set_page_config(page_title="Text to MongoDB", page_icon="🧭", layout="wide")

ALLOWED_COLLECTIONS = ["customers", "orders", "faqs", "support_tickets"]
MAX_ROWS = 50
MAX_TIME_MS = 5000

ALLOWED_OPERATORS = {
    # query
    "$eq", "$ne", "$gt", "$gte", "$lt", "$lte", "$in", "$nin", "$and", "$or", "$nor", "$not",
    "$exists", "$regex", "$options", "$expr",
    # pipeline stages
    "$match", "$group", "$sort", "$limit", "$skip", "$project", "$count", "$unwind", "$lookup",
    "$addFields", "$set",
    # accumulators / expressions
    "$sum", "$avg", "$min", "$max", "$first", "$last", "$push", "$addToSet", "$size",
    "$add", "$subtract", "$multiply", "$divide", "$concat", "$toUpper", "$toLower", "$cond", "$ifNull",
}

EXAMPLES = [
    "Delivered orders costing more than 2000 rupees, most expensive first",
    "How many orders does each customer have?",
    "Total order value for each order status",
    "Open support tickets with high priority",
    "Which Gold tier customers do we have?",
    "Delete all cancelled orders",
    "(type my own question)",
]

SYSTEM_PROMPT = """You convert a user's question into ONE read-only MongoDB query.
Return ONLY a JSON object, no markdown, in one of these shapes:

{{"collection": "<name>", "operation": "find", "filter": {{}}, "projection": {{}}, "sort": [["field", -1]], "limit": 20,
  "sql": "<equivalent SQL for teaching>", "explanation": "<one sentence>"}}

{{"collection": "<name>", "operation": "aggregate", "pipeline": [ ... ],
  "sql": "<equivalent SQL for teaching>", "explanation": "<one sentence>"}}

If the request cannot be answered with a read-only query, return:
{{"error": "<short reason>"}}

Rules:
- Use only these collections and fields. Never invent fields.
- Only read data. Never write, update, or delete.
- Dates in this database are ISO strings (for example "2026-11-18"), not Date objects.
- "sql" is only an explanation for students; it will never be executed.

Database schema:
{schema}
"""


# --------------------------------------------------------------------------- helpers
def _text(content) -> str:
    if isinstance(content, list):
        return "\n".join(str(x.get("text", x)) if isinstance(x, dict) else str(x) for x in content)
    return str(content)


def _parse_json(raw: str) -> dict:
    """Pull the JSON object out of the model reply (it may be wrapped in a code fence)."""
    raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()
    start, end = raw.find("{"), raw.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("The model did not return a JSON object.")
    return json.loads(raw[start:end + 1])


@st.cache_data(ttl=300, show_spinner=False)
def load_schema() -> str:
    """Describe each allowed collection: field -> type, plus one sample document."""
    db = get_db()
    parts = []
    for name in ALLOWED_COLLECTIONS:
        doc = db[name].find_one({}, {"_id": 0})
        if not doc:
            parts.append(f"- {name}: (empty)")
            continue
        fields = ", ".join(f"{k}: {type(v).__name__}" for k, v in doc.items())
        parts.append(f"- {name}\n  fields: {fields}\n  sample: {json.dumps(doc, ensure_ascii=False)}")
    return "\n".join(parts)


def validate(spec: dict) -> tuple[list[str], dict | None]:
    """Return (problems, safe_spec). safe_spec has the guardrails applied; None if rejected."""
    problems: list[str] = []
    if not isinstance(spec, dict):
        return ["Query must be a JSON object."], None
    if "error" in spec:
        return [f"Model declined: {spec['error']}"], None

    coll, op = spec.get("collection"), spec.get("operation")
    if coll not in ALLOWED_COLLECTIONS:
        problems.append(f"Collection {coll!r} is not allowed (allowed: {', '.join(ALLOWED_COLLECTIONS)}).")
    if op not in ("find", "aggregate"):
        problems.append(f"Operation {op!r} is not allowed. Only 'find' and 'aggregate' (read only).")

    def walk(node, path):
        if isinstance(node, dict):
            for k, v in node.items():
                if k.startswith("$") and k not in ALLOWED_OPERATORS:
                    problems.append(f"Operator {k} at {path} is not on the allowlist.")
                if k == "$lookup" and isinstance(v, dict) and v.get("from") not in ALLOWED_COLLECTIONS:
                    problems.append(f"$lookup from {v.get('from')!r} is not an allowed collection.")
                walk(v, f"{path}.{k}")
        elif isinstance(node, list):
            for i, v in enumerate(node):
                walk(v, f"{path}[{i}]")

    safe = {"collection": coll, "operation": op}
    if op == "find":
        safe["filter"] = spec.get("filter") or {}
        safe["projection"] = spec.get("projection") or {}
        safe["sort"] = spec.get("sort") or []
        walk(safe["filter"], "filter")
        walk(safe["projection"], "projection")
        limit = spec.get("limit")
        safe["limit"] = min(int(limit), MAX_ROWS) if isinstance(limit, int) and limit > 0 else 20
        safe["projection"] = {**safe["projection"], "_id": 0}
    elif op == "aggregate":
        pipeline = spec.get("pipeline")
        if not isinstance(pipeline, list) or not pipeline:
            problems.append("'pipeline' must be a non-empty list of stages.")
            pipeline = []
        for i, stage in enumerate(pipeline):
            if not isinstance(stage, dict) or len(stage) != 1:
                problems.append(f"Stage {i} must be an object with exactly one stage operator.")
        walk(pipeline, "pipeline")
        safe["pipeline"] = pipeline + [{"$limit": MAX_ROWS}]
    return problems, (None if problems else safe)


def run_query(safe: dict) -> list[dict]:
    coll = get_db()[safe["collection"]]
    if safe["operation"] == "find":
        sort = [(f, d) for f, d in safe["sort"]] or None
        cursor = coll.find(safe["filter"], safe["projection"], sort=sort, limit=safe["limit"],
                           max_time_ms=MAX_TIME_MS)
    else:
        cursor = coll.aggregate(safe["pipeline"], maxTimeMS=MAX_TIME_MS)
    return json.loads(json_util.dumps(list(cursor)))


def pymongo_code(safe: dict) -> str:
    c = safe["collection"]
    if safe["operation"] == "find":
        return (f"db.{c}.find(\n  {json.dumps(safe['filter'])},\n  {json.dumps(safe['projection'])}\n)"
                f".sort({json.dumps(safe['sort'])}).limit({safe['limit']})")
    return f"db.{c}.aggregate(\n  {json.dumps(safe['pipeline'], indent=2)}\n)"


# --------------------------------------------------------------------------- page
st.title("🧭 Text to MongoDB")
st.caption("Turn a plain-English question into a MongoDB query, check it for safety, then run it.")

if "t2m" not in st.session_state:
    st.session_state.t2m = None

tab_how, tab_try, tab_rules = st.tabs(["1. How it works", "2. Try it", "3. Guardrails"])

# --------------------------------------------------------------------------- 1. How it works
with tab_how:
    st.markdown(
        """
**Text-to-query** lets people ask a database questions in their own words. An LLM translates the question
into a database query, and the application runs it.

**What about SQL?** SQL is the language of relational databases (tables and rows). MongoDB stores JSON-like
documents and has its own query language (**MQL**), written as JSON. So the LLM here writes MQL.
For teaching, it also writes the *equivalent SQL*. That SQL is shown for comparison and is **never executed**.
"""
    )
    st.code(
        """  question (English)
        |
        v
  [1] build prompt   = instructions + live database schema (fields, types, one sample doc)
        |
        v
  [2] LLM (Gemini)   -> JSON query  {collection, operation, filter / pipeline, ...}
        |
        v
  [3] VALIDATE       -> allowlisted collections, operations and operators; row and time limits
        |
        v
  [4] human review   -> student reads the query and presses Run
        |
        v
  [5] pymongo runs it (read only) -> results table""",
        language="text",
    )
    st.markdown(
        """
| English | SQL | MongoDB (MQL) |
|---|---|---|
| Delivered orders over 2000 | `SELECT * FROM orders WHERE status='Delivered' AND amount>2000` | `db.orders.find({"status":"Delivered","amount":{"$gt":2000}})` |
| Orders per customer | `SELECT customer_id, COUNT(*) FROM orders GROUP BY customer_id` | `db.orders.aggregate([{"$group":{"_id":"$customer_id","n":{"$sum":1}}}])` |

**Why not run whatever the LLM writes?** It can be wrong, and a malicious prompt could ask for deletes or
expensive queries. Step 3 is what makes this safe enough to demo. See **3. Guardrails**.
"""
    )

# --------------------------------------------------------------------------- 2. Try it
with tab_try:
    choice = st.selectbox("Pick an example or write your own", EXAMPLES)
    question = st.text_input(
        "Question", value="" if choice == EXAMPLES[-1] else choice, placeholder="Ask about orders, customers, FAQs or tickets"
    )

    with st.expander("Step 1: schema the LLM sees (read live from MongoDB)"):
        try:
            schema_text = load_schema()
            st.code(schema_text, language="text")
        except Exception as e:  # noqa: BLE001
            schema_text = ""
            st.error(f"Could not read the schema: `{type(e).__name__}: {e}`. Check MONGODB_URI.")

    if st.button("▶ Generate query", type="primary", disabled=not (question.strip() and schema_text)):
        entry = {"question": question.strip(), "raw": None, "spec": None, "problems": [],
                 "safe": None, "rows": None, "error": None, "gen_s": 0.0, "run_s": None}
        prompt = SYSTEM_PROMPT.format(schema=schema_text)
        entry["prompt"] = prompt
        try:
            llm = ChatGoogleGenerativeAI(model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
                                         temperature=0, max_retries=5)
            t0 = time.perf_counter()
            with st.spinner("Asking the LLM to write the query…"):
                reply = llm.invoke([("system", prompt), ("human", question.strip())])
            entry["gen_s"] = time.perf_counter() - t0
            entry["raw"] = _text(reply.content)
            entry["spec"] = _parse_json(entry["raw"])
            entry["problems"], entry["safe"] = validate(entry["spec"])
        except Exception as e:  # noqa: BLE001
            entry["error"] = f"{type(e).__name__}: {e}"
        st.session_state.t2m = entry

    e = st.session_state.t2m
    if e:
        st.divider()
        st.markdown(f"**Question:** {e['question']}")
        if e["error"]:
            st.error(f"Generation failed: `{e['error']}`")
        else:
            with st.expander("Step 2: prompt sent to the LLM"):
                st.code(e["prompt"], language="text")
                st.caption(f"Human message: {e['question']}")
            st.markdown(f"**Step 3: LLM output** ({e['gen_s']:.2f}s)")
            st.code(e["raw"], language="json")
            spec = e["spec"] or {}
            if spec.get("explanation"):
                st.info(spec["explanation"])

            st.markdown("**Step 4: validation**")
            if e["problems"]:
                for p in e["problems"]:
                    st.error(f"Blocked: {p}")
                st.caption("Nothing was sent to MongoDB.")
            else:
                st.success("Passed all guardrails. Guardrails applied: read-only operation, "
                           f"`_id` hidden or limit ≤ {MAX_ROWS}, {MAX_TIME_MS} ms time limit.")
                left, right = st.columns(2)
                with left:
                    st.markdown("**MongoDB query that will run**")
                    st.code(pymongo_code(e["safe"]), language="javascript")
                with right:
                    st.markdown("**Equivalent SQL** (for comparison, never executed)")
                    st.code(spec.get("sql", "(not provided)"), language="sql")

                if st.button("▶ Run query (read only)"):
                    try:
                        t0 = time.perf_counter()
                        e["rows"] = run_query(e["safe"])
                        e["run_s"] = time.perf_counter() - t0
                    except Exception as ex:  # noqa: BLE001
                        e["rows"], e["run_s"] = None, None
                        st.error(f"Query failed: `{type(ex).__name__}: {ex}`")

                if e["rows"] is not None:
                    st.markdown(f"**Step 5: results**: {len(e['rows'])} rows in {e['run_s']:.3f}s")
                    if e["rows"]:
                        st.dataframe(pd.json_normalize(e["rows"]), width="stretch")
                    else:
                        st.warning("The query ran but matched no documents.")
                    with st.expander("Raw JSON"):
                        st.json(e["rows"], expanded=False)

# --------------------------------------------------------------------------- 3. Guardrails
with tab_rules:
    st.markdown(
        f"""
The validator (`validate()` in this page) runs **before** anything touches MongoDB:

- **Collections** must be one of: `{"`, `".join(ALLOWED_COLLECTIONS)}`.
- **Operations**: only `find` and `aggregate`. No insert, update, delete or drop.
- **Operators** (anything starting with `$`) must be on an allowlist. Dangerous ones such as `$where`,
  `$function`, `$out` and `$merge` are rejected because they are not on it.
- **`$lookup`** may only join allowed collections.
- **Limits**: at most {MAX_ROWS} rows and a {MAX_TIME_MS} ms server-side time limit.
- **Human in the loop**: the student sees the query and presses Run.

An allowlist is stronger than a blocklist: anything not explicitly permitted is refused.
Guardrails reduce risk, but for a real system also use a **read-only database user**.
"""
    )
    st.subheader("Test the validator yourself")
    st.caption("Paste any query in the same JSON format the LLM returns. No LLM or database call is made.")
    sample = {"collection": "orders", "operation": "find", "filter": {"$where": "sleep(5000)"}}
    text = st.text_area("Query JSON", value=json.dumps(sample, indent=2), height=180)
    if st.button("Validate"):
        try:
            problems, safe = validate(json.loads(text))
            if problems:
                for p in problems:
                    st.error(f"Blocked: {p}")
            else:
                st.success("Allowed. This is the query that would run, with guardrails applied:")
                st.json(safe)
        except ValueError as ex:
            st.error(f"Not valid JSON: {ex}")
    st.caption("Try: change `$where` to `$gt`, set `operation` to `deleteMany`, or use collection `users`.")
