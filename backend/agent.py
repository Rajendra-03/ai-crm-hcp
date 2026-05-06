"""
LangGraph AI Agent for HCP CRM
Tools:
  1. log_interaction      - capture & summarize interaction via LLM
  2. edit_interaction     - modify existing logged data
  3. analyze_sentiment    - infer HCP sentiment from notes
  4. suggest_followups    - AI-generated next-step recommendations
  5. search_hcp_history   - retrieve past interactions for an HCP
"""

import os
import json
import mysql.connector
from datetime import datetime
from dotenv import load_dotenv
from groq import Groq

from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage, SystemMessage
from langchain_core.tools import tool
from langchain_groq import ChatGroq

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
MODEL = "llama-3.3-70b-versatile"

llm = ChatGroq(model=MODEL, api_key=GROQ_API_KEY, temperature=0.3)

# ── DB helper ──────────────────────────────────────────────────────────────────
def db():
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="root2003",
        database="hcp_crm",
        port=3306
    )
    return conn

# ══════════════════════════════════════════════════════════════════════════════
# TOOL 1: Log Interaction
# ══════════════════════════════════════════════════════════════════════════════
@tool
def log_interaction(
    hcp_name: str,
    interaction_type: str,
    topics_discussed: str,
    outcomes: str = "",
    sentiment: str = "Neutral",
    date: str = "",
    time: str = "",
    materials_shared: str = "",
    samples_distributed: str = "",
    follow_up_actions: str = "",
    attendees: str = "",
) -> str:
    """
    Logs an HCP interaction into the MySQL database. Uses the LLM to generate
    a concise summary and extract key entities before saving.
    date should be in YYYY-MM-DD format. time should be in HH:MM (24-hour) format.
    """
    if not date:
        date = datetime.now().strftime("%Y-%m-%d")
    if not time:
        time = datetime.now().strftime("%H:%M")

    client = Groq(api_key=GROQ_API_KEY)
    prompt = f"""You are a pharma CRM assistant. Summarize this HCP interaction concisely (2-3 sentences).
HCP: {hcp_name}
Type: {interaction_type}
Topics: {topics_discussed}
Outcomes: {outcomes}
Return ONLY the summary, nothing else."""

    resp = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=200,
    )
    summary = resp.choices[0].message.content.strip()

    conn = db()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO interactions
           (hcp_name, interaction_type, date, time, attendees, topics_discussed,
            materials_shared, samples_distributed, sentiment, outcomes,
            follow_up_actions, summary)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
        (hcp_name, interaction_type, date, time, attendees, topics_discussed,
         materials_shared, samples_distributed, sentiment, outcomes,
         follow_up_actions, summary),
    )
    conn.commit()
    interaction_id = cursor.lastrowid
    cursor.close()
    conn.close()

    return json.dumps({
        "status": "success",
        "interaction_id": interaction_id,
        "summary": summary,
    })


# ══════════════════════════════════════════════════════════════════════════════
# TOOL 2: Edit Interaction
# ══════════════════════════════════════════════════════════════════════════════
@tool
def edit_interaction(interaction_id: int, field: str, new_value: str) -> str:
    """
    Modifies a specific field of an already-logged HCP interaction in MySQL.
    Allowed fields: hcp_name, interaction_type, topics_discussed, outcomes,
    sentiment, follow_up_actions, materials_shared, samples_distributed, date, time.
    """
    allowed = {
        "hcp_name", "interaction_type", "topics_discussed", "outcomes",
        "sentiment", "follow_up_actions", "materials_shared",
        "samples_distributed", "date", "time",
    }
    if field not in allowed:
        return json.dumps({"status": "error", "message": f"Field '{field}' cannot be edited."})

    conn = db()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM interactions WHERE id=%s", (interaction_id,))
    row = cursor.fetchone()
    if not row:
        cursor.close()
        conn.close()
        return json.dumps({"status": "error", "message": "Interaction not found."})

    cursor.execute(f"UPDATE interactions SET {field}=%s WHERE id=%s", (new_value, interaction_id))
    conn.commit()
    cursor.close()
    conn.close()
    return json.dumps({
        "status": "success",
        "message": f"Field '{field}' updated for interaction {interaction_id}."
    })


# ══════════════════════════════════════════════════════════════════════════════
# TOOL 3: Analyze Sentiment
# ══════════════════════════════════════════════════════════════════════════════
@tool
def analyze_sentiment(text: str) -> str:
    """
    Uses the LLM to analyze the sentiment of free-text notes or topics
    discussed during an HCP interaction. Returns Positive, Neutral, or Negative
    with a brief rationale.
    """
    client = Groq(api_key=GROQ_API_KEY)
    prompt = f"""Analyze the HCP sentiment from these pharma rep interaction notes.
Respond with ONLY a JSON object: {{"sentiment": "Positive|Neutral|Negative", "rationale": "brief reason"}}

Notes: {text}"""

    resp = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=150,
    )
    raw = resp.choices[0].message.content.strip()
    try:
        data = json.loads(raw)
    except Exception:
        data = {"sentiment": "Neutral", "rationale": raw}
    return json.dumps(data)


# ══════════════════════════════════════════════════════════════════════════════
# TOOL 4: Suggest Follow-ups
# ══════════════════════════════════════════════════════════════════════════════
@tool
def suggest_followups(hcp_name: str, topics_discussed: str, outcomes: str = "") -> str:
    """
    Generates 3 AI-powered follow-up action recommendations for a sales rep
    after meeting with an HCP, based on topics discussed and outcomes.
    """
    client = Groq(api_key=GROQ_API_KEY)
    prompt = f"""You are a pharma CRM AI assistant. A field rep just met with HCP: {hcp_name}.
Topics discussed: {topics_discussed}
Outcomes: {outcomes}

Generate exactly 3 concise, specific follow-up actions for the rep.
Respond ONLY with a JSON array of 3 strings, e.g. ["action1","action2","action3"]"""

    resp = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=200,
    )
    raw = resp.choices[0].message.content.strip()
    try:
        actions = json.loads(raw)
        if not isinstance(actions, list):
            actions = [raw]
    except Exception:
        actions = [raw]
    return json.dumps({"suggested_followups": actions})


# ══════════════════════════════════════════════════════════════════════════════
# TOOL 5: Search HCP History
# ══════════════════════════════════════════════════════════════════════════════
@tool
def search_hcp_history(hcp_name: str, limit: int = 5) -> str:
    """
    Retrieves past interaction records for a specific HCP from MySQL database,
    returning the most recent entries for context and reference.
    """
    conn = db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        """SELECT id, interaction_type, date, time, topics_discussed,
                  sentiment, outcomes, summary
           FROM interactions
           WHERE hcp_name LIKE %s
           ORDER BY created_at DESC LIMIT %s""",
        (f"%{hcp_name}%", limit),
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    if not rows:
        return json.dumps({
            "status": "no_results",
            "message": f"No past interactions found for {hcp_name}."
        })

    return json.dumps({"status": "success", "hcp": hcp_name, "interactions": rows})


# ══════════════════════════════════════════════════════════════════════════════
# LangGraph Agent Setup
# ══════════════════════════════════════════════════════════════════════════════
TOOLS = [log_interaction, edit_interaction, analyze_sentiment, suggest_followups, search_hcp_history]
llm_with_tools = llm.bind_tools(TOOLS)

from typing import TypedDict, Annotated
from langchain_core.messages import BaseMessage
import operator


class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], operator.add]


def agent_node(state: AgentState):
    messages = state["messages"]
    response = llm_with_tools.invoke(messages)
    return {"messages": [response]}


def should_continue(state: AgentState):
    last = state["messages"][-1]
    if hasattr(last, "tool_calls") and last.tool_calls:
        return "tools"
    return END


tool_node = ToolNode(TOOLS)

graph = StateGraph(AgentState)
graph.add_node("agent", agent_node)
graph.add_node("tools", tool_node)
graph.set_entry_point("agent")
graph.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
graph.add_edge("tools", "agent")
compiled_graph = graph.compile()

SYSTEM_PROMPT = """You are an AI assistant embedded in a pharma CRM for field sales reps.
You help log, edit, analyze, and retrieve HCP (Healthcare Professional) interaction data.
You have these tools:
- log_interaction: Save a new HCP meeting with AI-generated summary
- edit_interaction: Update a field in an existing logged interaction
- analyze_sentiment: Detect HCP sentiment from notes
- suggest_followups: Get 3 recommended next steps after a meeting
- search_hcp_history: Look up past interactions for an HCP

Always be concise, professional, and helpful."""


async def run_agent(user_message: str, interaction_id: int = None) -> dict:
    context = SYSTEM_PROMPT
    if interaction_id:
        context += f"\n\nCurrent interaction ID in context: {interaction_id}"

    messages = [
        SystemMessage(content=context),
        HumanMessage(content=user_message),
    ]

    result = await compiled_graph.ainvoke({"messages": messages})
    final_messages = result["messages"]

    response_text = ""
    tool_results = []

    for msg in final_messages:
        if isinstance(msg, AIMessage) and msg.content:
            response_text = msg.content
        if isinstance(msg, ToolMessage):
            try:
                tool_results.append(json.loads(msg.content))
            except Exception:
                tool_results.append({"raw": msg.content})

    return {
        "response": response_text,
        "tool_results": tool_results,
    }